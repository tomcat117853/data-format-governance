import re
import numpy as np
from .security_compliance import SecurityCompliance

class QualityChecker:
    def __init__(self):
        self.security_compliance = SecurityCompliance()
    
    def detect_pii(self, text):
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
        toxic_patterns = [
            r'fuck', r'shit', r'bitch', r'damn', r'操', r'妈', r'滚', r'死'
        ]
        toxicity_score = 0
        for pattern in toxic_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                toxicity_score += 1
        return toxicity_score
    
    def analyze_length_distribution(self, texts):
        lengths = [len(text) for text in texts]
        return {
            'mean': np.mean(lengths),
            'median': np.median(lengths),
            'min': np.min(lengths),
            'max': np.max(lengths),
            'std': np.std(lengths)
        }
    
    def filter_low_quality(self, data, min_length=50, max_length=10000, max_toxicity=0):
        filtered_data = []
        for item in data:
            text = item.get('output', '') + item.get('input', '') + item.get('instruction', '')
            if len(text) < min_length or len(text) > max_length:
                continue
            if self.check_toxicity(text) > max_toxicity:
                continue
            if self.detect_pii(text):
                continue
            filtered_data.append(item)
        return filtered_data