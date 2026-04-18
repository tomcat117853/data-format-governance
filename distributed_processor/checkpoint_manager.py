#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查点管理器模块

负责任务管理和断点续传，
支持任务状态跟踪、检查点创建和恢复。
"""

import json
import os
import time
import uuid
from datetime import datetime
from typing import Dict, List, Any

class CheckpointManager:
    """
    检查点管理器类
    
    负责任务管理和断点续传，包括：
    1. 任务创建和状态管理
    2. 检查点创建和恢复
    3. 失败文件重试
    4. 任务统计和清理
    """
    
    def __init__(self, checkpoint_dir='data/checkpoints'):
        """
        初始化检查点管理器
        
        Args:
            checkpoint_dir: 检查点存储目录
        """
        self.checkpoint_dir = checkpoint_dir
        os.makedirs(self.checkpoint_dir, exist_ok=True)
        self.tasks = {}  # 内存中的任务字典
        self.load_tasks()  # 加载已有的任务

    def create_task(self, task_type: str, input_files: List[str], output_dir: str) -> str:
        """
        创建新任务
        
        Args:
            task_type: 任务类型
            input_files: 输入文件列表
            output_dir: 输出目录
            
        Returns:
            任务ID
        """
        task_id = str(uuid.uuid4())  # 生成唯一任务ID
        task = {
            'task_id': task_id,
            'task_type': task_type,
            'input_files': input_files,
            'output_dir': output_dir,
            'status': 'pending',  # 初始状态为待处理
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
            'progress': 0,  # 初始进度为0
            'completed_files': [],  # 已完成的文件列表
            'failed_files': [],  # 失败的文件列表
            'checkpoints': []  # 检查点列表
        }
        
        self.tasks[task_id] = task
        self.save_task(task_id)  # 保存任务
        return task_id

    def start_task(self, task_id: str):
        """
        开始任务
        
        Args:
            task_id: 任务ID
        """
        if task_id in self.tasks:
            self.tasks[task_id]['status'] = 'running'  # 更新状态为运行中
            self.tasks[task_id]['updated_at'] = datetime.now().isoformat()
            self.save_task(task_id)  # 保存任务状态

    def update_progress(self, task_id: str, progress: float, completed_file: str = None):
        """
        更新任务进度
        
        Args:
            task_id: 任务ID
            progress: 进度百分比
            completed_file: 已完成的文件
        """
        if task_id in self.tasks:
            # 更新进度，确保在0-100之间
            self.tasks[task_id]['progress'] = min(100, max(0, progress))
            self.tasks[task_id]['updated_at'] = datetime.now().isoformat()
            
            # 添加已完成的文件
            if completed_file and completed_file not in self.tasks[task_id]['completed_files']:
                self.tasks[task_id]['completed_files'].append(completed_file)
            
            # 创建检查点
            self.create_checkpoint(task_id)
            self.save_task(task_id)  # 保存任务状态

    def mark_file_failed(self, task_id: str, failed_file: str, error: str):
        """
        标记文件处理失败
        
        Args:
            task_id: 任务ID
            failed_file: 失败的文件
            error: 错误信息
        """
        if task_id in self.tasks:
            if failed_file not in [f['file'] for f in self.tasks[task_id]['failed_files']]:
                self.tasks[task_id]['failed_files'].append({
                    'file': failed_file,
                    'error': error,
                    'timestamp': datetime.now().isoformat()
                })
            self.tasks[task_id]['updated_at'] = datetime.now().isoformat()
            self.save_task(task_id)  # 保存任务状态

    def complete_task(self, task_id: str):
        """
        完成任务
        
        Args:
            task_id: 任务ID
        """
        if task_id in self.tasks:
            self.tasks[task_id]['status'] = 'completed'  # 更新状态为已完成
            self.tasks[task_id]['progress'] = 100  # 设置进度为100%
            self.tasks[task_id]['updated_at'] = datetime.now().isoformat()
            self.save_task(task_id)  # 保存任务状态

    def fail_task(self, task_id: str, error: str):
        """
        标记任务失败
        
        Args:
            task_id: 任务ID
            error: 错误信息
        """
        if task_id in self.tasks:
            self.tasks[task_id]['status'] = 'failed'  # 更新状态为失败
            self.tasks[task_id]['error'] = error
            self.tasks[task_id]['updated_at'] = datetime.now().isoformat()
            self.save_task(task_id)  # 保存任务状态

    def create_checkpoint(self, task_id: str):
        """
        创建检查点
        
        Args:
            task_id: 任务ID
        """
        if task_id in self.tasks:
            task = self.tasks[task_id]
            checkpoint = {
                'checkpoint_id': str(uuid.uuid4()),
                'timestamp': datetime.now().isoformat(),
                'progress': task['progress'],
                'completed_files': task['completed_files'].copy(),
                'failed_files': task['failed_files'].copy()
            }
            
            # 限制检查点数量，只保留最近10个
            task['checkpoints'].append(checkpoint)
            if len(task['checkpoints']) > 10:
                task['checkpoints'] = task['checkpoints'][-10:]
            
            # 保存检查点文件
            checkpoint_file = os.path.join(self.checkpoint_dir, f'checkpoint_{task_id}_{checkpoint["checkpoint_id"]}.json')
            with open(checkpoint_file, 'w', encoding='utf-8') as f:
                json.dump(checkpoint, f, ensure_ascii=False, indent=2)

    def get_checkpoint(self, task_id: str, checkpoint_id: str = None):
        """
        获取检查点
        
        Args:
            task_id: 任务ID
            checkpoint_id: 检查点ID，None表示获取最新的
            
        Returns:
            检查点数据
        """
        if task_id not in self.tasks:
            return None
        
        if not checkpoint_id:
            # 获取最新的检查点
            if self.tasks[task_id]['checkpoints']:
                return self.tasks[task_id]['checkpoints'][-1]
            return None
        
        # 根据ID查找检查点
        for checkpoint in self.tasks[task_id]['checkpoints']:
            if checkpoint['checkpoint_id'] == checkpoint_id:
                return checkpoint
        
        return None

    def resume_from_checkpoint(self, task_id: str, checkpoint_id: str = None):
        """
        从检查点恢复任务
        
        Args:
            task_id: 任务ID
            checkpoint_id: 检查点ID，None表示从最新检查点恢复
            
        Returns:
            需要处理的文件列表
        """
        if task_id not in self.tasks:
            return []
        
        checkpoint = self.get_checkpoint(task_id, checkpoint_id)
        if not checkpoint:
            return self.tasks[task_id]['input_files']
        
        # 计算未完成的文件
        completed_files = set(checkpoint['completed_files'])
        all_files = set(self.tasks[task_id]['input_files'])
        remaining_files = list(all_files - completed_files)
        
        # 更新任务状态
        self.tasks[task_id]['status'] = 'resumed'  # 更新状态为已恢复
        self.tasks[task_id]['updated_at'] = datetime.now().isoformat()
        self.save_task(task_id)  # 保存任务状态
        
        return remaining_files

    def retry_failed_files(self, task_id: str):
        """
        重试失败的文件
        
        Args:
            task_id: 任务ID
            
        Returns:
            需要重试的文件列表
        """
        if task_id not in self.tasks:
            return []
        
        # 提取失败的文件路径
        failed_files = [f['file'] for f in self.tasks[task_id]['failed_files']]
        
        # 清除失败记录，准备重试
        self.tasks[task_id]['failed_files'] = []
        self.tasks[task_id]['status'] = 'retrying'  # 更新状态为重试中
        self.tasks[task_id]['updated_at'] = datetime.now().isoformat()
        self.save_task(task_id)  # 保存任务状态
        
        return failed_files

    def save_task(self, task_id: str):
        """
        保存任务状态
        
        Args:
            task_id: 任务ID
        """
        if task_id in self.tasks:
            task_file = os.path.join(self.checkpoint_dir, f'task_{task_id}.json')
            with open(task_file, 'w', encoding='utf-8') as f:
                json.dump(self.tasks[task_id], f, ensure_ascii=False, indent=2)

    def load_task(self, task_id: str):
        """
        加载任务状态
        
        Args:
            task_id: 任务ID
        """
        task_file = os.path.join(self.checkpoint_dir, f'task_{task_id}.json')
        if os.path.exists(task_file):
            with open(task_file, 'r', encoding='utf-8') as f:
                try:
                    task = json.load(f)
                    self.tasks[task_id] = task
                    return task
                except:
                    pass
        return None

    def load_tasks(self):
        """
        加载所有任务
        """
        for file in os.listdir(self.checkpoint_dir):
            if file.startswith('task_') and file.endswith('.json'):
                task_id = file[5:-5]  # 提取任务ID
                self.load_task(task_id)

    def get_task(self, task_id: str) -> Dict[str, Any]:
        """
        获取任务信息
        
        Args:
            task_id: 任务ID
            
        Returns:
            任务信息
        """
        return self.tasks.get(task_id)

    def get_all_tasks(self) -> List[Dict[str, Any]]:
        """
        获取所有任务
        
        Returns:
            任务列表
        """
        return list(self.tasks.values())

    def get_tasks_by_status(self, status: str) -> List[Dict[str, Any]]:
        """
        根据状态获取任务
        
        Args:
            status: 任务状态
            
        Returns:
            任务列表
        """
        return [task for task in self.tasks.values() if task.get('status') == status]

    def delete_task(self, task_id: str):
        """
        删除任务
        
        Args:
            task_id: 任务ID
        """
        if task_id in self.tasks:
            # 删除任务文件
            task_file = os.path.join(self.checkpoint_dir, f'task_{task_id}.json')
            if os.path.exists(task_file):
                os.remove(task_file)
            
            # 删除相关检查点文件
            for checkpoint in self.tasks[task_id].get('checkpoints', []):
                checkpoint_file = os.path.join(self.checkpoint_dir, f'checkpoint_{task_id}_{checkpoint["checkpoint_id"]}.json')
                if os.path.exists(checkpoint_file):
                    os.remove(checkpoint_file)
            
            # 从内存中删除
            del self.tasks[task_id]

    def cleanup_old_tasks(self, days: int = 7):
        """
        清理旧任务
        
        Args:
            days: 保留天数
        """
        from datetime import timedelta
        cutoff_date = datetime.now() - timedelta(days=days)
        
        tasks_to_delete = []
        for task_id, task in self.tasks.items():
            created_at = datetime.fromisoformat(task['created_at'])
            if created_at < cutoff_date:
                tasks_to_delete.append(task_id)
        
        for task_id in tasks_to_delete:
            self.delete_task(task_id)

    def get_task_statistics(self) -> Dict[str, Any]:
        """
        获取任务统计信息
        
        Returns:
            统计信息
        """
        total_tasks = len(self.tasks)
        status_counts = {}
        for task in self.tasks.values():
            status = task.get('status', 'unknown')
            status_counts[status] = status_counts.get(status, 0) + 1
        
        # 计算平均完成时间
        completed_tasks = [task for task in self.tasks.values() if task.get('status') == 'completed']
        total_time = 0
        for task in completed_tasks:
            created_at = datetime.fromisoformat(task['created_at'])
            updated_at = datetime.fromisoformat(task['updated_at'])
            total_time += (updated_at - created_at).total_seconds()
        
        average_time = total_time / len(completed_tasks) if completed_tasks else 0
        
        return {
            'total_tasks': total_tasks,
            'status_counts': status_counts,
            'completed_tasks': len(completed_tasks),
            'average_completion_time': average_time
        }