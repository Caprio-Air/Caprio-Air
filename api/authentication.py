from rest_framework import authentication, exceptions
from django.conf import settings
import jwt
from django.core.cache import cache


class APIKeyAuthentication(authentication.BaseAuthentication):
    """
    API密钥认证
    支持两种方式：
    1. X-API-Key: 客户端密钥
    2. X-API-Token: JWT令牌
    """

    def authenticate(self, request):
        api_config = settings.API_CONFIG

        # 尝试获取API Key
        api_key = request.META.get(f'HTTP_{api_config["API_KEY_HEADER"].replace("-", "_").upper()}')

        # 尝试获取JWT Token
        api_token = request.META.get(f'HTTP_{api_config["API_TOKEN_HEADER"].replace("-", "_").upper()}')

        if api_token:
            # JWT Token认证
            return self.authenticate_token(api_token, request)
        elif api_key:
            # API Key认证
            return self.authenticate_key(api_key, request)

        # 没有提供认证信息
        return None

    def authenticate_key(self, api_key, request):
        """API Key认证"""
        api_config = settings.API_CONFIG

        # 验证API Key是否有效
        for client_name, key in api_config['API_KEYS'].items():
            if api_key == key:
                # 创建匿名用户对象
                user = type('User', (), {
                    'is_authenticated': lambda: True,
                    'client_name': client_name,
                    'is_active': True,
                })()
                return (user, None)

        raise exceptions.AuthenticationFailed('Invalid API key')

    def authenticate_token(self, token, request):
        """JWT Token认证"""
        api_config = settings.API_CONFIG

        try:
            # 验证JWT令牌
            payload = jwt.decode(
                token,
                api_config['JWT_SECRET'],
                algorithms=[api_config['JWT_ALGORITHM']]
            )

            # 检查令牌是否在黑名单中
            if cache.get(f'token_blacklist:{token}'):
                raise exceptions.AuthenticationFailed('Token has been revoked')

            # 创建用户对象
            user = type('User', (), {
                'is_authenticated': lambda: True,
                'client_name': payload.get('client_name'),
                'client_id': payload.get('client_id'),
                'is_active': True,
            })()

            return (user, None)

        except jwt.ExpiredSignatureError:
            raise exceptions.AuthenticationFailed('Token has expired')
        except jwt.InvalidTokenError:
            raise exceptions.AuthenticationFailed('Invalid token')