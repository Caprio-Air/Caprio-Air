import json
import logging
from datetime import datetime
from django.db import connections
from django.core.cache import cache
from rest_framework.views import exception_handler
from rest_framework.response import Response
import jwt
from django.conf import settings

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    数据库管理工具类
    """

    @staticmethod
    def execute_raw_sql(database_alias, sql, params=None):
        """
        执行原始SQL查询
        """
        try:
            with connections[database_alias].cursor() as cursor:
                cursor.execute(sql, params or ())

                if cursor.description:
                    # SELECT查询
                    columns = [col[0] for col in cursor.description]
                    results = cursor.fetchall()
                    return [dict(zip(columns, row)) for row in results]
                else:
                    # INSERT/UPDATE/DELETE查询
                    return {'affected_rows': cursor.rowcount}
        except Exception as e:
            logger.error(f"Database error: {str(e)}")
            raise

    @staticmethod
    def get_table_info(database_alias, table_name):
        """
        获取表结构信息
        """
        sql = """
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns
        WHERE table_name = %s
        ORDER BY ordinal_position
        """
        return DatabaseManager.execute_raw_sql(database_alias, sql, [table_name])

    @staticmethod
    def get_all_tables(database_alias):
        """
        获取所有表名
        """
        if database_alias == 'mongodb':
            # MongoDB处理
            from pymongo import MongoClient
            mongo_config = settings.DATABASES['mongodb']
            client = MongoClient(
                host=mongo_config['CLIENT']['host'],
                port=mongo_config['CLIENT']['port'],
                username=mongo_config['CLIENT'].get('username'),
                password=mongo_config['CLIENT'].get('password'),
                authSource=mongo_config['CLIENT'].get('authSource', 'admin')
            )
            db = client[mongo_config['NAME']]
            return list(db.list_collection_names())
        else:
            # SQL数据库
            if database_alias == 'default':  # PostgreSQL
                sql = "SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname='public'"
            else:  # MySQL
                sql = "SHOW TABLES"

            results = DatabaseManager.execute_raw_sql(database_alias, sql)
            return [list(row.values())[0] for row in results]


class APITokenManager:
    """
    API令牌管理
    """

    @staticmethod
    def generate_token(client_name, client_id, extra_data=None):
        """
        生成JWT令牌
        """
        api_config = settings.API_CONFIG

        payload = {
            'client_name': client_name,
            'client_id': client_id,
            'iat': datetime.utcnow(),
            'exp': datetime.utcnow() + api_config['JWT_EXPIRATION'],
            'type': 'api_access'
        }

        if extra_data:
            payload.update(extra_data)

        token = jwt.encode(
            payload,
            api_config['JWT_SECRET'],
            algorithm=api_config['JWT_ALGORITHM']
        )

        return token

    @staticmethod
    def revoke_token(token):
        """
        撤销令牌
        """
        try:
            # 将令牌加入黑名单
            api_config = settings.API_CONFIG
            payload = jwt.decode(
                token,
                api_config['JWT_SECRET'],
                algorithms=[api_config['JWT_ALGORITHM']]
            )

            # 计算剩余时间
            exp_timestamp = payload['exp']
            current_timestamp = datetime.utcnow().timestamp()
            ttl = exp_timestamp - current_timestamp

            if ttl > 0:
                cache.set(f'token_blacklist:{token}', True, ttl)
                return True
        except:
            pass

        return False


class RequestValidator:
    """
    请求验证工具
    """

    @staticmethod
    def validate_pagination_params(page, page_size):
        """
        验证分页参数
        """
        try:
            page = int(page) if page else 1
            page_size = int(page_size) if page_size else 10

            if page < 1:
                page = 1
            if page_size < 1:
                page_size = 1
            if page_size > 100:  # 限制最大页大小
                page_size = 100

            return page, page_size
        except ValueError:
            return 1, 10

    @staticmethod
    def validate_sql_query(query):
        """
        验证SQL查询，防止SQL注入
        """
        # 禁止的危险操作
        dangerous_keywords = ['DROP', 'DELETE', 'TRUNCATE', 'ALTER', 'CREATE', 'GRANT', 'REVOKE']

        query_upper = query.upper()
        for keyword in dangerous_keywords:
            if keyword in query_upper:
                # 检查是否是安全的使用（比如在字符串中）
                if not any(f"'{keyword}" in query or f'"{keyword}' in query for q in [query, query.lower()]):
                    return False, f"Query contains dangerous keyword: {keyword}"

        # 必须包含WHERE子句进行过滤，防止全表扫描（可选，根据需求调整）
        if 'SELECT * FROM' in query_upper and 'WHERE' not in query_upper:
            logger.warning(f"Query without WHERE clause: {query}")

        return True, "Valid"


def custom_exception_handler(exc, context):
    """
    自定义异常处理
    """
    # 调用默认的异常处理
    response = exception_handler(exc, context)

    if response is not None:
        # 自定义响应格式
        custom_data = {
            'success': False,
            'error': {
                'code': response.status_code,
                'message': str(exc) if str(exc) else 'An error occurred',
                'type': exc.__class__.__name__
            },
            'timestamp': datetime.now().isoformat()
        }

        # 添加详细错误信息（仅开发环境）
        if settings.DEBUG:
            custom_data['error']['details'] = response.data

        response.data = custom_data

    return response