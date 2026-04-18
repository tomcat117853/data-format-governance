import ray
import os
import time
from typing import List, Dict, Any
from .checkpoint_manager import CheckpointManager

@ray.remote
def process_file(file_path: str):
    from format_parser.ocr_processor import OCRProcessor
    from format_parser.pdf_processor import PDFProcessor
    from semantic_cleaner.text_processor import TextProcessor
    from standardizer.schema_validator import SchemaValidator
    from standardizer.quality_checker import QualityChecker
    
    ocr_processor = OCRProcessor()
    pdf_processor = PDFProcessor()
    text_processor = TextProcessor()
    schema_validator = SchemaValidator()
    quality_checker = QualityChecker()
    
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext in ['.pdf']:
        text = pdf_processor.process_pdf(file_path)
    elif ext in ['.jpg', '.jpeg', '.png']:
        text = ocr_processor.process_image(file_path)
    else:
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
    
    cleaned_text = text_processor.clean_text(text)
    reorganized_text = text_processor.reorganize_paragraphs(cleaned_text)
    
    data = {
        'instruction': 'Process the following text',
        'input': '',
        'output': reorganized_text
    }
    
    validated_data = schema_validator.convert_to_format(data, 'alpaca')
    quality_check = quality_checker.detect_pii(reorganized_text)
    
    if quality_check:
        print(f"PII detected in {file_path}: {quality_check}")
    
    return validated_data

class RayProcessor:
    def __init__(self, num_workers: int = 4):
        ray.init(ignore_reinit_error=True)
        self.num_workers = num_workers
        self.checkpoint_manager = CheckpointManager()
    
    def process_batch(self, files: List[str]) -> List[Dict[str, Any]]:
        futures = [process_file.remote(file) for file in files]
        results = ray.get(futures)
        return results
    
    def process_directory(self, input_dir: str, output_dir: str, task_id=None):
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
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
        ray.shutdown()