#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
质量检测器模块

负责检查数据质量，包括PII检测、毒性过滤、长度分布分析等功能，
确保数据符合质量标准。
"""

import re
import numpy as np
from .security_compliance import SecurityCompliance

class QualityChecker:
    """
    质量检测器类
    
    负责数据质量检查，包括：
    1. PII（个人身份信息）检测
    2. 敏感信息脱敏
    3. 合规性检查
    4. 毒性检测
    5. 长度分布分析
    6. 低质量数据过滤
    """
    
    def __init__(self):
        """
        初始化质量检测器
        
        加载安全合规处理器
        """
        self.security_compliance = SecurityCompliance()  # 安全合规处理器
    
    def detect_pii(self, text):
        """
        检测文本中的个人身份信息
        
        Args:
            text: 输入文本
            
        Returns:
            检测到的PII信息
        """
        return self.security_compliance.detect_pii(text)
    
    def mask_pii(self, text, masking_strategy='replace'):
        """
        脱敏处理敏感信息
        
        Args:
            text: 输入文本
            masking_strategy: 脱敏策略
            
        Returns:
            脱敏后的文本
        """
        return self.security_compliance.mask_pii(text, masking_strategy)
    
    def check_compliance(self, data):
        """
        检查数据合规性
        
        Args:
            data: 待检查的数据
            
        Returns:
            合规性检查结果
        """
        return self.security_compliance.check_compliance(data)
    
    def generate_compliance_report(self, data):
        """
        生成合规性报告
        
        Args:
            data: 待检查的数据
            
        Returns:
            合规性报告
        """
        return self.security_compliance.generate_compliance_report(data)
    
    def check_toxicity(self, text):
        """
        检测文本中的毒性内容
        
        Args:
            text: 输入文本
            
        Returns:
            毒性得分
        """
        toxic_patterns = [
            r'fuck', r'shit', r'bitch', r'damn', r'操', r'妈', r'滚', r'死'
        ]
        toxicity_score = 0
        for pattern in toxic_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                toxicity_score += 1
        return toxicity_score
    
    def analyze_length_distribution(self, texts):
        """
        分析文本长度分布
        
        Args:
            texts: 文本列表
            
        Returns:
            长度分布统计信息
        """
        lengths = [len(text) for text in texts]
        return {
            'mean': np.mean(lengths),  # 平均值
            'median': np.median(lengths),  # 中位数
            'min': np.min(lengths),  # 最小值
            'max': np.max(lengths),  # 最大值
            'std': np.std(lengths)  # 标准差
        }
    
    def filter_low_quality(self, data, min_length=50, max_length=10000, max_toxicity=0):
        """
        过滤低质量数据
        
        Args:
            data: 数据列表
            min_length: 最小长度
            max_length: 最大长度
            max_toxicity: 最大毒性得分
            
        Returns:
            过滤后的数据列表
        """
        filtered_data = []
        for item in data:
            # 合并文本内容
            text = item.get('output', '') + item.get('input', '') + item.get('instruction', '')
            # 检查长度
            if len(text) < min_length or len(text) > max_length:
                continue
            # 检查毒性
            if self.check_toxicity(text) > max_toxicity:
                continue
            # 检查PII
            if self.detect_pii(text):
                continue
            # 添加到过滤后的数据
            filtered_data.append(item)
        return filtered_data