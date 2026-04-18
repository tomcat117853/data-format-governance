#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ray处理器模块

负责分布式处理大规模数据，
基于Ray实现并行处理，支持断点续传和任务管理。
"""

import ray
import os
import time
from typing import List, Dict, Any
from .checkpoint_manager import CheckpointManager

@ray.remote
def process_file(file_path: str):
    """
    远程处理单个文件
    
    Args:
        file_path: 文件路径
        
    Returns:
        处理后的结果
    """
    from format_parser.ocr_processor import OCRProcessor
    from format_parser.pdf_processor import PDFProcessor
    from semantic_cleaner.text_processor import TextProcessor
    from standardizer.schema_validator import SchemaValidator
    from standardizer.quality_checker import QualityChecker
    
    # 初始化处理器
    ocr_processor = OCRProcessor()
    pdf_processor = PDFProcessor()
    text_processor = TextProcessor()
    schema_validator = SchemaValidator()
    quality_checker = QualityChecker()
    
    # 根据文件类型选择处理方式
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext in ['.pdf']:
        text = pdf_processor.process_pdf(file_path)
    elif ext in ['.jpg', '.jpeg', '.png']:
        text = ocr_processor.process_image(file_path)
    else:
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
    
    # 文本处理和标准化
    cleaned_text = text_processor.clean_text(text)
    reorganized_text = text_processor.reorganize_paragraphs(cleaned_text)
    
    # 构建数据结构
    data = {
        'instruction': 'Process the following text',
        'input': '',
        'output': reorganized_text
    }
    
    # 格式转换和质量检查
    validated_data = schema_validator.convert_to_format(data, 'alpaca')
    quality_check = quality_checker.detect_pii(reorganized_text)
    
    # 检查PII信息
    if quality_check:
        print(f"PII detected in {file_path}: {quality_check}")
    
    return validated_data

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
        ray.init(ignore_reinit_error=True)  # 初始化Ray
        self.num_workers = num_workers  # 并行工作器数量
        self.checkpoint_manager = CheckpointManager()  # 检查点管理器
    
    def process_batch(self, files: List[str]) -> List[Dict[str, Any]]:
        """
        批量处理文件
        
        Args:
            files: 文件路径列表
            
        Returns:
            处理结果列表
        """
        # 提交远程任务
        futures = [process_file.remote(file) for file in files]
        # 获取结果
        results = ray.get(futures)
        return results
    
    def process_directory(self, input_dir: str, output_dir: str, task_id=None):
        """
        处理目录中的文件
        
        Args:
            input_dir: 输入目录
            output_dir: 输出目录
            task_id: 任务ID（用于断点续传）
            
        Returns:
            处理结果
        """
        # 确保输出目录存在
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        # 获取目录中的文件
        files = [os.path.join(input_dir, f) for f in os.listdir(input_dir) if os.path.isfile(os.path.join(input_dir, f))]
        
        # 处理断点续传
        if task_id:
            task = self.checkpoint_manager.get_task(task_id)
            if task:
                if task['status'] == 'completed':
                    return {'success': True, 'message': '任务已完成'}
                elif task['status'] in ['running', 'resumed', 'retrying']:
                    # 从检查点恢复
                    remaining_files = self.checkpoint_manager.resume_from_checkpoint(task_id)
                    if not remaining_files:
                        return {'success': True, 'message': '所有文件已处理完成'}
                    files = remaining_files
                    self.checkpoint_manager.start_task(task_id)
            else:
                # 创建新任务
                task_id = self.checkpoint_manager.create_task('process_directory', files, output_dir)
                self.checkpoint_manager.start_task(task_id)
        else:
            # 创建新任务
            task_id = self.checkpoint_manager.create_task('process_directory', files, output_dir)
            self.checkpoint_manager.start_task(task_id)
        
        try:
            total_files = len(files)
            results = []
            
            # 批量处理文件
            batch_size = min(self.num_workers, total_files)
            for i in range(0, total_files, batch_size):
                batch = files[i:i+batch_size]
                batch_results = self.process_batch(batch)
                results.extend(batch_results)
                
                # 更新进度
                progress = (i + len(batch)) / total_files * 100
                for j, file_path in enumerate(batch):
                    try:
                        # 保存结果
                        file_name = os.path.basename(file_path)
                        output_path = os.path.join(output_dir, f"{os.path.splitext(file_name)[0]}.json")
                        with open(output_path, 'w', encoding='utf-8') as f:
                            import json
                            json.dump(batch_results[j], f, ensure_ascii=False, indent=2)
                        self.checkpoint_manager.update_progress(task_id, progress, file_path)
                    except Exception as e:
                        self.checkpoint_manager.mark_file_failed(task_id, file_path, str(e))
            
            # 完成任务
            self.checkpoint_manager.complete_task(task_id)
            
            return {
                'success': True,
                'task_id': task_id,
                'total_files': total_files,
                'success_count': len(results),
                'error_count': 0
            }
        except Exception as e:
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
        # 获取失败的文件
        failed_files = self.checkpoint_manager.retry_failed_files(task_id)
        if not failed_files:
            return {'success': False, 'error': '没有失败的文件需要重试'}
        
        # 获取任务信息
        task = self.checkpoint_manager.get_task(task_id)
        if not task:
            return {'success': False, 'error': '任务不存在'}
        
        output_dir = task['output_dir']
        
        try:
            # 处理失败的文件
            results = self.process_batch(failed_files)
            
            for i, file_path in enumerate(failed_files):
                try:
                    # 保存结果
                    file_name = os.path.basename(file_path)
                    output_path = os.path.join(output_dir, f"{os.path.splitext(file_name)[0]}.json")
                    with open(output_path, 'w', encoding='utf-8') as f:
                        import json
                        json.dump(results[i], f, ensure_ascii=False, indent=2)
                except Exception as e:
                    self.checkpoint_manager.mark_file_failed(task_id, file_path, str(e))
            
            # 完成任务
            self.checkpoint_manager.complete_task(task_id)
            
            return {
                'success': True,
                'task_id': task_id,
                'total_files': len(failed_files),
                'success_count': len(results),
                'error_count': 0
            }
        except Exception as e:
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
        关闭Ray
        """
        ray.shutdown()