import os
import logging
import logging.config
from pathlib import Path
from django.conf import settings


class LoggingConfig:
    """日志配置管理器"""

    @staticmethod
    def setup_logging():
        """设置日志配置"""

        # 创建日志目录
        log_dir = Path(settings.BASE_DIR) / 'logs'
        log_dir.mkdir(exist_ok=True)

        # 确保日志文件存在
        log_files = ['django.log', 'api.log', 'errors.log']
        for log_file in log_files:
            file_path = log_dir / log_file
            if not file_path.exists():
                try:
                    file_path.touch()
                except Exception:
                    pass

        # 配置字典
        log_config = {
            'version': 1,
            'disable_existing_loggers': False,
            'formatters': {
                'verbose': {
                    'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
                    'style': '{',
                },
                'simple': {
                    'format': '{levelname} {message}',
                    'style': '{',
                },
            },
            'handlers': {
                'console': {
                    'level': 'DEBUG' if settings.DEBUG else 'INFO',
                    'class': 'logging.StreamHandler',
                    'formatter': 'simple',
                    'stream': 'ext://sys.stdout',
                },
                'django_file': {
                    'level': 'INFO',
                    'class': 'logging.handlers.RotatingFileHandler',
                    'filename': str(log_dir / 'django.log'),
                    'maxBytes': 10 * 1024 * 1024,  # 10MB
                    'backupCount': 5,
                    'formatter': 'verbose',
                    'encoding': 'utf8',
                },
                'api_file': {
                    'level': 'INFO',
                    'class': 'logging.handlers.RotatingFileHandler',
                    'filename': str(log_dir / 'api.log'),
                    'maxBytes': 10 * 1024 * 1024,  # 10MB
                    'backupCount': 10,
                    'formatter': 'verbose',
                    'encoding': 'utf8',
                },
                'error_file': {
                    'level': 'ERROR',
                    'class': 'logging.handlers.RotatingFileHandler',
                    'filename': str(log_dir / 'errors.log'),
                    'maxBytes': 10 * 1024 * 1024,  # 10MB
                    'backupCount': 5,
                    'formatter': 'verbose',
                    'encoding': 'utf8',
                },
            },
            'loggers': {
                'django': {
                    'handlers': ['console', 'django_file', 'error_file'],
                    'level': 'INFO',
                    'propagate': False,
                },
                'django.request': {
                    'handlers': ['console', 'error_file'],
                    'level': 'ERROR',
                    'propagate': False,
                },
                'api': {
                    'handlers': ['console', 'api_file'],
                    'level': 'INFO',
                    'propagate': False,
                },
                'api.requests': {
                    'handlers': ['api_file'],
                    'level': 'INFO',
                    'propagate': False,
                },
            },
        }

        # 应用配置
        logging.config.dictConfig(log_config)

        return log_config