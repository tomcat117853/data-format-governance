#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理模块

提供集中的配置管理，支持从环境变量覆盖配置，
包含所有模块的配置参数。
"""

import os
from typing import Dict, Any, Optional


class Config:
    """
    配置类
    
    集中管理所有配置参数，支持从环境变量覆盖。
    """
    
    def __init__(self):
        # === 日志配置 ===
        self.log_level = os.getenv('LOG_LEVEL', 'INFO')
        self.log_file = os.getenv('LOG_FILE', None)
        self.log_json_format = os.getenv('LOG_JSON_FORMAT', 'false').lower() == 'true'
        
        # === 分布式处理配置 ===
        self.ray_num_workers = int(os.getenv('RAY_NUM_WORKERS', 4))
        self.ray_logging_level = os.getenv('RAY_LOGGING_LEVEL', 'WARN')
        
        # === 检查点配置 ===
        self.checkpoint_dir = os.getenv('CHECKPOINT_DIR', 'data/checkpoints')
        self.max_checkpoints_per_task = int(os.getenv('MAX_CHECKPOINTS_PER_TASK', 10))
        self.max_storage_mb = int(os.getenv('MAX_STORAGE_MB', 100))
        self.checkpoint_compress_threshold_bytes = int(os.getenv('CHECKPOINT_COMPRESS_THRESHOLD', 1024))
        
        # === 质量检查配置 ===
        self.min_text_length = int(os.getenv('MIN_TEXT_LENGTH', 50))
        self.max_text_length = int(os.getenv('MAX_TEXT_LENGTH', 10000))
        self.max_toxicity_score = int(os.getenv('MAX_TOXICITY_SCORE', 0))
        
        # === 输入输出配置 ===
        self.default_input_dir = os.getenv('DEFAULT_INPUT_DIR', 'data/input')
        self.default_output_dir = os.getenv('DEFAULT_OUTPUT_DIR', 'data/output')
        
        # === 缓存配置 ===
        self.enable_cache = os.getenv('ENABLE_CACHE', 'true').lower() == 'true'
        self.cache_dir = os.getenv('CACHE_DIR', 'data/cache')
        
        # === 性能配置 ===
        self.batch_size = int(os.getenv('BATCH_SIZE', 10))
        self.progress_update_interval = int(os.getenv('PROGRESS_UPDATE_INTERVAL', 10))  # 百分比
    
    def to_dict(self) -> Dict[str, Any]:
        """
        将配置转换为字典
        
        Returns:
            配置字典
        """
        return {
            'log_level': self.log_level,
            'log_file': self.log_file,
            'log_json_format': self.log_json_format,
            'ray_num_workers': self.ray_num_workers,
            'ray_logging_level': self.ray_logging_level,
            'checkpoint_dir': self.checkpoint_dir,
            'max_checkpoints_per_task': self.max_checkpoints_per_task,
            'max_storage_mb': self.max_storage_mb,
            'checkpoint_compress_threshold_bytes': self.checkpoint_compress_threshold_bytes,
            'min_text_length': self.min_text_length,
            'max_text_length': self.max_text_length,
            'max_toxicity_score': self.max_toxicity_score,
            'default_input_dir': self.default_input_dir,
            'default_output_dir': self.default_output_dir,
            'enable_cache': self.enable_cache,
            'cache_dir': self.cache_dir,
            'batch_size': self.batch_size,
            'progress_update_interval': self.progress_update_interval
        }
    
    def __repr__(self) -> str:
        return f"Config({self.to_dict()})"


# 创建全局配置实例
config = Config()


def get_config() -> Config:
    """
    获取全局配置实例
    
    Returns:
        配置实例
    """
    return config


def load_config_from_file(config_file: str) -> Config:
    """
    从文件加载配置
    
    Args:
        config_file: 配置文件路径
        
    Returns:
        配置实例
    """
    new_config = Config()
    
    if os.path.exists(config_file):
        try:
            import yaml
            with open(config_file, 'r', encoding='utf-8') as f:
                file_config = yaml.safe_load(f)
            
            for key, value in file_config.items():
                if hasattr(new_config, key):
                    setattr(new_config, key, value)
        except ImportError:
            # 如果没有yaml模块，尝试json
            import json
            with open(config_file, 'r', encoding='utf-8') as f:
                file_config = json.load(f)
            
            for key, value in file_config.items():
                if hasattr(new_config, key):
                    setattr(new_config, key, value)
    
    return new_config