import json
import time
from django.utils.deprecation import MiddlewareMixin
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware(MiddlewareMixin):
    """
    请求日志中间件
    """

    def process_request(self, request):
        request.start_time = time.time()

    def process_response(self, request, response):
        if hasattr(request, 'start_time'):
            duration = time.time() - request.start_time

            log_data = {
                'method': request.method,
                'path': request.path,
                'status': response.status_code,
                'duration': round(duration * 1000, 2),  # 毫秒
                'client_ip': request.META.get('REMOTE_ADDR'),
                'user_agent': request.META.get('HTTP_USER_AGENT', ''),
            }

            # 只记录慢请求或错误请求
            if duration > 1.0 or response.status_code >= 400:
                logger.warning(f"Slow/Error Request: {json.dumps(log_data)}")

        return response


class APIAuthenticationMiddleware(MiddlewareMixin):
    """
    API认证中间件
    """

    def process_request(self, request):
        # 跳过某些路径的认证
        excluded_paths = ['/health/', '/docs/', '/redoc/']
        if any(request.path.startswith(path) for path in excluded_paths):
            return None

        # 检查API密钥
        api_config = settings.API_CONFIG
        api_key = request.META.get(f'HTTP_{api_config["API_KEY_HEADER"].replace("-", "_").upper()}')
        api_token = request.META.get(f'HTTP_{api_config["API_TOKEN_HEADER"].replace("-", "_").upper()}')

        if not api_key and not api_token:
            # 如果没有提供认证信息，设置匿名用户
            request.user = type('User', (), {
                'is_authenticated': lambda: False,
                'is_active': False,
            })()

        return None


class SecurityHeadersMiddleware(MiddlewareMixin):
    """
    安全头中间件
    """

    def process_response(self, request, response):
        # 添加安全相关的HTTP头
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-Frame-Options'] = 'DENY'
        response['X-XSS-Protection'] = '1; mode=block'
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'

        # CSP头部（根据需求调整）
        if not settings.DEBUG:
            response['Content-Security-Policy'] = "default-src 'self'"

        return response