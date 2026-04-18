import os
import time
import json
import logging
from datetime import datetime

# 配置日志记录器
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('log-collector')

def collect_logs(log_file, output_dir):
    """收集日志文件并发送到ELK Stack"""
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    try:
        with open(log_file, 'r', encoding='utf-8') as f:
            logs = f.readlines()
        
        # 处理日志
        processed_logs = []
        for log_line in logs:
            try:
                # 解析日志行
                log_entry = parse_log_line(log_line)
                if log_entry:
                    processed_logs.append(log_entry)
            except Exception as e:
                logger.error(f"Error parsing log line: {e}")
        
        # 保存处理后的日志
        output_file = os.path.join(output_dir, f'logs_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json')
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(processed_logs, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Collected {len(processed_logs)} logs and saved to {output_file}")
        
    except Exception as e:
        logger.error(f"Error collecting logs: {e}")

def parse_log_line(log_line):
    """解析日志行"""
    try:
        # 简单的日志解析逻辑
        # 实际应用中可能需要更复杂的解析
        parts = log_line.split(' - ')
        if len(parts) >= 4:
            timestamp = parts[0]
            logger_name = parts[1]
            level = parts[2]
            message = ' - '.join(parts[3:])
            
            return {
                '@timestamp': timestamp,
                'logger': logger_name,
                'level': level,
                'message': message.strip(),
                'host': os.uname().nodename if hasattr(os, 'uname') else 'unknown'
            }
        return None
    except Exception:
        return None

if __name__ == '__main__':
    # 示例用法
    log_file = 'logs/app.log'
    output_dir = 'logs/processed'
    
    while True:
        collect_logs(log_file, output_dir)
        time.sleep(60)  # 每分钟收集一次日志