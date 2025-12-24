import logging

# 设置日志级别
logging.basicConfig(level=logging.INFO)

# 导入日志配置
try:
    from config.logging_config import setup_logging
    setup_logging()
except ImportError:
    # 如果api应用还未加载，等待Django启动后再配置
    pass