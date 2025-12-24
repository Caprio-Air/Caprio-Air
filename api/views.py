from datetime import datetime

from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import connections
from django.conf import settings

from .authentication import APIKeyAuthentication
from .utils import DatabaseManager, RequestValidator, APITokenManager
from .permissions import HasAPIKey, IsValidClient, RateLimitByClient
from .decorators import log_api_request, validate_request
import logging

logger = logging.getLogger(__name__)


class BaseAPIView(APIView):
    """
    基础API视图类
    """
    authentication_classes = []  # 禁用默认认证，使用中间件
    permission_classes = [HasAPIKey, RateLimitByClient]

    def get_client_info(self, request):
        """获取客户端信息"""
        return {
            'client_name': getattr(request.user, 'client_name', 'unknown'),
            'client_id': getattr(request.user, 'client_id', 'unknown'),
            'ip_address': request.META.get('REMOTE_ADDR', ''),
            'user_agent': request.META.get('HTTP_USER_AGENT', '')
        }


class TokenAPIView(BaseAPIView):
    """
    令牌管理API
    """

    @log_api_request
    def post(self, request):
        """
        生成API令牌
        """
        client_info = self.get_client_info(request)

        # 生成令牌
        token = APITokenManager.generate_token(
            client_name=client_info['client_name'],
            client_id=client_info['client_id'],
            extra_data={
                'ip_address': client_info['ip_address']
            }
        )

        return Response({
            'success': True,
            'data': {
                'token': token,
                'expires_in': settings.API_CONFIG['JWT_EXPIRATION'].total_seconds(),
                'token_type': 'Bearer'
            }
        })

    @log_api_request
    def delete(self, request):
        """
        撤销API令牌
        """
        token = request.META.get(
            f'HTTP_{settings.API_CONFIG["API_TOKEN_HEADER"].replace("-", "_").upper()}'
        )

        if not token:
            return Response({
                'success': False,
                'error': 'Token is required'
            }, status=status.HTTP_400_BAD_REQUEST)

        if APITokenManager.revoke_token(token):
            return Response({
                'success': True,
                'message': 'Token revoked successfully'
            })
        else:
            return Response({
                'success': False,
                'error': 'Failed to revoke token'
            }, status=status.HTTP_400_BAD_REQUEST)


class DatabaseAPIView(BaseAPIView):
    """
    数据库操作API
    """

    @log_api_request
    @validate_request
    def get(self, request, database_alias, table_name=None):
        """
        查询数据
        """
        try:
            # 验证数据库别名
            if database_alias not in settings.DATABASES:
                return Response({
                    'success': False,
                    'error': f'Database {database_alias} not found'
                }, status=status.HTTP_404_NOT_FOUND)

            if table_name:
                # 查询特定表
                page = request.GET.get('page', 1)
                page_size = request.GET.get('page_size', 10)
                page, page_size = RequestValidator.validate_pagination_params(page, page_size)

                # 构建查询
                offset = (page - 1) * page_size

                # 获取表结构
                table_info = DatabaseManager.get_table_info(database_alias, table_name)

                # 查询数据
                if database_alias == 'mongodb':
                    # MongoDB查询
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
                    collection = db[table_name]

                    # 执行查询
                    total = collection.count_documents({})
                    data = list(collection.find().skip(offset).limit(page_size))

                    # 转换ObjectId为字符串
                    for item in data:
                        if '_id' in item:
                            item['_id'] = str(item['_id'])
                else:
                    # SQL数据库查询
                    # 获取总记录数
                    count_sql = f'SELECT COUNT(*) as total FROM "{table_name}"'
                    count_result = DatabaseManager.execute_raw_sql(database_alias, count_sql)
                    total = count_result[0]['total'] if count_result else 0

                    # 查询数据
                    sql = f'SELECT * FROM "{table_name}" LIMIT %s OFFSET %s'
                    data = DatabaseManager.execute_raw_sql(database_alias, sql, [page_size, offset])

                return Response({
                    'success': True,
                    'data': {
                        'table_name': table_name,
                        'table_info': table_info,
                        'records': data,
                        'pagination': {
                            'page': page,
                            'page_size': page_size,
                            'total': total,
                            'total_pages': (total + page_size - 1) // page_size
                        }
                    }
                })
            else:
                # 列出所有表
                tables = DatabaseManager.get_all_tables(database_alias)

                return Response({
                    'success': True,
                    'data': {
                        'database': database_alias,
                        'tables': tables
                    }
                })

        except Exception as e:
            logger.error(f"Query error: {str(e)}")
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @log_api_request
    @validate_request
    def post(self, request, database_alias, table_name):
        """
        执行自定义查询
        """
        try:
            query = request.data.get('query')
            params = request.data.get('params', [])

            if not query:
                return Response({
                    'success': False,
                    'error': 'Query is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # 验证查询安全性
            is_valid, message = RequestValidator.validate_sql_query(query)
            if not is_valid:
                return Response({
                    'success': False,
                    'error': message
                }, status=status.HTTP_400_BAD_REQUEST)

            # 执行查询
            result = DatabaseManager.execute_raw_sql(database_alias, query, params)

            return Response({
                'success': True,
                'data': result
            })

        except Exception as e:
            logger.error(f"Custom query error: {str(e)}")
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class HealthCheckAPIView(APIView):
    """
    健康检查API
    """
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        """
        检查服务状态
        """
        status_data = {
            'service': 'Django Backend API',
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'version': '1.0.0'
        }

        # 检查数据库连接
        database_status = {}
        for db_name in settings.DATABASES:
            try:
                if db_name == 'mongodb':
                    # MongoDB检查
                    from pymongo import MongoClient
                    mongo_config = settings.DATABASES['mongodb']
                    client = MongoClient(
                        host=mongo_config['CLIENT']['host'],
                        port=mongo_config['CLIENT']['port'],
                        serverSelectionTimeoutMS=2000
                    )
                    client.server_info()
                    database_status[db_name] = 'connected'
                else:
                    # SQL数据库检查
                    connections[db_name].cursor()
                    database_status[db_name] = 'connected'
            except Exception as e:
                database_status[db_name] = f'error: {str(e)}'
                status_data['status'] = 'degraded'

        status_data['databases'] = database_status

        # 检查Redis
        try:
            from django.core.cache import cache
            cache.set('health_check', 'ok', 5)
            if cache.get('health_check') == 'ok':
                status_data['cache'] = 'connected'
            else:
                status_data['cache'] = 'error'
                status_data['status'] = 'degraded'
        except Exception as e:
            status_data['cache'] = f'error: {str(e)}'
            status_data['status'] = 'degraded'

        return Response(status_data)


class SystemInfoAPIView(APIView):
    authentication_classes = [APIKeyAuthentication]
    permission_classes = [IsAuthenticated]
    """
    系统信息API
    """

    def get(self, request):
        """
        获取系统信息
        """
        import platform
        import sys

        system_info = {
            'python_version': sys.version,
            'django_version': settings.VERSION,
            'platform': platform.platform(),
            'server_time': datetime.now().isoformat(),
            'timezone': settings.TIME_ZONE,
            'debug_mode': settings.DEBUG,
            'allowed_hosts': settings.ALLOWED_HOSTS,
            'client': self.get_client_info(request)
        }

        return Response({
            'success': True,
            'data': system_info
        })