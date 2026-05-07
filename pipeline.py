#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据格式治理系统主流水线

这是数据格式治理系统的主入口文件，负责协调各个模块的工作流程，
实现从文件输入到标准化输出的完整处理流程。
"""

from format_parser.file_reader import FileReader
from semantic_cleaner.text_processor import TextProcessor
from standardizer.schema_validator import SchemaValidator
from standardizer.quality_checker import QualityChecker
from distributed_processor.ray_processor import RayProcessor
from logging_config import configure_logging, get_logger
import os
import json
import traceback

configure_logging(log_level="INFO")
logger = get_logger(__name__)


class DataFormatGovernancePipeline:
    """
    数据格式治理流水线类
    
    负责协调整个数据处理流程，包括：
    1. 格式解析（OCR、PDF处理）
    2. 语义清洗（文本处理、代码块识别）
    3. 标准化转换（Schema验证、格式转换）
    4. 质量检查（PII检测、毒性过滤）
    5. 分布式处理（并行处理大规模数据）
    """
    
    def __init__(self):
        """
        初始化流水线组件
        
        加载各个处理模块的实例，准备处理数据
        """
        # 格式解析层组件
        self.file_reader = FileReader()
        
        # 语义清洗层组件
        self.text_processor = TextProcessor()
        
        # 标准化转换层组件
        self.schema_validator = SchemaValidator()
        self.quality_checker = QualityChecker()
        
        # 分布式处理层组件
        self.ray_processor = RayProcessor()
        
        # 统计信息
        self.stats = {
            'total_files': 0,
            'success_count': 0,
            'error_count': 0,
            'pii_detected_count': 0,
            'errors': []
        }
    
    def process_file(self, file_path: str) -> dict:
        """
        处理单个文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            标准化处理后的数据
            
        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 不支持的文件类型
            Exception: 处理过程中的其他错误
        """
        logger.info(f"Processing file: {file_path}")
        
        try:
            # 使用统一的文件读取器读取文件
            text = self.file_reader.read_file(file_path)
            
            # 文本清洗和重组
            cleaned_text = self.text_processor.clean_text(text)
            reorganized_text = self.text_processor.reorganize_paragraphs(cleaned_text)
            
            # 构建数据结构
            data = {
                'instruction': 'Process the following text',
                'input': '',
                'output': reorganized_text
            }
            
            # 格式转换和验证
            validated_data = self.schema_validator.convert_to_format(data, 'alpaca')
            
            # 质量检查
            pii_result = self.quality_checker.detect_pii(reorganized_text)
            
            # 如果检测到PII信息，记录警告
            if pii_result:
                logger.warning(f"PII detected in {file_path}: {pii_result}")
                self.stats['pii_detected_count'] += 1
            
            logger.debug(f"Successfully processed file: {file_path}")
            return validated_data
            
        except FileNotFoundError:
            logger.error(f"File not found: {file_path}")
            raise
        except ValueError as e:
            logger.error(f"Unsupported file type or invalid data: {file_path} - {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Error processing {file_path}: {str(e)}")
            logger.debug(f"Traceback: {traceback.format_exc()}")
            raise
    
    def process_directory(self, input_dir: str, output_dir: str) -> dict:
        """
        处理目录中的所有文件
        
        Args:
            input_dir: 输入目录路径
            output_dir: 输出目录路径
            
        Returns:
            处理结果统计信息
        """
        # 重置统计信息
        self.stats = {
            'total_files': 0,
            'success_count': 0,
            'error_count': 0,
            'pii_detected_count': 0,
            'errors': []
        }
        
        # 验证输入目录
        if not os.path.exists(input_dir):
            logger.error(f"Input directory does not exist: {input_dir}")
            raise FileNotFoundError(f"Input directory does not exist: {input_dir}")
        
        # 确保输出目录存在
        if not os.path.exists(output_dir):
            logger.info(f"Creating output directory: {output_dir}")
            os.makedirs(output_dir)
        
        # 获取目录中的所有文件
        files = [f for f in os.listdir(input_dir) if os.path.isfile(os.path.join(input_dir, f))]
        self.stats['total_files'] = len(files)
        
        logger.info(f"Found {len(files)} files to process in {input_dir}")
        
        # 逐个处理文件
        for file in files:
            input_path = os.path.join(input_dir, file)
            output_path = os.path.join(output_dir, f"{os.path.splitext(file)[0]}.json")
            
            try:
                # 处理文件
                result = self.process_file(input_path)
                
                # 保存结果
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)
                
                self.stats['success_count'] += 1
                logger.info(f"Processed: {file} ({self.stats['success_count']}/{self.stats['total_files']})")
                
            except Exception as e:
                self.stats['error_count'] += 1
                error_info = {
                    'file': file,
                    'error': str(e),
                    'traceback': traceback.format_exc()
                }
                self.stats['errors'].append(error_info)
                logger.error(f"Error processing {file}: {str(e)}")
        
        logger.info(f"Directory processing completed. Success: {self.stats['success_count']}, Error: {self.stats['error_count']}")
        return self.stats
    
    def distributed_process(self, input_dir: str, output_dir: str) -> dict:
        """
        分布式处理目录中的文件
        
        使用Ray进行并行处理，提高处理速度
        
        Args:
            input_dir: 输入目录路径
            output_dir: 输出目录路径
            
        Returns:
            处理结果
        """
        logger.info(f"Starting distributed processing of {input_dir}")
        
        try:
            result = self.ray_processor.process_directory(input_dir, output_dir)
            logger.info(f"Distributed processing completed: {result}")
            return result
        except Exception as e:
            logger.error(f"Distributed processing failed: {str(e)}")
            logger.debug(f"Traceback: {traceback.format_exc()}")
            raise
        finally:
            # 确保关闭Ray
            try:
                self.ray_processor.shutdown()
            except Exception as shutdown_error:
                logger.warning(f"Error shutting down Ray: {str(shutdown_error)}")
    
    def run(self, input_path: str, output_path: str) -> dict:
        """
        运行流水线
        
        根据输入路径类型（文件或目录）选择不同的处理方式
        
        Args:
            input_path: 输入路径（文件或目录）
            output_path: 输出路径（文件或目录）
            
        Returns:
            处理结果
        """
        logger.info(f"Starting pipeline with input: {input_path}, output: {output_path}")
        
        try:
            if os.path.isdir(input_path):
                # 输入是目录
                if os.path.isdir(output_path):
                    # 输出也是目录，使用分布式处理
                    return self.distributed_process(input_path, output_path)
                else:
                    error_msg = "Output path must be a directory when input is a directory"
                    logger.error(error_msg)
                    raise ValueError(error_msg)
            else:
                # 输入是文件
                if not os.path.exists(input_path):
                    error_msg = f"Input file does not exist: {input_path}"
                    logger.error(error_msg)
                    raise FileNotFoundError(error_msg)
                
                if os.path.isdir(output_path):
                    # 输出是目录，保存到目录中
                    file_name = os.path.basename(input_path)
                    output_file = os.path.join(output_path, f"{os.path.splitext(file_name)[0]}.json")
                    result = self.process_file(input_path)
                    with open(output_file, 'w', encoding='utf-8') as f:
                        json.dump(result, f, ensure_ascii=False, indent=2)
                    logger.info(f"Saved result to: {output_file}")
                    return {'success': True, 'output_file': output_file}
                else:
                    # 输出是文件，直接保存
                    result = self.process_file(input_path)
                    with open(output_path, 'w', encoding='utf-8') as f:
                        json.dump(result, f, ensure_ascii=False, indent=2)
                    logger.info(f"Saved result to: {output_path}")
                    return {'success': True, 'output_file': output_path}
                    
        except Exception as e:
            logger.error(f"Pipeline execution failed: {str(e)}")
            logger.debug(f"Traceback: {traceback.format_exc()}")
            raise


if __name__ == "__main__":
    """
    主函数
    
    当直接运行此文件时，处理data/input目录中的文件，输出到data/output目录
    """
    try:
        # 创建流水线实例
        pipeline = DataFormatGovernancePipeline()
        # 运行流水线
        pipeline.run('data/input', 'data/output')
        logger.info("Pipeline completed successfully")
    except Exception as e:
        logger.critical(f"Pipeline failed with error: {str(e)}", exc_info=True)
        exit(1)