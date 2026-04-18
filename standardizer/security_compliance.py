#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
安全合规模块

负责数据安全和合规性检查，包括PII检测、敏感信息脱敏、审计日志等功能，
确保数据处理符合安全合规要求。
"""

import re
import json
import os
import time
import hashlib
from datetime import datetime
from typing import Dict, List, Any

class SecurityCompliance:
    """
    安全合规类
    
    负责数据安全和合规性管理，包括：
    1. PII（个人身份信息）检测
    2. 敏感信息脱敏
    3. 审计日志记录
    4. 合规性检查
    5. 合规性报告生成
    """
    
    def __init__(self, audit_dir='logs/audit'):
        """
        初始化安全合规模块
        
        Args:
            audit_dir: 审计日志存储目录
        """
        self.audit_dir = audit_dir
        os.makedirs(self.audit_dir, exist_ok=True)
        self.pii_patterns = {
            'email': r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
            'phone': r'1[3-9]\d{9}',
            'id_card': r'[1-9]\d{5}(18|19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}[0-9Xx]',
            'bank_card': r'\d{16,19}',
            'name': r'[\u4e00-\u9fa5]{2,4}',
            'address': r'[\u4e00-\u9fa5]+[省市县区镇村街道路号]+'
        }

    def detect_pii(self, text: str) -> Dict[str, List[str]]:
        """
        检测文本中的敏感信息
        
        Args:
            text: 输入文本
            
        Returns:
            敏感信息字典
        """
        detected_pii = {}
        for pii_type, pattern in self.pii_patterns.items():
            matches = re.findall(pattern, text)
            if matches:
                detected_pii[pii_type] = matches
        return detected_pii

    def mask_pii(self, text: str, masking_strategy: str = 'replace') -> str:
        """
        脱敏处理敏感信息
        
        Args:
            text: 输入文本
            masking_strategy: 脱敏策略 (replace, hash, redact)
            
        Returns:
            脱敏后的文本
        """
        masked_text = text
        
        for pii_type, pattern in self.pii_patterns.items():
            def replace_func(match):
                if masking_strategy == 'replace':
                    if pii_type == 'email':
                        email = match.group(0)
                        parts = email.split('@')
                        if len(parts[0]) > 2:
                            return parts[0][:2] + '*' * (len(parts[0]) - 2) + '@' + parts[1]
                        else:
                            return parts[0] + '@' + parts[1]
                    elif pii_type == 'phone':
                        phone = match.group(0)
                        return phone[:3] + '****' + phone[-4:]
                    elif pii_type == 'id_card':
                        id_card = match.group(0)
                        return id_card[:6] + '********' + id_card[-4:]
                    elif pii_type == 'bank_card':
                        card = match.group(0)
                        return card[:4] + ' **** **** ' + card[-4:]
                    elif pii_type == 'name':
                        name = match.group(0)
                        if len(name) > 1:
                            return name[0] + '*' * (len(name) - 1)
                        else:
                            return name
                    elif pii_type == 'address':
                        address = match.group(0)
                        if len(address) > 4:
                            return address[:2] + '***' + address[-2:]
                        else:
                            return address
                    else:
                        return '***'
                elif masking_strategy == 'hash':
                    return hashlib.md5(match.group(0).encode()).hexdigest()[:8]
                elif masking_strategy == 'redact':
                    return '[REDACTED]'
                else:
                    return '***'
            
            masked_text = re.sub(pattern, replace_func, masked_text)
        
        return masked_text

    def log_audit(self, action: str, user: str, resource: str, details: Dict[str, Any]):
        """
        记录审计日志
        
        Args:
            action: 操作类型
            user: 操作用户
            resource: 操作资源
            details: 详细信息
        """
        audit_log = {
            'timestamp': datetime.now().isoformat(),
            'action': action,
            'user': user,
            'resource': resource,
            'details': details,
            'ip': self._get_ip(),
            'user_agent': self._get_user_agent()
        }
        
        # 保存审计日志
        self._save_audit_log(audit_log)

    def _save_audit_log(self, audit_log: Dict[str, Any]):
        """
        保存审计日志到文件
        
        Args:
            audit_log: 审计日志字典
        """
        date_str = datetime.now().strftime('%Y%m%d')
        file_path = os.path.join(self.audit_dir, f'audit_{date_str}.jsonl')
        
        with open(file_path, 'a', encoding='utf-8') as f:
            f.write(json.dumps(audit_log, ensure_ascii=False) + '\n')

    def _get_ip(self) -> str:
        """
        获取客户端IP
        
        Returns:
            IP地址
        """
        # 这里可以从请求中获取真实IP
        return '127.0.0.1'

    def _get_user_agent(self) -> str:
        """
        获取用户代理
        
        Returns:
            用户代理字符串
        """
        # 这里可以从请求中获取真实用户代理
        return 'Mozilla/5.0'

    def get_audit_logs(self, start_time=None, end_time=None, action=None) -> List[Dict[str, Any]]:
        """
        获取审计日志
        
        Args:
            start_time: 开始时间
            end_time: 结束时间
            action: 操作类型
            
        Returns:
            审计日志列表
        """
        logs = []
        
        # 加载日志文件
        for file in os.listdir(self.audit_dir):
            if file.startswith('audit_') and file.endswith('.jsonl'):
                file_path = os.path.join(self.audit_dir, file)
                with open(file_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        try:
                            log = json.loads(line)
                            # 过滤日志
                            if start_time:
                                log_time = datetime.fromisoformat(log['timestamp'])
                                if log_time < start_time:
                                    continue
                            if end_time:
                                log_time = datetime.fromisoformat(log['timestamp'])
                                if log_time > end_time:
                                    continue
                            if action and log['action'] != action:
                                continue
                            logs.append(log)
                        except:
                            pass
        
        return sorted(logs, key=lambda x: x['timestamp'], reverse=True)

    def check_compliance(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        检查数据合规性
        
        Args:
            data: 待检查的数据
            
        Returns:
            合规性检查结果
        """
        compliance_result = {
            'pii_detected': False,
            'pii_types': [],
            'compliant': True,
            'recommendations': []
        }
        
        # 检查PII
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, str):
                    pii = self.detect_pii(value)
                    if pii:
                        compliance_result['pii_detected'] = True
                        compliance_result['pii_types'].extend(pii.keys())
                        compliance_result['compliant'] = False
                        compliance_result['recommendations'].append(f'字段 {key} 包含敏感信息')
        elif isinstance(data, str):
            pii = self.detect_pii(data)
            if pii:
                compliance_result['pii_detected'] = True
                compliance_result['pii_types'].extend(pii.keys())
                compliance_result['compliant'] = False
                compliance_result['recommendations'].append('文本包含敏感信息')
        
        # 检查其他合规性
        if len(str(data)) > 10000:
            compliance_result['compliant'] = False
            compliance_result['recommendations'].append('数据长度超过限制')
        
        return compliance_result

    def generate_compliance_report(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        生成合规性报告
        
        Args:
            data: 待检查的数据
            
        Returns:
            合规性报告
        """
        report = {
            'generated_at': datetime.now().isoformat(),
            'compliance_check': self.check_compliance(data),
            'pii_summary': {},
            'recommendations': []
        }
        
        # 生成PII摘要
        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, str):
                    pii = self.detect_pii(value)
                    if pii:
                        report['pii_summary'][key] = pii
        elif isinstance(data, str):
            pii = self.detect_pii(data)
            if pii:
                report['pii_summary']['text'] = pii
        
        # 生成建议
        if not report['compliance_check']['compliant']:
            report['recommendations'] = report['compliance_check']['recommendations']
            report['recommendations'].append('建议对敏感信息进行脱敏处理')
            report['recommendations'].append('建议限制数据长度')
        else:
            report['recommendations'].append('数据符合合规要求')
        
        return report

    def mask_data(self, data: Any, masking_strategy: str = 'replace') -> Any:
        """
        脱敏处理数据
        
        Args:
            data: 待脱敏的数据
            masking_strategy: 脱敏策略
            
        Returns:
            脱敏后的数据
        """
        if isinstance(data, dict):
            masked_data = {}
            for key, value in data.items():
                masked_data[key] = self.mask_data(value, masking_strategy)
            return masked_data
        elif isinstance(data, list):
            return [self.mask_data(item, masking_strategy) for item in data]
        elif isinstance(data, str):
            return self.mask_pii(data, masking_strategy)
        else:
            return data

    def cleanup_old_audit_logs(self, days: int = 30):
        """
        清理旧审计日志
        
        Args:
            days: 保留天数
        """
        from datetime import timedelta
        cutoff_date = datetime.now() - timedelta(days=days)
        cutoff_str = cutoff_date.strftime('%Y%m%d')
        
        for file in os.listdir(self.audit_dir):
            if file.startswith('audit_') and file.endswith('.jsonl'):
                file_date = file[6:14]  # 提取日期部分
                if file_date < cutoff_str:
                    file_path = os.path.join(self.audit_dir, file)
                    os.remove(file_path)

    def get_compliance_stats(self, time_range: str = '7d') -> Dict[str, Any]:
        """
        获取合规性统计信息
        
        Args:
            time_range: 时间范围
            
        Returns:
            统计信息
        """
        from datetime import timedelta
        end_time = datetime.now()
        if time_range == '7d':
            start_time = end_time - timedelta(days=7)
        elif time_range == '30d':
            start_time = end_time - timedelta(days=30)
        else:
            start_time = end_time - timedelta(days=1)
        
        logs = self.get_audit_logs(start_time, end_time)
        
        stats = {
            'total_logs': len(logs),
            'action_counts': {},
            'pii_detected_count': 0,
            'compliant_count': 0,
            'non_compliant_count': 0
        }
        
        for log in logs:
            action = log.get('action', 'unknown')
            stats['action_counts'][action] = stats['action_counts'].get(action, 0) + 1
            
            details = log.get('details', {})
            if details.get('pii_detected', False):
                stats['pii_detected_count'] += 1
            
            if details.get('compliant', True):
                stats['compliant_count'] += 1
            else:
                stats['non_compliant_count'] += 1
        
        return stats