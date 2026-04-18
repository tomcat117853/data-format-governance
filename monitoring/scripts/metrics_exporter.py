from prometheus_client import start_http_server, Gauge, Counter, Histogram
import time
import psutil
import os

# 系统指标
system_cpu_usage = Gauge('system_cpu_usage', 'System CPU usage percentage')
system_memory_usage = Gauge('system_memory_usage', 'System memory usage percentage')
system_disk_usage = Gauge('system_disk_usage', 'System disk usage percentage')

# 应用指标
pipeline_processing_time = Histogram('pipeline_processing_time_seconds', 'Pipeline processing time in seconds')
pipeline_processing_errors = Counter('pipeline_processing_errors_total', 'Total number of pipeline processing errors')
pipeline_processed_files = Counter('pipeline_processed_files_total', 'Total number of processed files')

# 模拟处理时间分布
def simulate_processing_time():
    import random
    return random.uniform(0.1, 10.0)

def collect_metrics():
    while True:
        # 收集系统指标
        cpu_usage = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        system_cpu_usage.set(cpu_usage)
        system_memory_usage.set(memory.percent)
        system_disk_usage.set(disk.percent)
        
        # 模拟应用指标
        with pipeline_processing_time.time():
            time.sleep(simulate_processing_time())
        
        # 随机模拟错误
        import random
        if random.random() < 0.1:
            pipeline_processing_errors.inc()
        
        pipeline_processed_files.inc()
        
        time.sleep(5)

if __name__ == '__main__':
    # 启动HTTP服务器，暴露指标
    start_http_server(8000)
    print("Metrics exporter started on port 8000")
    
    # 开始收集指标
    collect_metrics()