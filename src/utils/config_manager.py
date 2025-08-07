import os
import yaml
from typing import Dict, Any, Optional
from dotenv import load_dotenv
from .app_constants import DEFAULT_CONFIG
from src.processor.exceptions import ConfigurationError

class ConfigManager:
    """Manages application configuration"""
    
    def __init__(self, config_file: str = "config.yaml"):
        self.config_file = config_file
        self.config: Dict[str, Any] = {}
        self._load_config()
        
    def _load_config(self) -> None:
        """Load configuration from file and environment"""
        # Load environment variables
        load_dotenv()
        
        # Load YAML config
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    yaml_config = yaml.safe_load(f)
                    if yaml_config:
                        self.config.update(yaml_config)
            
            # Update with environment variables
            self._update_from_env()
            
            # Fill missing values with defaults
            self._fill_defaults()
            
        except Exception as e:
            raise ConfigurationError(f"Error loading configuration: {e}")
            
    def _update_from_env(self) -> None:
        """Update configuration from environment variables"""
        env_mappings = {
            "BATCH_SIZE": ("processing", "batch_size"),
            "THREAD_COUNT": ("processing", "max_workers"),
            "MEMORY_LIMIT": ("processing", "memory_limit_gb"),
            "LOGGER_LEVEL": ("logging", "level"),
            "DEBUG": ("logging", "debug"),
            "OPTIMIZE_RESOURCES": ("optimization", "enabled")
        }
        
        for env_var, config_path in env_mappings.items():
            value = os.getenv(env_var)
            if value is not None:
                self._set_nested_value(self.config, config_path, self._convert_value(value))
                
    def _convert_value(self, value: str) -> Any:
        """Convert string values to appropriate types"""
        if value.lower() in ('true', 'yes', 'y', '1'):
            return True
        if value.lower() in ('false', 'no', 'n', '0'):
            return False
        try:
            return int(value)
        except ValueError:
            try:
                return float(value)
            except ValueError:
                return value
                
    def _set_nested_value(self, d: Dict, path: tuple, value: Any) -> None:
        """Set value in nested dictionary"""
        for key in path[:-1]:
            d = d.setdefault(key, {})
        d[path[-1]] = value
        
    def _fill_defaults(self) -> None:
        """Fill missing configuration values with defaults"""
        def update_nested(target: Dict, source: Dict) -> None:
            for key, value in source.items():
                if key not in target:
                    target[key] = value
                elif isinstance(value, dict) and isinstance(target[key], dict):
                    update_nested(target[key], value)
                    
        update_nested(self.config, DEFAULT_CONFIG)
        
    def get(self, *path: str, default: Any = None) -> Any:
        """Get configuration value by path"""
        value = self.config
        try:
            for key in path:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default
            
    def get_all(self) -> Dict[str, Any]:
        """Get complete configuration"""
        return self.config
        
    def validate(self) -> None:
        """Validate configuration"""
        required_settings = [
            ("processing", "batch_size"),
            ("processing", "max_workers"),
            ("processing", "memory_limit_gb")
        ]
        
        missing = []
        for path in required_settings:
            if self.get(*path) is None:
                missing.append(".".join(path))
                
        if missing:
            raise ConfigurationError(f"Missing required configuration: {', '.join(missing)}")
            
        # Validate value ranges
        if self.get("processing", "batch_size", default=0) <= 0:
            raise ConfigurationError("batch_size must be positive")
        if self.get("processing", "max_workers", default=0) <= 0:
            raise ConfigurationError("max_workers must be positive")