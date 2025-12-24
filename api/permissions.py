from rest_framework import permissions
from django.conf import settings


class HasAPIKey(permissions.BasePermission):
    """
    验证是否具有有效的API密钥
    """
    def has_permission(self, request, view):
        isok = request.user and hasattr(request.user, 'is_authenticated') and request.user.is_authenticated
        return isok


class IsValidClient(permissions.BasePermission):
    """
    验证客户端是否有权访问特定端点
    """

    def has_permission(self, request, view):
        if not request.user or not hasattr(request.user, 'client_name'):
            return False

        # 可以在这里添加客户端特定的权限逻辑
        client_name = request.user.client_name

        # 示例：限制某些客户端访问特定视图
        if hasattr(view, 'allowed_clients'):
            return client_name in view.allowed_clients

        return True


class RateLimitByClient(permissions.BasePermission):
    """
    基于客户端的速率限制
    """

    def has_permission(self, request, view):
        if not settings.API_CONFIG['RATE_LIMIT_ENABLED']:
            return True

        # 使用Django的缓存系统实现简单的速率限制
        from django.core.cache import cache
        from django.conf import settings

        client_id = getattr(request.user, 'client_name', 'anonymous')
        cache_key = f'rate_limit:{client_id}:{view.__class__.__name__}'

        # 检查请求计数
        request_count = cache.get(cache_key, 0)

        # 设置限制（可以根据客户端调整）
        limit = 100  # 每分钟100次

        if request_count >= limit:
            return False

        # 增加计数，设置过期时间为60秒
        cache.set(cache_key, request_count + 1, 60)

        return True