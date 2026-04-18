import logging
import logging.handlers
import os

# 创建日志目录
log_dir = 'logs'
if not os.path.exists(log_dir):
    os.makedirs(log_dir)

# 配置日志格式
log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

# 配置根日志记录器
logging.basicConfig(
    level=logging.INFO,
    format=log_format,
    handlers=[
        logging.FileHandler(os.path.join(log_dir, 'app.log')),
        logging.StreamHandler()
    ]
)

# 创建应用日志记录器
app_logger = logging.getLogger('data-format-governance')

# 配置ELK日志处理器
try:
    from elasticsearch import Elasticsearch
    from cmreslogging.handlers import CMRESHandler
    
    es_handler = CMRESHandler(
        hosts=[{'host': 'localhost', 'port': 9200}],
        auth_type=CMRESHandler.AuthType.NO_AUTH,
        es_index_name='data-format-governance',
        es_additional_fields={'app': 'data-format-governance'}
    )
    app_logger.addHandler(es_handler)
except ImportError:
    # 如果没有安装相关库，跳过ELK配置
    pass

# 日志记录函数
def log_info(message):
    app_logger.info(message)

def log_error(message):
    app_logger.error(message)

def log_warning(message):
    app_logger.warning(message)

def log_debug(message):
    app_logger.debug(message)