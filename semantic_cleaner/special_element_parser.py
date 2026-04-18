#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
特殊元素解析器模块

负责识别和处理文本中的特殊元素，
支持数学公式、化学结构、流程图等专业内容的解析。
"""

import re
import os
from typing import Dict, List, Any, Tuple

class SpecialElementParser:
    """
    特殊元素解析器类
    
    负责识别和处理文本中的特殊元素，包括：
    1. 数学公式（LaTeX、MathJax格式）
    2. 化学结构（SMILES、InChI、化学分子式）
    3. 流程图（Mermaid、Graphviz、PlantUML）
    4. 特殊元素的提取和恢复
    """
    
    def __init__(self):
        """
        初始化特殊元素解析器
        
        定义各种特殊元素的正则表达式模式
        """
        # 数学公式正则表达式
        self.math_patterns = {
            'inline_math': r'\\\((.*?)\\\)',  # 行内公式：\( ... \)
            'display_math': r'\\\[(.*?)\\\]',  # 块级公式：\[ ... \]
            'latex_env': r'\\begin\{equation\}(.*?)\\end\{equation\}',  # LaTeX equation环境
            'mathjax': r'\\\$\\\$(.*?)\\\$\\\$'  # MathJax格式：$$ ... $$
        }
        
        # 化学结构模式
        self.chemistry_patterns = {
            'smiles': r'[A-Za-z0-9@\+\-\(\)\[\]\\/=]{3,}',  # SMILES格式
            'inchi': r'InChI=1S\/.*?\/c.*?\/h.*',  # InChI格式
            'chemical_formula': r'[A-Z][a-z]?[0-9]*([A-Z][a-z]?[0-9]*)+'  # 化学分子式
        }
        
        # 流程图模式
        self.flowchart_patterns = {
            'mermaid': r'```mermaid[\\s\\S]*?```',  # Mermaid流程图
            'graphviz': r'```dot[\\s\\S]*?```',  # Graphviz DOT格式
            'plantuml': r'```plantuml[\\s\\S]*?```'  # PlantUML格式
        }

    def detect_math_formulas(self, text: str) -> List[Dict]:
        """
        检测文本中的数学公式
        
        Args:
            text: 输入文本
            
        Returns:
            数学公式列表
        """
        formulas = []
        for pattern_name, pattern in self.math_patterns.items():
            matches = re.finditer(pattern, text, re.DOTALL)
            for match in matches:
                formulas.append({
                    'type': pattern_name,
                    'content': match.group(1),
                    'start': match.start(),
                    'end': match.end()
                })
        return formulas

    def detect_chemical_structures(self, text: str) -> List[Dict]:
        """
        检测文本中的化学结构
        
        Args:
            text: 输入文本
            
        Returns:
            化学结构列表
        """
        structures = []
        for pattern_name, pattern in self.chemistry_patterns.items():
            matches = re.finditer(pattern, text)
            for match in matches:
                structures.append({
                    'type': pattern_name,
                    'content': match.group(0),
                    'start': match.start(),
                    'end': match.end()
                })
        return structures

    def detect_flowcharts(self, text: str) -> List[Dict]:
        """
        检测文本中的流程图
        
        Args:
            text: 输入文本
            
        Returns:
            流程图列表
        """
        flowcharts = []
        for pattern_name, pattern in self.flowchart_patterns.items():
            matches = re.finditer(pattern, text, re.DOTALL)
            for match in matches:
                flowcharts.append({
                    'type': pattern_name,
                    'content': match.group(0),
                    'start': match.start(),
                    'end': match.end()
                })
        return flowcharts

    def detect_all_special_elements(self, text: str) -> Dict[str, List[Dict]]:
        """
        检测文本中的所有特殊元素
        
        Args:
            text: 输入文本
            
        Returns:
            特殊元素字典
        """
        elements = {
            'math_formulas': self.detect_math_formulas(text),
            'chemical_structures': self.detect_chemical_structures(text),
            'flowcharts': self.detect_flowcharts(text)
        }
        return elements

    def extract_special_elements(self, text: str) -> Tuple[str, Dict[str, List[Dict]]]:
        """
        提取文本中的特殊元素
        
        Args:
            text: 输入文本
            
        Returns:
            (清理后的文本, 特殊元素字典)
        """
        elements = self.detect_all_special_elements(text)
        cleaned_text = text
        
        # 按位置倒序处理，避免影响后续位置
        all_elements = []
        for elem_type, elem_list in elements.items():
            for elem in elem_list:
                elem['category'] = elem_type
                all_elements.append(elem)
        
        # 按结束位置倒序排序
        all_elements.sort(key=lambda x: x['end'], reverse=True)
        
        for elem in all_elements:
            # 替换为占位符
            placeholder = f"[{elem['category'].replace('_', ' ').title()}: {elem['type']}]"
            cleaned_text = cleaned_text[:elem['start']] + placeholder + cleaned_text[elem['end':]]
        
        return cleaned_text, elements

    def process_math_formula(self, formula: str, format_type: str = 'latex') -> str:
        """
        处理数学公式
        
        Args:
            formula: 公式内容
            format_type: 输出格式
            
        Returns:
            处理后的公式
        """
        if format_type == 'latex':
            return f"\\({formula}\\)"
        elif format_type == 'mathml':
            # 这里可以集成MathJax或其他库进行转换
            return f"<math>{formula}</math>"
        else:
            return formula

    def process_chemical_structure(self, structure: str, structure_type: str) -> str:
        """
        处理化学结构
        
        Args:
            structure: 化学结构内容
            structure_type: 结构类型
            
        Returns:
            处理后的化学结构
        """
        if structure_type == 'smiles':
            return f"[SMILES: {structure}]"
        elif structure_type == 'inchi':
            return f"[InChI: {structure}]"
        elif structure_type == 'chemical_formula':
            return structure
        else:
            return structure

    def process_flowchart(self, flowchart: str, flowchart_type: str) -> str:
        """
        处理流程图
        
        Args:
            flowchart: 流程图内容
            flowchart_type: 流程图类型
            
        Returns:
            处理后的流程图
        """
        return flowchart

    def restore_special_elements(self, text: str, elements: Dict[str, List[Dict]]) -> str:
        """
        恢复文本中的特殊元素
        
        Args:
            text: 清理后的文本
            elements: 特殊元素字典
            
        Returns:
            恢复后的文本
        """
        restored_text = text
        
        # 按位置正序处理
        all_elements = []
        for elem_type, elem_list in elements.items():
            for elem in elem_list:
                elem['category'] = elem_type
                all_elements.append(elem)
        
        # 按开始位置正序排序
        all_elements.sort(key=lambda x: x['start'])
        
        offset = 0
        for elem in all_elements:
            placeholder = f"[{elem['category'].replace('_', ' ').title()}: {elem['type']}]"
            placeholder_pos = restored_text.find(placeholder, offset)
            if placeholder_pos != -1:
                # 恢复原始内容
                if elem['category'] == 'math_formulas':
                    if elem['type'] == 'inline_math':
                        content = f"\\({elem['content']}\\)"
                    elif elem['type'] == 'display_math':
                        content = f"\\[{elem['content']}\\]"
                    elif elem['type'] == 'latex_env':
                        content = f"\\begin{{equation}}{elem['content']}\\end{{equation}}"
                    elif elem['type'] == 'mathjax':
                        content = f"\\$\\${elem['content']}\\$\\$"
                    else:
                        content = elem['content']
                else:
                    content = elem['content']
                
                restored_text = restored_text[:placeholder_pos] + content + restored_text[placeholder_pos + len(placeholder):]
                offset = placeholder_pos + len(content)
        
        return restored_text

    def generate_placeholder(self, element: Dict) -> str:
        """
        为特殊元素生成占位符
        
        Args:
            element: 特殊元素字典
            
        Returns:
            占位符字符串
        """
        category = element.get('category', 'unknown')
        elem_type = element.get('type', 'unknown')
        return f"[{category.replace('_', ' ').title()}: {elem_type}]"

    def analyze_special_elements(self, text: str) -> Dict[str, Any]:
        """
        分析文本中的特殊元素
        
        Args:
            text: 输入文本
            
        Returns:
            分析结果
        """
        elements = self.detect_all_special_elements(text)
        
        analysis = {
            'total_elements': 0,
            'element_counts': {},
            'element_details': elements
        }
        
        for elem_type, elem_list in elements.items():
            count = len(elem_list)
            analysis['total_elements'] += count
            analysis['element_counts'][elem_type] = count
        
        return analysis