#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查点管理器模块

负责任务管理和断点续传，
支持任务状态跟踪、检查点创建和恢复。
"""

import json
import os
import uuid
import zlib
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional


class CheckpointManager:
    """
    检查点管理器类
    
    负责任务管理和断点续传，包括：
    1. 任务创建和状态管理
    2. 检查点创建和恢复（增量更新）
    3. 失败文件重试
    4. 任务统计和清理
    5. 存储大小限制
    """
    
    # 配置常量
    MAX_CHECKPOINTS_PER_TASK = 10
    MAX_TOTAL_STORAGE_MB = 100  # 最大存储大小（MB）
    COMPRESS_THRESHOLD_BYTES = 1024  # 超过此大小的检查点进行压缩
    
    def __init__(self, checkpoint_dir: str = 'data/checkpoints'):
        """
        初始化检查点管理器
        
        Args:
            checkpoint_dir: 检查点存储目录
        """
        self.checkpoint_dir = checkpoint_dir
        os.makedirs(self.checkpoint_dir, exist_ok=True)
        self.tasks: Dict[str, Dict] = {}
        self._load_tasks()
    
    def _get_total_storage_usage(self) -> float:
        """
        获取当前存储使用量（MB）
        
        Returns:
            当前存储使用量（MB）
        """
        total_bytes = 0
        for root, dirs, files in os.walk(self.checkpoint_dir):
            for file in files:
                if file.endswith('.json') or file.endswith('.gz'):
                    total_bytes += os.path.getsize(os.path.join(root, file))
        return total_bytes / (1024 * 1024)
    
    def _cleanup_oldest_checkpoint(self) -> bool:
        """
        清理最旧的检查点以释放空间
        
        Returns:
            是否成功清理
        """
        oldest_checkpoint = None
        oldest_time = datetime.now()
        
        for root, dirs, files in os.walk(self.checkpoint_dir):
            for file in files:
                if file.startswith('checkpoint_'):
                    file_path = os.path.join(root, file)
                    try:
                        mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                        if mtime < oldest_time:
                            oldest_time = mtime
                            oldest_checkpoint = file_path
                    except Exception:
                        continue
        
        if oldest_checkpoint:
            os.remove(oldest_checkpoint)
            return True
        return False
    
    def _ensure_storage_limit(self):
        """确保存储使用不超过限制"""
        while self._get_total_storage_usage() > self.MAX_TOTAL_STORAGE_MB:
            if not self._cleanup_oldest_checkpoint():
                break
    
    def _compress_data(self, data: bytes) -> bytes:
        """
        压缩数据
        
        Args:
            data: 原始数据
            
        Returns:
            压缩后的数据
        """
        return zlib.compress(data)
    
    def _decompress_data(self, data: bytes) -> bytes:
        """
        解压缩数据
        
        Args:
            data: 压缩数据
            
        Returns:
            解压后的数据
        """
        return zlib.decompress(data)
    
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
        task_id = str(uuid.uuid4())
        task = {
            'task_id': task_id,
            'task_type': task_type,
            'input_files': input_files,
            'output_dir': output_dir,
            'status': 'pending',
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
            'progress': 0,
            'completed_files': [],
            'failed_files': [],
            'checkpoints': [],
            'last_checkpoint_id': None
        }
        
        self.tasks[task_id] = task
        self._save_task(task_id)
        return task_id
    
    def start_task(self, task_id: str):
        """
        开始任务
        
        Args:
            task_id: 任务ID
        """
        if task_id in self.tasks:
            self.tasks[task_id]['status'] = 'running'
            self.tasks[task_id]['updated_at'] = datetime.now().isoformat()
            self._save_task(task_id)
    
    def update_progress(self, task_id: str, progress: float, completed_file: str = None):
        """
        更新任务进度（增量更新）
        
        Args:
            task_id: 任务ID
            progress: 进度百分比
            completed_file: 已完成的文件
        """
        if task_id not in self.tasks:
            return
        
        task = self.tasks[task_id]
        task['progress'] = min(100, max(0, progress))
        task['updated_at'] = datetime.now().isoformat()
        
        if completed_file and completed_file not in task['completed_files']:
            task['completed_files'].append(completed_file)
        
        # 只在进度有显著变化或完成新文件时创建检查点
        last_progress = task.get('last_progress', 0)
        if abs(progress - last_progress) >= 10 or completed_file:
            self._create_checkpoint(task_id)
            task['last_progress'] = progress
        
        self._save_task(task_id)
    
    def mark_file_failed(self, task_id: str, failed_file: str, error: str):
        """
        标记文件处理失败
        
        Args:
            task_id: 任务ID
            failed_file: 失败的文件
            error: 错误信息
        """
        if task_id in self.tasks:
            task = self.tasks[task_id]
            if failed_file not in [f['file'] for f in task['failed_files']]:
                task['failed_files'].append({
                    'file': failed_file,
                    'error': error,
                    'timestamp': datetime.now().isoformat()
                })
            task['updated_at'] = datetime.now().isoformat()
            self._save_task(task_id)
    
    def complete_task(self, task_id: str):
        """
        完成任务
        
        Args:
            task_id: 任务ID
        """
        if task_id in self.tasks:
            task = self.tasks[task_id]
            task['status'] = 'completed'
            task['progress'] = 100
            task['updated_at'] = datetime.now().isoformat()
            self._create_checkpoint(task_id)
            self._save_task(task_id)
    
    def fail_task(self, task_id: str, error: str):
        """
        标记任务失败
        
        Args:
            task_id: 任务ID
            error: 错误信息
        """
        if task_id in self.tasks:
            task = self.tasks[task_id]
            task['status'] = 'failed'
            task['error'] = error
            task['updated_at'] = datetime.now().isoformat()
            self._save_task(task_id)
    
    def _create_checkpoint(self, task_id: str):
        """
        创建增量检查点
        
        Args:
            task_id: 任务ID
        """
        if task_id not in self.tasks:
            return
        
        task = self.tasks[task_id]
        last_checkpoint_id = task.get('last_checkpoint_id')
        
        # 创建增量检查点
        checkpoint = {
            'checkpoint_id': str(uuid.uuid4()),
            'timestamp': datetime.now().isoformat(),
            'progress': task['progress'],
            'parent_checkpoint_id': last_checkpoint_id,
            'new_completed_files': task['completed_files'][-1:] if task['completed_files'] else [],
            'new_failed_files': task['failed_files'][-1:] if task['failed_files'] else []
        }
        
        # 限制检查点数量
        task['checkpoints'].append(checkpoint)
        if len(task['checkpoints']) > self.MAX_CHECKPOINTS_PER_TASK:
            # 删除最旧的检查点及其文件
            oldest = task['checkpoints'].pop(0)
            self._delete_checkpoint_file(task_id, oldest['checkpoint_id'])
        
        task['last_checkpoint_id'] = checkpoint['checkpoint_id']
        
        # 保存检查点文件（可能压缩）
        self._save_checkpoint(task_id, checkpoint)
    
    def _save_checkpoint(self, task_id: str, checkpoint: Dict):
        """
        保存检查点（支持压缩）
        
        Args:
            task_id: 任务ID
            checkpoint: 检查点数据
        """
        data = json.dumps(checkpoint, ensure_ascii=False).encode('utf-8')
        
        if len(data) > self.COMPRESS_THRESHOLD_BYTES:
            data = self._compress_data(data)
            extension = '.gz'
        else:
            extension = '.json'
        
        checkpoint_file = os.path.join(
            self.checkpoint_dir, 
            f'checkpoint_{task_id}_{checkpoint["checkpoint_id"]}{extension}'
        )
        
        with open(checkpoint_file, 'wb') as f:
            f.write(data)
        
        # 确保存储限制
        self._ensure_storage_limit()
    
    def _load_checkpoint(self, task_id: str, checkpoint_id: str) -> Optional[Dict]:
        """
        加载检查点（支持解压）
        
        Args:
            task_id: 任务ID
            checkpoint_id: 检查点ID
            
        Returns:
            检查点数据
        """
        for ext in ['.json', '.gz']:
            checkpoint_file = os.path.join(
                self.checkpoint_dir, 
                f'checkpoint_{task_id}_{checkpoint_id}{ext}'
            )
            if os.path.exists(checkpoint_file):
                with open(checkpoint_file, 'rb') as f:
                    data = f.read()
                
                if ext == '.gz':
                    data = self._decompress_data(data)
                
                return json.loads(data.decode('utf-8'))
        
        return None
    
    def _delete_checkpoint_file(self, task_id: str, checkpoint_id: str):
        """
        删除检查点文件
        
        Args:
            task_id: 任务ID
            checkpoint_id: 检查点ID
        """
        for ext in ['.json', '.gz']:
            checkpoint_file = os.path.join(
                self.checkpoint_dir, 
                f'checkpoint_{task_id}_{checkpoint_id}{ext}'
            )
            if os.path.exists(checkpoint_file):
                os.remove(checkpoint_file)
    
    def get_checkpoint(self, task_id: str, checkpoint_id: str = None) -> Optional[Dict]:
        """
        获取检查点（支持增量合并）
        
        Args:
            task_id: 任务ID
            checkpoint_id: 检查点ID，None表示获取最新的
            
        Returns:
            检查点数据（已合并增量）
        """
        if task_id not in self.tasks:
            return None
        
        task = self.tasks[task_id]
        
        if not checkpoint_id:
            if not task['checkpoints']:
                return None
            checkpoint_id = task['checkpoints'][-1]['checkpoint_id']
        
        # 查找检查点并合并增量
        checkpoint = self._load_checkpoint(task_id, checkpoint_id)
        if not checkpoint:
            return None
        
        # 如果有父检查点，递归合并
        if checkpoint.get('parent_checkpoint_id'):
            parent = self.get_checkpoint(task_id, checkpoint['parent_checkpoint_id'])
            if parent:
                # 合并完成的文件
                all_completed = set(parent.get('completed_files', []) + 
                                  checkpoint.get('new_completed_files', []))
                checkpoint['completed_files'] = list(all_completed)
                
                # 合并失败的文件
                all_failed = parent.get('failed_files', []) + checkpoint.get('new_failed_files', [])
                checkpoint['failed_files'] = all_failed
        
        return checkpoint
    
    def resume_from_checkpoint(self, task_id: str, checkpoint_id: str = None) -> List[str]:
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
        
        completed_files = set(checkpoint.get('completed_files', []))
        all_files = set(self.tasks[task_id]['input_files'])
        remaining_files = list(all_files - completed_files)
        
        self.tasks[task_id]['status'] = 'resumed'
        self.tasks[task_id]['updated_at'] = datetime.now().isoformat()
        self._save_task(task_id)
        
        return remaining_files
    
    def retry_failed_files(self, task_id: str) -> List[str]:
        """
        重试失败的文件
        
        Args:
            task_id: 任务ID
            
        Returns:
            需要重试的文件列表
        """
        if task_id not in self.tasks:
            return []
        
        failed_files = [f['file'] for f in self.tasks[task_id]['failed_files']]
        
        self.tasks[task_id]['failed_files'] = []
        self.tasks[task_id]['status'] = 'retrying'
        self.tasks[task_id]['updated_at'] = datetime.now().isoformat()
        self._save_task(task_id)
        
        return failed_files
    
    def _save_task(self, task_id: str):
        """
        保存任务状态（只保存元数据，不保存完整检查点）
        
        Args:
            task_id: 任务ID
        """
        if task_id not in self.tasks:
            return
        
        task = self.tasks[task_id]
        # 只保存任务元数据，检查点单独存储
        task_metadata = {
            'task_id': task['task_id'],
            'task_type': task['task_type'],
            'input_files': task['input_files'],
            'output_dir': task['output_dir'],
            'status': task['status'],
            'created_at': task['created_at'],
            'updated_at': task['updated_at'],
            'progress': task['progress'],
            'completed_files': task['completed_files'],
            'failed_files': task['failed_files'],
            'checkpoints': task['checkpoints'],
            'last_checkpoint_id': task.get('last_checkpoint_id'),
            'last_progress': task.get('last_progress', 0)
        }
        
        task_file = os.path.join(self.checkpoint_dir, f'task_{task_id}.json')
        with open(task_file, 'w', encoding='utf-8') as f:
            json.dump(task_metadata, f, ensure_ascii=False, indent=2)
    
    def _load_task(self, task_id: str) -> Optional[Dict]:
        """
        加载任务状态
        
        Args:
            task_id: 任务ID
            
        Returns:
            任务数据
        """
        task_file = os.path.join(self.checkpoint_dir, f'task_{task_id}.json')
        if os.path.exists(task_file):
            try:
                with open(task_file, 'r', encoding='utf-8') as f:
                    task = json.load(f)
                    self.tasks[task_id] = task
                    return task
            except Exception:
                pass
        return None
    
    def _load_tasks(self):
        """加载所有任务"""
        for file in os.listdir(self.checkpoint_dir):
            if file.startswith('task_') and file.endswith('.json'):
                task_id = file[5:-5]
                self._load_task(task_id)
    
    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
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
        if task_id not in self.tasks:
            return
        
        # 删除任务文件
        task_file = os.path.join(self.checkpoint_dir, f'task_{task_id}.json')
        if os.path.exists(task_file):
            os.remove(task_file)
        
        # 删除相关检查点文件
        for checkpoint in self.tasks[task_id].get('checkpoints', []):
            self._delete_checkpoint_file(task_id, checkpoint['checkpoint_id'])
        
        del self.tasks[task_id]
    
    def cleanup_old_tasks(self, days: int = 7):
        """
        清理旧任务
        
        Args:
            days: 保留天数
        """
        cutoff_date = datetime.now() - timedelta(days=days)
        
        tasks_to_delete = []
        for task_id, task in self.tasks.items():
            try:
                created_at = datetime.fromisoformat(task['created_at'])
                if created_at < cutoff_date:
                    tasks_to_delete.append(task_id)
            except Exception:
                continue
        
        for task_id in tasks_to_delete:
            self.delete_task(task_id)
    
    def get_task_statistics(self) -> Dict[str, Any]:
        """
        获取任务统计信息
        
        Returns:
            统计信息
        """
        total_tasks = len(self.tasks)
        status_counts: Dict[str, int] = {}
        for task in self.tasks.values():
            status = task.get('status', 'unknown')
            status_counts[status] = status_counts.get(status, 0) + 1
        
        completed_tasks = [task for task in self.tasks.values() if task.get('status') == 'completed']
        total_time = 0
        for task in completed_tasks:
            try:
                created_at = datetime.fromisoformat(task['created_at'])
                updated_at = datetime.fromisoformat(task['updated_at'])
                total_time += (updated_at - created_at).total_seconds()
            except Exception:
                continue
        
        average_time = total_time / len(completed_tasks) if completed_tasks else 0
        
        return {
            'total_tasks': total_tasks,
            'status_counts': status_counts,
            'completed_tasks': len(completed_tasks),
            'average_completion_time': average_time,
            'storage_usage_mb': self._get_total_storage_usage(),
            'max_storage_mb': self.MAX_TOTAL_STORAGE_MB
        }