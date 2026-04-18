import time
import logging
import sys
import os

# 添加项目根目录到Python搜索路径
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from monitoring.elk.log_config import log_info, log_error, log_warning, log_debug

# 测试日志生成
for i in range(10):
    log_info(f"Test info message {i}")
    log_warning(f"Test warning message {i}")
    if i % 3 == 0:
        log_error(f"Test error message {i}")
    if i % 5 == 0:
        log_debug(f"Test debug message {i}")
    time.sleep(1)