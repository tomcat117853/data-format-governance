#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文本处理器模块

负责文本的清洗、重组和分析，
支持多语言处理、代码块识别和特殊元素解析。
"""

import re
from .code_block_recognizer import CodeBlockRecognizer
from .multilang_processor import MultilangProcessor
from .special_element_parser import SpecialElementParser

class TextProcessor:
    """
    文本处理器类
    
    负责文本的处理，包括：
    1. 文本清洗和标准化
    2. 多语言检测和处理
    3. 代码块识别和格式化
    4. 特殊元素（数学公式、化学结构等）解析
    5. 段落重组
    6. 表格恢复
    """
    
    def __init__(self):
        """
        初始化文本处理器
        
        尝试加载spacy模型，初始化各个处理器
        """
        try:
            import spacy
            self.nlp = spacy.load('zh_core_web_sm')
            self.use_spacy = True
        except Exception:
            self.use_spacy = False
        
        # 初始化各个处理器
        self.code_recognizer = CodeBlockRecognizer()  # 代码块识别器
        self.multilang_processor = MultilangProcessor()  # 多语言处理器
        self.special_element_parser = SpecialElementParser()  # 特殊元素解析器
    
    def clean_text(self, text):
        """
        清洗文本
        
        Args:
            text: 输入文本
            
        Returns:
            清洗后的文本
        """
        # 使用多语言处理器进行标准化
        text = self.multilang_processor.normalize_text(text)
        # 额外的清理：替换多个空格为单个空格
        text = re.sub(r'[ \t]+', ' ', text)
        # 替换多个换行符为单个换行符
        text = re.sub(r'\s*[\r\n]+\s*', '\n', text)
        # 去除首尾空白
        return text.strip()
    
    def detect_language(self, text):
        """
        检测文本语言
        
        Args:
            text: 输入文本
            
        Returns:
            语言检测结果
        """
        return self.multilang_processor.detect_language(text)
    
    def detect_mixed_languages(self, text):
        """
        检测混合语言
        
        Args:
            text: 输入文本
            
        Returns:
            语言检测结果列表
        """
        return self.multilang_processor.detect_mixed_languages(text)
    
    def process_mixed_text(self, text):
        """
        处理混合文本
        
        Args:
            text: 输入文本
            
        Returns:
            处理后的文本
        """
        return self.multilang_processor.process_mixed_text(text)
    
    def get_language_stats(self, text):
        """
        获取文本语言统计信息
        
        Args:
            text: 输入文本
            
        Returns:
            语言统计信息
        """
        return self.multilang_processor.get_language_stats(text)
    
    def detect_special_elements(self, text):
        """
        检测文本中的特殊元素
        
        Args:
            text: 输入文本
            
        Returns:
            特殊元素字典
        """
        return self.special_element_parser.detect_all_special_elements(text)
    
    def extract_special_elements(self, text):
        """
        提取文本中的特殊元素
        
        Args:
            text: 输入文本
            
        Returns:
            (清理后的文本, 特殊元素字典)
        """
        return self.special_element_parser.extract_special_elements(text)
    
    def restore_special_elements(self, text, elements):
        """
        恢复文本中的特殊元素
        
        Args:
            text: 清理后的文本
            elements: 特殊元素字典
            
        Returns:
            恢复后的文本
        """
        return self.special_element_parser.restore_special_elements(text, elements)
    
    def analyze_special_elements(self, text):
        """
        分析文本中的特殊元素
        
        Args:
            text: 输入文本
            
        Returns:
            分析结果
        """
        return self.special_element_parser.analyze_special_elements(text)
    
    def reorganize_paragraphs(self, text):
        """
        重组段落
        
        将文本按句子分割，每3个句子组成一个段落
        
        Args:
            text: 输入文本
            
        Returns:
            重组后的文本
        """
        # 按句号、感叹号、问号等分割句子
        sentences = re.split(r'[。！？.!?]', text)
        paragraphs = []
        current_paragraph = []
        
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence:
                current_paragraph.append(sentence)
                # 每3个句子组成一个段落
                if len(current_paragraph) >= 3:
                    paragraphs.append('。'.join(current_paragraph) + '。')
                    current_paragraph = []
        
        # 处理剩余的句子
        if current_paragraph:
            paragraphs.append('。'.join(current_paragraph) + '。')
        
        # 用空行分隔段落
        return '\n\n'.join(paragraphs)
    
    def identify_code_blocks(self, text):
        """
        识别代码块
        
        Args:
            text: 输入文本
            
        Returns:
            代码块列表
        """
        return self.code_recognizer.recognize_code_blocks(text)
    
    def detect_code_blocks(self, text):
        """
        检测代码块并格式化
        
        Args:
            text: 输入文本
            
        Returns:
            包含格式化代码块的文本
        """
        # 识别代码块
        code_blocks = self.code_recognizer.recognize_code_blocks(text)
        
        # 按行号倒序处理，避免影响后续行号
        lines = text.split('\n')
        for block in sorted(code_blocks, key=lambda x: x['start_line'], reverse=True):
            # 替换为格式化的代码块
            formatted_code = self.code_recognizer.format_code_block(
                block['content'], block['language']
            )
            # 替换代码块
            del lines[block['start_line']:block['end_line'] + 1]
            lines.insert(block['start_line'], formatted_code)
        
        return '\n'.join(lines)
    
    def extract_code_blocks(self, text):
        """
        提取代码块
        
        Args:
            text: 输入文本
            
        Returns:
            (清理后的文本, 代码块列表)
        """
        return self.code_recognizer.extract_code_blocks(text)
    
    def insert_code_blocks(self, text, code_blocks):
        """
        插入代码块
        
        Args:
            text: 清理后的文本
            code_blocks: 代码块列表
            
        Returns:
            包含代码块的文本
        """
        return self.code_recognizer.insert_code_blocks(text, code_blocks)
    
    def restore_tables(self, text):
        """
        恢复表格
        
        Args:
            text: 输入文本
            
        Returns:
            表格列表
        """
        # 匹配表格行
        table_pattern = re.compile(r'\|.*?\|', re.MULTILINE)
        table_lines = table_pattern.findall(text)
        tables = []
        current_table = []
        
        for line in table_lines:
            if '|' in line:
                current_table.append(line)
            else:
                if current_table:
                    tables.append('\n'.join(current_table))
                    current_table = []
        
        # 处理剩余的表格行
        if current_table:
            tables.append('\n'.join(current_table))
        
        return tables