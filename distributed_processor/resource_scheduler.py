import os
import psutil
import time
import ray
from typing import Dict, List, Any

class ResourceScheduler:
    def __init__(self):
        """
        初始化资源调度器
        """
        self.resource_pools = {
            'cpu_intensive': {
                'name': 'CPU密集型任务池',
                'tasks': [],
                'max_workers': int(psutil.cpu_count() * 0.8),
                'current_workers': 0
            },
            'io_intensive': {
                'name': 'IO密集型任务池',
                'tasks': [],
                'max_workers': int(psutil.cpu_count() * 0.5),
                'current_workers': 0
            },
            'gpu_intensive': {
                'name': 'GPU密集型任务池',
                'tasks': [],
                'max_workers': self._get_gpu_count(),
                'current_workers': 0
            }
        }
        
        self.task_queue = []
        self.running_tasks = []
        self.completed_tasks = []
        self.resource_usage = {
            'cpu': 0.0,
            'memory': 0.0,
            'disk': 0.0
        }

    def _get_gpu_count(self) -> int:
        """
        获取GPU数量
        
        Returns:
            GPU数量
        """
        try:
            import torch
            return torch.cuda.device_count()
        except:
            return 0

    def classify_task(self, task: Dict[str, Any]) -> str:
        """
        分类任务类型
        
        Args:
            task: 任务字典
            
        Returns:
            任务类型
        """
        task_type = task.get('type', 'unknown')
        
        if task_type in ['ocr', 'nlp', 'model_inference']:
            return 'gpu_intensive'
        elif task_type in ['file_io', 'network_io', 'database']:
            return 'io_intensive'
        else:
            return 'cpu_intensive'

    def add_task(self, task: Dict[str, Any]):
        """
        添加任务
        
        Args:
            task: 任务字典
        """
        task_type = self.classify_task(task)
        task['type'] = task_type
        task['status'] = 'queued'
        task['added_at'] = time.time()
        
        self.task_queue.append(task)
        self.resource_pools[task_type]['tasks'].append(task)

    def schedule_tasks(self):
        """
        调度任务
        """
        # 更新资源使用情况
        self._update_resource_usage()
        
        # 调度CPU密集型任务
        self._schedule_pool('cpu_intensive')
        
        # 调度IO密集型任务
        self._schedule_pool('io_intensive')
        
        # 调度GPU密集型任务
        self._schedule_pool('gpu_intensive')

    def _update_resource_usage(self):
        """
        更新资源使用情况
        """
        self.resource_usage['cpu'] = psutil.cpu_percent()
        self.resource_usage['memory'] = psutil.virtual_memory().percent
        self.resource_usage['disk'] = psutil.disk_usage('/').percent

    def _schedule_pool(self, pool_type: str):
        """
        调度指定类型的任务池
        
        Args:
            pool_type: 池类型
        """
        pool = self.resource_pools[pool_type]
        
        # 检查是否有可用资源
        if pool['current_workers'] < pool['max_workers'] and pool['tasks']:
            # 计算可启动的工作进程数
            available_workers = pool['max_workers'] - pool['current_workers']
            
            # 启动任务
            for i in range(min(available_workers, len(pool['tasks']))):
                task = pool['tasks'].pop(0)
                self._start_task(task, pool_type)

    def _start_task(self, task: Dict[str, Any], pool_type: str):
        """
        启动任务
        
        Args:
            task: 任务字典
            pool_type: 池类型
        """
        task['status'] = 'running'
        task['started_at'] = time.time()
        self.running_tasks.append(task)
        self.resource_pools[pool_type]['current_workers'] += 1
        
        # 这里应该启动实际的任务
        # 暂时只是模拟
        print(f"启动任务: {task.get('name', 'unnamed')} (类型: {pool_type})")

    def complete_task(self, task_id: str):
        """
        完成任务
        
        Args:
            task_id: 任务ID
        """
        for i, task in enumerate(self.running_tasks):
            if task.get('id') == task_id:
                task['status'] = 'completed'
                task['completed_at'] = time.time()
                task['duration'] = task['completed_at'] - task['started_at']
                
                # 从运行任务列表中移除
                completed_task = self.running_tasks.pop(i)
                self.completed_tasks.append(completed_task)
                
                # 更新资源池
                pool_type = completed_task.get('type', 'cpu_intensive')
                self.resource_pools[pool_type]['current_workers'] -= 1
                
                print(f"任务完成: {completed_task.get('name', 'unnamed')}，耗时: {completed_task['duration']:.2f}秒")
                break

    def get_resource_status(self) -> Dict[str, Any]:
        """
        获取资源状态
        
        Returns:
            资源状态
        """
        status = {
            'resource_usage': self.resource_usage,
            'pools': {},
            'tasks': {
                'queued': len(self.task_queue),
                'running': len(self.running_tasks),
                'completed': len(self.completed_tasks)
            }
        }
        
        for pool_type, pool in self.resource_pools.items():
            status['pools'][pool_type] = {
                'name': pool['name'],
                'max_workers': pool['max_workers'],
                'current_workers': pool['current_workers'],
                'queued_tasks': len(pool['tasks'])
            }
        
        return status

    def optimize_resource_allocation(self):
        """
        优化资源分配
        """
        # 根据当前资源使用情况动态调整工作进程数
        cpu_usage = self.resource_usage['cpu']
        memory_usage = self.resource_usage['memory']
        
        # 如果CPU使用率过高，减少CPU密集型任务的工作进程数
        if cpu_usage > 80:
            self.resource_pools['cpu_intensive']['max_workers'] = max(1, int(psutil.cpu_count() * 0.5))
        else:
            self.resource_pools['cpu_intensive']['max_workers'] = int(psutil.cpu_count() * 0.8)
        
        # 如果内存使用率过高，减少所有任务的工作进程数
        if memory_usage > 80:
            for pool_type in self.resource_pools:
                self.resource_pools[pool_type]['max_workers'] = max(1, int(self.resource_pools[pool_type]['max_workers'] * 0.5))

    def run(self, interval: float = 1.0):
        """
        运行调度器
        
        Args:
            interval: 调度间隔（秒）
        """
        try:
            while True:
                self.schedule_tasks()
                self.optimize_resource_allocation()
                time.sleep(interval)
        except KeyboardInterrupt:
            print("调度器停止")

