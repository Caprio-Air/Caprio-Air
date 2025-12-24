import functools
import json
import time
from datetime import datetime
from django.conf import settings
import logging

api_request_logger = logging.getLogger('api.requests')


def log_api_request(func):
    """
    API请求日志装饰器
    """

    @functools.wraps(func)
    def wrapper(self, request, *args, **kwargs):
        start_time = time.time()

        # 记录请求信息
        request_info = {
            'timestamp': datetime.now().isoformat(),
            'method': request.method,
            'path': request.path,
            'client_ip': request.META.get('REMOTE_ADDR'),
            'user_agent': request.META.get('HTTP_USER_AGENT', ''),
            'client_name': getattr(request.user, 'client_name', 'unknown'),
            'query_params': dict(request.GET),
        }

        try:
            response = func(self, request, *args, **kwargs)

            # 记录响应信息
            request_info['response_status'] = response.status_code
            request_info['response_time_ms'] = round((time.time() - start_time) * 1000, 2)

            # 使用专用的API请求日志记录器
            api_request_logger.info(f"API Request: {json.dumps(request_info, ensure_ascii=False)}")

            return response

        except Exception as e:
            # 记录异常
            request_info['exception'] = str(e)
            request_info['response_time_ms'] = round((time.time() - start_time) * 1000, 2)
            api_request_logger.error(f"API Error: {json.dumps(request_info, ensure_ascii=False)}")
            raise

    return wrapper


def validate_request(func):
    """
    请求验证装饰器
    """

    @functools.wraps(func)
    def wrapper(self, request, *args, **kwargs):
        # 检查请求大小限制（10MB）
        if request.content_type != 'multipart/form-data':
            content_length = request.META.get('CONTENT_LENGTH', 0)
            if content_length and int(content_length) > 10 * 1024 * 1024:  # 10MB
                from rest_framework.response import Response
                from rest_framework import status
                return Response({
                    'success': False,
                    'error': 'Request too large'
                }, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)

        # 检查Content-Type
        if request.method in ['POST', 'PUT', 'PATCH']:
            if request.content_type not in ['application/json', 'multipart/form-data',
                                            'application/x-www-form-urlencoded']:
                from rest_framework.response import Response
                from rest_framework import status
                return Response({
                    'success': False,
                    'error': 'Unsupported content type'
                }, status=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE)

        return func(self, request, *args, **kwargs)

    return wrapper


def require_permission(permission_class):
    """
    权限检查装饰器
    """

    def decorator(func):
        @functools.wraps(func)
        def wrapper(self, request, *args, **kwargs):
            permission = permission_class()
            if not permission.has_permission(request, self):
                from rest_framework.response import Response
                from rest_framework import status
                return Response({
                    'success': False,
                    'error': 'Permission denied'
                }, status=status.HTTP_403_FORBIDDEN)
            return func(self, request, *args, **kwargs)

        return wrapper

    return decorator