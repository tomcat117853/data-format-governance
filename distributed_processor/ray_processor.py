#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ray处理器模块

负责分布式处理大规模数据，
基于Ray实现并行处理，支持断点续传和任务管理。
"""

import ray
import os
import json
import logging
from typing import List, Dict, Any, Callable
from .checkpoint_manager import CheckpointManager

logger = logging.getLogger(__name__)


@ray.remote(num_cpus=1)
class GenericProcessingWorker:
    """
    Ray Actor 模式的通用处理工作器
    
    使用Actor模式共享处理器实例，避免重复初始化。
    """
    
    def __init__(self, pipeline: Callable = None):
        """
        初始化工作器
        
        Args:
            pipeline: 自定义处理函数
        """
        self.pipeline = pipeline
    
    def process_item(self, item):
        """
        处理单个项目
        
        Args:
            item: 待处理的项目
            
        Returns:
            处理后的结果
        """
        if self.pipeline:
            return self.pipeline(item)
        return item


@ray.remote(num_cpus=1)
class DataGovernanceWorker:
    """
    Ray Actor 模式的数据治理工作器
    
    使用Actor模式共享处理器实例，避免重复初始化。
    """
    
    def __init__(self):
        """初始化工作器，创建共享的处理器实例"""
        try:
            from format_parser.file_reader import FileReader
            from semantic_cleaner.text_processor import TextProcessor
            from standardizer.schema_validator import SchemaValidator
            from standardizer.quality_checker import QualityChecker
            
            self.file_reader = FileReader()
            self.text_processor = TextProcessor()
            self.schema_validator = SchemaValidator()
            self.quality_checker = QualityChecker()
            self.initialized = True
        except Exception as e:
            logger.error(f"Failed to initialize DataGovernanceWorker: {str(e)}")
            self.initialized = False
    
    def process_file(self, file_path: str) -> Dict[str, Any]:
        """
        处理单个文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            处理后的结果
        """
        if not self.initialized:
            raise RuntimeError("Worker not properly initialized")
        
        try:
            text = self.file_reader.read_file(file_path)
            cleaned_text = self.text_processor.clean_text(text)
            reorganized_text = self.text_processor.reorganize_paragraphs(cleaned_text)
            
            data = {
                'instruction': 'Process the following text',
                'input': '',
                'output': reorganized_text
            }
            
            validated_data = self.schema_validator.convert_to_format(data, 'alpaca')
            quality_check = self.quality_checker.detect_pii(reorganized_text)
            
            if quality_check:
                logger.warning(f"PII detected in {file_path}: {quality_check}")
            
            return validated_data
            
        except Exception as e:
            logger.error(f"Error processing {file_path}: {str(e)}")
            raise


class RayProcessor:
    """
    Ray处理器类
    
    负责分布式处理大规模数据，包括：
    1. 并行处理文件
    2. 断点续传
    3. 任务管理
    4. 失败重试
    """
    
    def __init__(self, num_workers: int = 4):
        """
        初始化Ray处理器
        
        Args:
            num_workers: 并行工作器数量
        """
        ray.init(ignore_reinit_error=True, logging_level=logging.WARN)
        self.num_workers = num_workers
        self.checkpoint_manager = CheckpointManager()
        self.workers = []
        self.generic_workers = []
    
    def _create_data_workers(self):
        """创建数据治理工作器"""
        if not self.workers:
            self.workers = [DataGovernanceWorker.remote() for _ in range(self.num_workers)]
        return self.workers
    
    def _create_generic_workers(self, pipeline: Callable):
        """创建通用工作器"""
        if not self.generic_workers:
            self.generic_workers = [GenericProcessingWorker.remote(pipeline) for _ in range(self.num_workers)]
        return self.generic_workers
    
    def process_batch(self, items: List, pipeline: Callable = None) -> List[Any]:
        """
        批量处理项目
        
        Args:
            items: 项目列表
            pipeline: 自定义处理函数（可选）
            
        Returns:
            处理结果列表
        """
        if pipeline:
            workers = self._create_generic_workers(pipeline)
            results = []
            for i, item in enumerate(items):
                worker = workers[i % self.num_workers]
                results.append(worker.process_item.remote(item))
            return ray.get(results)
        else:
            workers = self._create_data_workers()
            results = []
            for i, item in enumerate(items):
                worker = workers[i % self.num_workers]
                results.append(worker.process_file.remote(item))
            return ray.get(results)
    
    def process_directory(self, input_dir: str, output_dir: str, pipeline: Callable = None, task_id=None):
        """
        处理目录中的文件
        
        Args:
            input_dir: 输入目录
            output_dir: 输出目录
            pipeline: 自定义处理函数（可选）
            task_id: 任务ID（用于断点续传）
            
        Returns:
            处理结果
        """
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        files = [os.path.join(input_dir, f) for f in os.listdir(input_dir) 
                 if os.path.isfile(os.path.join(input_dir, f))]
        
        if task_id:
            task = self.checkpoint_manager.get_task(task_id)
            if task:
                if task['status'] == 'completed':
                    return {'success': True, 'message': '任务已完成'}
                elif task['status'] in ['running', 'resumed', 'retrying']:
                    remaining_files = self.checkpoint_manager.resume_from_checkpoint(task_id)
                    if not remaining_files:
                        return {'success': True, 'message': '所有文件已处理完成'}
                    files = remaining_files
                    self.checkpoint_manager.start_task(task_id)
            else:
                task_id = self.checkpoint_manager.create_task('process_directory', files, output_dir)
                self.checkpoint_manager.start_task(task_id)
        else:
            task_id = self.checkpoint_manager.create_task('process_directory', files, output_dir)
            self.checkpoint_manager.start_task(task_id)
        
        try:
            total_files = len(files)
            results = []
            batch_size = min(self.num_workers, total_files)
            
            for i in range(0, total_files, batch_size):
                batch = files[i:i+batch_size]
                
                if pipeline:
                    batch_results = []
                    for file_path in batch:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                        result = pipeline(content)
                        batch_results.append(result)
                else:
                    batch_results = self.process_batch(batch)
                
                results.extend(batch_results)
                
                progress = (i + len(batch)) / total_files * 100
                for j, file_path in enumerate(batch):
                    try:
                        file_name = os.path.basename(file_path)
                        output_ext = '.txt' if pipeline else '.json'
                        output_path = os.path.join(output_dir, f"{os.path.splitext(file_name)[0]}{output_ext}")
                        if pipeline:
                            with open(output_path, 'w', encoding='utf-8') as f:
                                f.write(batch_results[j])
                        else:
                            with open(output_path, 'w', encoding='utf-8') as f:
                                json.dump(batch_results[j], f, ensure_ascii=False, indent=2)
                        self.checkpoint_manager.update_progress(task_id, progress, file_path)
                    except Exception as e:
                        logger.error(f"Failed to save {file_path}: {str(e)}")
                        self.checkpoint_manager.mark_file_failed(task_id, file_path, str(e))
            
            self.checkpoint_manager.complete_task(task_id)
            
            return {
                'success': True,
                'task_id': task_id,
                'total_files': total_files,
                'success_count': len(results),
                'error_count': 0
            }
        except Exception as e:
            logger.error(f"Error processing directory {input_dir}: {str(e)}")
            if task_id:
                self.checkpoint_manager.fail_task(task_id, str(e))
            return {'success': False, 'error': str(e)}
    
    def retry_failed(self, task_id: str) -> Dict[str, Any]:
        """
        重试失败的文件
        
        Args:
            task_id: 任务ID
            
        Returns:
            处理结果
        """
        failed_files = self.checkpoint_manager.retry_failed_files(task_id)
        if not failed_files:
            return {'success': False, 'error': '没有失败的文件需要重试'}
        
        task = self.checkpoint_manager.get_task(task_id)
        if not task:
            return {'success': False, 'error': '任务不存在'}
        
        output_dir = task['output_dir']
        
        try:
            results = self.process_batch(failed_files)
            
            for i, file_path in enumerate(failed_files):
                try:
                    file_name = os.path.basename(file_path)
                    output_path = os.path.join(output_dir, f"{os.path.splitext(file_name)[0]}.json")
                    with open(output_path, 'w', encoding='utf-8') as f:
                        json.dump(results[i], f, ensure_ascii=False, indent=2)
                except Exception as e:
                    logger.error(f"Failed to save {file_path}: {str(e)}")
                    self.checkpoint_manager.mark_file_failed(task_id, file_path, str(e))
            
            self.checkpoint_manager.complete_task(task_id)
            
            return {
                'success': True,
                'task_id': task_id,
                'total_files': len(failed_files),
                'success_count': len(results),
                'error_count': 0
            }
        except Exception as e:
            logger.error(f"Error retrying failed files for task {task_id}: {str(e)}")
            self.checkpoint_manager.fail_task(task_id, str(e))
            return {'success': False, 'error': str(e)}
    
    def get_task_status(self, task_id: str) -> Dict[str, Any]:
        """
        获取任务状态
        
        Args:
            task_id: 任务ID
            
        Returns:
            任务状态
        """
        task = self.checkpoint_manager.get_task(task_id)
        if not task:
            return {'success': False, 'error': '任务不存在'}
        return {'success': True, 'task': task}
    
    def shutdown(self):
        """
        关闭Ray和工作器
        """
        if self.workers:
            for worker in self.workers:
                ray.kill(worker)
            self.workers = []
        if self.generic_workers:
            for worker in self.generic_workers:
                ray.kill(worker)
            self.generic_workers = []
        ray.shutdown()