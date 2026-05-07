#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件读取器模块

提供统一的文件读取接口，支持多种文件类型的处理，
消除重复的文件处理逻辑。
"""

import os
from typing import Optional

class FileReader:
    """统一的文件读取策略类"""
    
    def __init__(self):
        """初始化文件读取器，按需加载处理器"""
        self._pdf_processor = None
        self._ocr_processor = None
    
    @property
    def pdf_processor(self):
        """延迟加载PDF处理器"""
        if self._pdf_processor is None:
            from .pdf_processor import PDFProcessor
            self._pdf_processor = PDFProcessor()
        return self._pdf_processor
    
    @property
    def ocr_processor(self):
        """延迟加载OCR处理器"""
        if self._ocr_processor is None:
            from .ocr_processor import OCRProcessor
            self._ocr_processor = OCRProcessor()
        return self._ocr_processor
    
    def read_file(self, file_path: str) -> str:
        """
        根据文件类型选择读取方式
        
        Args:
            file_path: 文件路径
            
        Returns:
            文件内容文本
            
        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 不支持的文件类型
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        ext = os.path.splitext(file_path)[1].lower()
        
        if ext in ['.txt', '.md', '.json']:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        elif ext == '.pdf':
            return self.pdf_processor.process_pdf(file_path)
        elif ext in ['.jpg', '.jpeg', '.png']:
            return self.ocr_processor.process_image(file_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}")
    
    def supports_file(self, file_path: str) -> bool:
        """
        检查是否支持该文件类型
        
        Args:
            file_path: 文件路径
            
        Returns:
            是否支持该文件类型
        """
        ext = os.path.splitext(file_path)[1].lower()
        return ext in ['.pdf', '.jpg', '.jpeg', '.png', '.txt', '.md', '.json']