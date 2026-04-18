#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
资源调度器模块

负责优化资源分配，实现计算密集型、IO密集型和GPU密集型任务的混合编排，
根据系统资源使用情况动态调整任务分配。
"""

import os
import psutil
import time
import ray
from typing import Dict, List, Any

class ResourceScheduler:
    """
    资源调度器类
    
    负责任务调度和资源管理，包括：
    1. 任务分类（CPU密集型、IO密集型、GPU密集型）
    2. 资源池管理
    3. 任务调度
    4. 资源使用监控
    5. 资源分配优化
    """
    
    def __init__(self):
        """
        初始化资源调度器
        
        创建资源池，初始化任务队列和资源使用情况
        """
        # 初始化资源池
        self.resource_pools = {
            'cpu_intensive': {
                'name': 'CPU密集型任务池',
                'tasks': [],
                'max_workers': int(psutil.cpu_count() * 0.8),  # CPU密集型任务使用80%的CPU核心
                'current_workers': 0
            },
            'io_intensive': {
                'name': 'IO密集型任务池',
                'tasks': [],
                'max_workers': int(psutil.cpu_count() * 0.5),  # IO密集型任务使用50%的CPU核心
                'current_workers': 0
            },
            'gpu_intensive': {
                'name': 'GPU密集型任务池',
                'tasks': [],
                'max_workers': self._get_gpu_count(),  # GPU密集型任务使用可用GPU数量
                'current_workers': 0
            }
        }
        
        # 初始化任务队列
        self.task_queue = []  # 待处理任务队列
        self.running_tasks = []  # 运行中任务列表
        self.completed_tasks = []  # 已完成任务列表
        
        # 初始化资源使用情况
        self.resource_usage = {
            'cpu': 0.0,  # CPU使用率
            'memory': 0.0,  # 内存使用率
            'disk': 0.0  # 磁盘使用率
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
            任务类型 (cpu_intensive, io_intensive, gpu_intensive)
        """
        task_type = task.get('type', 'unknown')
        
        if task_type in ['ocr', 'nlp', 'model_inference']:
            return 'gpu_intensive'  # OCR、NLP和模型推理任务属于GPU密集型
        elif task_type in ['file_io', 'network_io', 'database']:
            return 'io_intensive'  # 文件IO、网络IO和数据库操作属于IO密集型
        else:
            return 'cpu_intensive'  # 其他任务默认属于CPU密集型

    def add_task(self, task: Dict[str, Any]):
        """
        添加任务
        
        Args:
            task: 任务字典
        """
        task_type = self.classify_task(task)
        task['type'] = task_type
        task['status'] = 'queued'  # 任务状态设置为待处理
        task['added_at'] = time.time()  # 记录任务添加时间
        
        # 将任务添加到任务队列和对应资源池
        self.task_queue.append(task)
        self.resource_pools[task_type]['tasks'].append(task)

    def schedule_tasks(self):
        """
        调度任务
        
        更新资源使用情况并调度各类型任务池的任务
        """
        # 更新资源使用情况
        self._update_resource_usage()
        
        # 按优先级调度任务池
        # 1. 调度CPU密集型任务
        self._schedule_pool('cpu_intensive')
        
        # 2. 调度IO密集型任务
        self._schedule_pool('io_intensive')
        
        # 3. 调度GPU密集型任务
        self._schedule_pool('gpu_intensive')

    def _update_resource_usage(self):
        """
        更新资源使用情况
        
        获取当前系统的CPU、内存和磁盘使用率
        """
        self.resource_usage['cpu'] = psutil.cpu_percent()
        self.resource_usage['memory'] = psutil.virtual_memory().percent
        self.resource_usage['disk'] = psutil.disk_usage('/').percent

    def _schedule_pool(self, pool_type: str):
        """
        调度指定类型的任务池
        
        Args:
            pool_type: 池类型 (cpu_intensive, io_intensive, gpu_intensive)
        """
        pool = self.resource_pools[pool_type]
        
        # 检查是否有可用资源和待处理任务
        if pool['current_workers'] < pool['max_workers'] and pool['tasks']:
            # 计算可启动的工作进程数
            available_workers = pool['max_workers'] - pool['current_workers']
            
            # 启动任务
            for i in range(min(available_workers, len(pool['tasks']))):
                task = pool['tasks'].pop(0)  # 从任务队列中取出第一个任务
                self._start_task(task, pool_type)  # 启动任务

    def _start_task(self, task: Dict[str, Any], pool_type: str):
        """
        启动任务
        
        Args:
            task: 任务字典
            pool_type: 池类型
        """
        task['status'] = 'running'  # 更新任务状态为运行中
        task['started_at'] = time.time()  # 记录任务开始时间
        self.running_tasks.append(task)  # 将任务添加到运行中任务列表
        self.resource_pools[pool_type]['current_workers'] += 1  # 增加当前工作进程数
        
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
                task['status'] = 'completed'  # 更新任务状态为已完成
                task['completed_at'] = time.time()  # 记录任务完成时间
                task['duration'] = task['completed_at'] - task['started_at']  # 计算任务耗时
                
                # 从运行任务列表中移除，添加到已完成任务列表
                completed_task = self.running_tasks.pop(i)
                self.completed_tasks.append(completed_task)
                
                # 更新资源池的工作进程数
                pool_type = completed_task.get('type', 'cpu_intensive')
                self.resource_pools[pool_type]['current_workers'] -= 1
                
                print(f"任务完成: {completed_task.get('name', 'unnamed')}，耗时: {completed_task['duration']:.2f}秒")
                break

    def get_resource_status(self) -> Dict[str, Any]:
        """
        获取资源状态
        
        Returns:
            资源状态字典，包含资源使用情况、资源池状态和任务状态
        """
        status = {
            'resource_usage': self.resource_usage,  # 资源使用情况
            'pools': {},  # 资源池状态
            'tasks': {
                'queued': len(self.task_queue),  # 待处理任务数量
                'running': len(self.running_tasks),  # 运行中任务数量
                'completed': len(self.completed_tasks)  # 已完成任务数量
            }
        }
        
        # 收集各资源池的状态
        for pool_type, pool in self.resource_pools.items():
            status['pools'][pool_type] = {
                'name': pool['name'],
                'max_workers': pool['max_workers'],  # 最大工作进程数
                'current_workers': pool['current_workers'],  # 当前工作进程数
                'queued_tasks': len(pool['tasks'])  # 待处理任务数量
            }
        
        return status

    def optimize_resource_allocation(self):
        """
        优化资源分配
        
        根据当前资源使用情况动态调整各资源池的工作进程数
        """
        # 获取当前资源使用情况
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
                self.schedule_tasks()  # 调度任务
                self.optimize_resource_allocation()  # 优化资源分配
                time.sleep(interval)  # 等待指定间隔
        except KeyboardInterrupt:
            print("调度器停止")

