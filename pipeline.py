#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据格式治理系统主流水线

这是数据格式治理系统的主入口文件，负责协调各个模块的工作流程，
实现从文件输入到标准化输出的完整处理流程。
"""

from format_parser.ocr_processor import OCRProcessor
from format_parser.pdf_processor import PDFProcessor
from semantic_cleaner.text_processor import TextProcessor
from standardizer.schema_validator import SchemaValidator
from standardizer.quality_checker import QualityChecker
from distributed_processor.ray_processor import RayProcessor
import os
import json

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
        self.ocr_processor = OCRProcessor()  # OCR处理器，用于处理图像文件
        self.pdf_processor = PDFProcessor()  # PDF处理器，用于处理PDF文件
        
        # 语义清洗层组件
        self.text_processor = TextProcessor()  # 文本处理器，用于清洗和重组文本
        
        # 标准化转换层组件
        self.schema_validator = SchemaValidator()  # Schema验证器，用于格式转换和验证
        self.quality_checker = QualityChecker()  # 质量检测器，用于PII检测和质量分析
        
        # 分布式处理层组件
        self.ray_processor = RayProcessor()  # Ray处理器，用于并行处理大规模数据
    
    def process_file(self, file_path):
        """
        处理单个文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            标准化处理后的数据
        """
        # 获取文件扩展名，确定处理方式
        ext = os.path.splitext(file_path)[1].lower()
        
        # 根据文件类型选择不同的处理方式
        if ext in ['.pdf']:
            # 处理PDF文件
            text = self.pdf_processor.process_pdf(file_path)
        elif ext in ['.jpg', '.jpeg', '.png']:
            # 处理图像文件（使用OCR）
            text = self.ocr_processor.process_image(file_path)
        else:
            # 处理文本文件
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
        
        # 文本清洗和重组
        cleaned_text = self.text_processor.clean_text(text)  # 清洗文本
        reorganized_text = self.text_processor.reorganize_paragraphs(cleaned_text)  # 重组段落
        
        # 构建数据结构
        data = {
            'instruction': 'Process the following text',  # 指令
            'input': '',  # 输入（空，因为我们直接处理文本内容）
            'output': reorganized_text  # 处理后的输出文本
        }
        
        # 格式转换和验证
        validated_data = self.schema_validator.convert_to_format(data, 'alpaca')  # 转换为Alpaca格式
        
        # 质量检查
        quality_check = self.quality_checker.detect_pii(reorganized_text)  # 检测PII信息
        
        # 如果检测到PII信息，打印警告
        if quality_check:
            print(f"PII detected: {quality_check}")
        
        return validated_data
    
    def process_directory(self, input_dir, output_dir):
        """
        处理目录中的所有文件
        
        Args:
            input_dir: 输入目录路径
            output_dir: 输出目录路径
        """
        # 确保输出目录存在
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        # 获取目录中的所有文件
        files = [f for f in os.listdir(input_dir) if os.path.isfile(os.path.join(input_dir, f))]
        
        # 逐个处理文件
        for file in files:
            input_path = os.path.join(input_dir, file)  # 输入文件路径
            output_path = os.path.join(output_dir, f"{os.path.splitext(file)[0]}.json")  # 输出文件路径
            
            try:
                # 处理文件
                result = self.process_file(input_path)
                # 保存结果
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)
                print(f"Processed: {file}")
            except Exception as e:
                # 处理异常
                print(f"Error processing {file}: {str(e)}")
    
    def distributed_process(self, input_dir, output_dir):
        """
        分布式处理目录中的文件
        
        使用Ray进行并行处理，提高处理速度
        
        Args:
            input_dir: 输入目录路径
            output_dir: 输出目录路径
        """
        # 使用Ray处理器进行分布式处理
        self.ray_processor.process_directory(input_dir, output_dir)
        # 处理完成后关闭Ray
        self.ray_processor.shutdown()
    
    def run(self, input_path, output_path):
        """
        运行流水线
        
        根据输入路径类型（文件或目录）选择不同的处理方式
        
        Args:
            input_path: 输入路径（文件或目录）
            output_path: 输出路径（文件或目录）
        """
        if os.path.isdir(input_path):
            # 输入是目录
            if os.path.isdir(output_path):
                # 输出也是目录，使用分布式处理
                self.distributed_process(input_path, output_path)
            else:
                # 输出不是目录，提示错误
                print("Output path must be a directory when input is a directory")
        else:
            # 输入是文件
            if os.path.isdir(output_path):
                # 输出是目录，保存到目录中
                file_name = os.path.basename(input_path)
                output_file = os.path.join(output_path, f"{os.path.splitext(file_name)[0]}.json")
                result = self.process_file(input_path)
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)
            else:
                # 输出是文件，直接保存
                result = self.process_file(input_path)
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    """
    主函数
    
    当直接运行此文件时，处理data/input目录中的文件，输出到data/output目录
    """
    # 创建流水线实例
    pipeline = DataFormatGovernancePipeline()
    # 运行流水线
    pipeline.run('data/input', 'data/output')