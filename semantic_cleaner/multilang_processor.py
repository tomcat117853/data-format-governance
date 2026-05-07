#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
多语言处理器模块

负责处理多语言文本，支持编码检测、语言识别、文本标准化等功能，
支持中日韩与拉丁字母混排的处理。
"""

import chardet
import langdetect
from langdetect import detect, LangDetectException
import unicodedata
from typing import Dict, Tuple, List

class MultilangProcessor:
    """
    多语言处理器类
    
    负责处理多语言文本，包括：
    1. 编码检测和处理
    2. 语言识别
    3. 文本标准化
    4. 混合语言检测
    5. 字符类型识别（CJK、拉丁字符）
    6. 文件读写（自动处理编码）
    """
    
    def __init__(self):
        """
        初始化多语言处理器
        """
        pass

    def detect_encoding(self, text: bytes) -> Tuple[str, float]:
        """
        检测文本编码
        
        Args:
            text: 字节数据
            
        Returns:
            (编码名称, 置信度)
        """
        result = chardet.detect(text)
        return result['encoding'], result['confidence']

    def detect_language(self, text: str) -> Tuple[str, float]:
        """
        检测文本语言
        
        Args:
            text: 文本内容
            
        Returns:
            (语言代码, 置信度)
        """
        try:
            # 使用langdetect检测语言
            language = detect(text)
            # 简单的置信度计算
            confidence = 0.8 if len(text) > 100 else 0.6
            return language, confidence
        except LangDetectException:
            return 'unknown', 0.0

    def normalize_text(self, text: str) -> str:
        """
        标准化文本
        
        Args:
            text: 输入文本
            
        Returns:
            标准化后的文本
        """
        # 全角转半角
        text = self.fullwidth_to_halfwidth(text)
        # 统一换行符
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        # 移除多余空白（保留换行符）
        import re
        # 处理行内多余空格，保留换行
        lines = text.split('\n')
        lines = [re.sub(r'[ \t]+', ' ', line).strip() for line in lines]
        # 移除空行
        lines = [line for line in lines if line]
        return '\n'.join(lines)

    def fullwidth_to_halfwidth(self, text: str) -> str:
        """
        全角转半角
        
        Args:
            text: 输入文本
            
        Returns:
            转换后的文本
        """
        result = []
        for char in text:
            code = ord(char)
            if code == 0x3000:
                code = 0x0020
            elif 0xFF01 <= code <= 0xFF5E:
                code -= 0xFEE0
            result.append(chr(code))
        return ''.join(result)

    def detect_mixed_languages(self, text: str) -> List[Dict]:
        """
        检测混合语言
        
        Args:
            text: 输入文本
            
        Returns:
            语言检测结果列表
        """
        # 简单的混合语言检测
        # 这里可以实现更复杂的算法，比如滑动窗口检测
        results = []
        
        # 检测整体语言
        lang, conf = self.detect_language(text)
        results.append({
            'language': lang,
            'confidence': conf,
            'text': text,
            'start': 0,
            'end': len(text)
        })
        
        # 检测中日韩字符
        cjk_chars = []
        for i, char in enumerate(text):
            if self.is_cjk(char):
                cjk_chars.append(i)
        
        if cjk_chars:
            results.append({
                'language': 'cjk',
                'confidence': 0.9,
                'text': ''.join([text[i] for i in cjk_chars]),
                'start': cjk_chars[0],
                'end': cjk_chars[-1] + 1
            })
        
        # 检测拉丁字符
        latin_chars = []
        for i, char in enumerate(text):
            if self.is_latin(char):
                latin_chars.append(i)
        
        if latin_chars:
            results.append({
                'language': 'latin',
                'confidence': 0.9,
                'text': ''.join([text[i] for i in latin_chars]),
                'start': latin_chars[0],
                'end': latin_chars[-1] + 1
            })
        
        return results

    def is_cjk(self, char: str) -> bool:
        """
        判断字符是否为中日韩字符
        
        Args:
            char: 字符
            
        Returns:
            是否为中日韩字符
        """
        code = ord(char)
        # CJK统一表意文字
        if 0x4E00 <= code <= 0x9FFF:
            return True
        # CJK标点符号
        if 0x3000 <= code <= 0x303F:
            return True
        # 韩文字母
        if 0xAC00 <= code <= 0xD7AF:
            return True
        # 日文字母
        if 0x3040 <= code <= 0x30FF:
            return True
        return False

    def is_latin(self, char: str) -> bool:
        """
        判断字符是否为拉丁字符
        
        Args:
            char: 字符
            
        Returns:
            是否为拉丁字符
        """
        code = ord(char)
        return (0x0020 <= code <= 0x007E) or (0x00A0 <= code <= 0x00FF)

    def process_mixed_text(self, text: str) -> str:
        """
        处理混合文本
        
        Args:
            text: 输入文本
            
        Returns:
            处理后的文本
        """
        # 标准化文本
        text = self.normalize_text(text)
        
        # 检测混合语言
        lang_results = self.detect_mixed_languages(text)
        
        # 这里可以根据语言检测结果进行更复杂的处理
        # 比如对不同语言使用不同的处理策略
        
        return text

    def get_language_stats(self, text: str) -> Dict[str, float]:
        """
        获取文本语言统计信息
        
        Args:
            text: 输入文本
            
        Returns:
            语言统计信息
        """
        stats = {
            'total_chars': len(text),
            'cjk_chars': 0,
            'latin_chars': 0,
            'other_chars': 0,
            'languages': {}
        }
        
        for char in text:
            if self.is_cjk(char):
                stats['cjk_chars'] += 1
            elif self.is_latin(char):
                stats['latin_chars'] += 1
            else:
                stats['other_chars'] += 1
        
        # 检测主要语言
        lang, conf = self.detect_language(text)
        stats['languages'][lang] = conf
        
        return stats

    def translate_to_english(self, text: str, source_lang: str = None) -> str:
        """
        翻译文本到英文
        
        Args:
            text: 输入文本
            source_lang: 源语言代码
            
        Returns:
            翻译后的文本
        """
        try:
            # 这里可以集成翻译API
            # 暂时返回原文
            return text
        except Exception as e:
            print(f"翻译失败: {e}")
            return text

    def detect_encoding_from_file(self, file_path: str) -> Tuple[str, float]:
        """
        从文件检测编码
        
        Args:
            file_path: 文件路径
            
        Returns:
            (编码名称, 置信度)
        """
        try:
            with open(file_path, 'rb') as f:
                sample = f.read(4096)
            return self.detect_encoding(sample)
        except Exception as e:
            print(f"检测文件编码失败: {e}")
            return 'utf-8', 0.5

    def read_file_with_encoding(self, file_path: str) -> str:
        """
        根据检测到的编码读取文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            文件内容
        """
        encoding, _ = self.detect_encoding_from_file(file_path)
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                return f.read()
        except Exception:
            # 尝试使用utf-8
            try:
                with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                    return f.read()
            except:
                # 尝试使用gbk
                try:
                    with open(file_path, 'r', encoding='gbk', errors='replace') as f:
                        return f.read()
                except:
                    return ""

    def write_file_with_encoding(self, file_path: str, content: str, encoding: str = 'utf-8'):
        """
        以指定编码写入文件
        
        Args:
            file_path: 文件路径
            content: 文件内容
            encoding: 编码名称
        """
        try:
            with open(file_path, 'w', encoding=encoding) as f:
                f.write(content)
        except Exception as e:
            print(f"写入文件失败: {e}")