class RayResourceScheduler:
    """
    Ray资源调度器类
    
    基于Ray的分布式资源调度器，用于处理大规模文件
    """
    
    def __init__(self, num_workers: int = None):
        """
        初始化Ray资源调度器
        
        Args:
            num_workers: 工作进程数量
        """
        self.num_workers = num_workers or int(psutil.cpu_count() * 0.8)  # 默认使用80%的CPU核心
        self.scheduler = ResourceScheduler()  # 初始化资源调度器

    def process_files(self, files: List[str], output_dir: str) -> Dict[str, Any]:
        """
        处理文件列表
        
        Args:
            files: 文件列表
            output_dir: 输出目录
            
        Returns:
            处理结果，包含成功状态、文件数量和资源状态
        """
        if not files:
            return {'success': False, 'error': '文件列表为空'}
        
        # 分类文件处理任务
        tasks = []
        for i, file_path in enumerate(files):
            ext = os.path.splitext(file_path)[1].lower()
            
            if ext in ['.jpg', '.jpeg', '.png']:
                task_type = 'ocr'  # 图片文件属于GPU密集型任务
            elif ext in ['.pdf']:
                task_type = 'file_io'  # PDF文件属于IO密集型任务
            else:
                task_type = 'cpu_intensive'  # 其他文件属于CPU密集型任务
            
            task = {
                'id': f'task_{i}',
                'name': os.path.basename(file_path),
                'type': task_type,
                'file_path': file_path,
                'output_dir': output_dir
            }
            tasks.append(task)
            self.scheduler.add_task(task)  # 将任务添加到调度器
        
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