#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Schema验证器模块

负责验证和转换数据格式，
支持Alpaca、ShareGPT等主流格式的Schema验证。
"""

import json
from jsonschema import validate, ValidationError

class SchemaValidator:
    """
    Schema验证器类
    
    负责数据格式的验证和转换，包括：
    1. 支持多种格式的Schema定义
    2. 数据格式验证
    3. 格式转换
    """
    
    def __init__(self):
        """
        初始化Schema验证器
        
        定义支持的格式Schema
        """
        self.schemas = {
            'alpaca': {
                'type': 'object',
                'properties': {
                    'instruction': {'type': 'string'},
                    'input': {'type': 'string'},
                    'output': {'type': 'string'}
                },
                'required': ['instruction', 'input', 'output']
            },
            'sharegpt': {
                'type': 'object',
                'properties': {
                    'conversations': {
                        'type': 'array',
                        'items': {
                            'type': 'object',
                            'properties': {
                                'from': {'type': 'string'},
                                'value': {'type': 'string'}
                            },
                            'required': ['from', 'value']
                        }
                    }
                },
                'required': ['conversations']
            }
        }
    
    def validate(self, data, format_type):
        """
        验证数据是否符合指定格式的Schema
        
        Args:
            data: 待验证的数据
            format_type: 格式类型
            
        Returns:
            True if valid, (False, error_message) if invalid
        """
        if format_type not in self.schemas:
            raise ValueError(f"Unsupported format type: {format_type}")
        
        try:
            validate(instance=data, schema=self.schemas[format_type])
            return True
        except ValidationError as e:
            return False, str(e)
    
    def convert_to_format(self, data, format_type):
        """
        将数据转换为指定格式
        
        Args:
            data: 原始数据
            format_type: 目标格式类型
            
        Returns:
            转换后的数据
        """
        if format_type == 'alpaca':
            return {
                'instruction': data.get('instruction', ''),
                'input': data.get('input', ''),
                'output': data.get('output', '')
            }
        elif format_type == 'sharegpt':
            return {
                'conversations': data.get('conversations', [])
            }
        else:
            raise ValueError(f"Unsupported format type: {format_type}")