class RayResourceScheduler:
    def __init__(self, num_workers: int = None):
        """
        初始化Ray资源调度器
        
        Args:
            num_workers: 工作进程数量
        """
        self.num_workers = num_workers or int(psutil.cpu_count() * 0.8)
        self.scheduler = ResourceScheduler()

    def process_files(self, files: List[str], output_dir: str) -> Dict[str, Any]:
        """
        处理文件列表
        
        Args:
            files: 文件列表
            output_dir: 输出目录
            
        Returns:
            处理结果
        """
        if not files:
            return {'success': False, 'error': '文件列表为空'}
        
        # 分类文件处理任务
        tasks = []
        for i, file_path in enumerate(files):
            ext = os.path.splitext(file_path)[1].lower()
            
            if ext in ['.jpg', '.jpeg', '.png']:
                task_type = 'ocr'  # GPU密集型
            elif ext in ['.pdf']:
                task_type = 'file_io'  # IO密集型
            else:
                task_type = 'cpu_intensive'  # CPU密集型
            
            task = {
                'id': f'task_{i}',
                'name': os.path.basename(file_path),
                'type': task_type,
                'file_path': file_path,
                'output_dir': output_dir
            }
            tasks.append(task)
            self.scheduler.add_task(task)
        
        # 启动调度
        print("开始调度任务...")
        self.scheduler.schedule_tasks()
        
        # 模拟任务完成
        for task in tasks:
            time.sleep(0.1)  # 模拟处理时间
            self.scheduler.complete_task(task['id'])
        
        return {
            'success': True,
            'total_files': len(files),
            'resource_status': self.scheduler.get_resource_status()
        }

    def get_resource_status(self) -> Dict[str, Any]:
        """
        获取资源状态
        
        Returns:
            资源状态
        """
        return self.scheduler.get_resource_status()