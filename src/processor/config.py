# processor_config

import os
from typing import Dict, Any


class ProcessorConfig:
    """Configuration settings for credential request processing"""

    DEFAULT_CONFIG: Dict[str, Any] = {
        'batch_size': 1000,
        'chunk_size': 1000,
        'max_workers': min(32, (os.cpu_count() or 1) * 2),
        'memory_threshold_gb': 8.0,
        'gc_interval': 60,
        'progress_interval': 10,
        'retry_count': 3,
        'retry_delay': 5,
        'timeout_seconds': 300,
        'pool_multiplier': 2,
    }

    def __init__(self, **kwargs):
        # Processing settings
        self.batch_size = kwargs.get('batch_size', self.DEFAULT_CONFIG['batch_size'])
        self.chunk_size = kwargs.get('chunk_size', self.DEFAULT_CONFIG['chunk_size'])
        # Set default value for max_workers if not provided
        self.max_workers = kwargs.get('max_workers') or self.DEFAULT_CONFIG['max_workers']

        # Resource management
        self.memory_threshold_gb = kwargs.get('memory_threshold_gb', self.DEFAULT_CONFIG['memory_threshold_gb'])
        self.gc_interval = kwargs.get('gc_interval', self.DEFAULT_CONFIG['gc_interval'])

        # Error handling
        self.retry_count = kwargs.get('retry_count', self.DEFAULT_CONFIG['retry_count'])
        self.retry_delay = kwargs.get('retry_delay', self.DEFAULT_CONFIG['retry_delay'])
        self.timeout_seconds = kwargs.get('timeout_seconds', self.DEFAULT_CONFIG['timeout_seconds'])

        # Progress tracking
        self.progress_interval = kwargs.get('progress_interval', self.DEFAULT_CONFIG['progress_interval'])

        # API client pool sizing
        self.pool_multiplier = kwargs.get('pool_multiplier', self.DEFAULT_CONFIG['pool_multiplier'])

    @classmethod
    def from_dict(cls, config_dict: Dict[str, Any]) -> 'ProcessorConfig':
        return cls(**config_dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'batch_size': self.batch_size,
            'chunk_size': self.chunk_size,
            'max_workers': self.max_workers,
            'memory_threshold_gb': self.memory_threshold_gb,
            'gc_interval': self.gc_interval,
            'retry_count': self.retry_count,
            'retry_delay': self.retry_delay,
            'timeout_seconds': self.timeout_seconds,
            'progress_interval': self.progress_interval,
            'pool_multiplier': self.pool_multiplier,
        }

    def validate(self) -> Dict[str, Any]:
        """Validate configuration settings"""
        issues = []

        if not self.batch_size or self.batch_size < 1:
            issues.append("batch_size must be greater than 0")

        if not self.chunk_size or self.chunk_size < 1:
            issues.append("chunk_size must be greater than 0")

        if not self.max_workers or self.max_workers < 1:
            issues.append("max_workers must be greater than 0")

        if not self.memory_threshold_gb or self.memory_threshold_gb < 1:
            issues.append("memory_threshold_gb must be greater than 1GB")

        if not self.pool_multiplier or self.pool_multiplier <= 0:
            issues.append("pool_multiplier must be greater than 0")

        return {
            'valid': len(issues) == 0,
            'issues': issues,
        }

