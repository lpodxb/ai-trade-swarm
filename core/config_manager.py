"""
Configuration Management System
Handles all system configuration with hot-reload capabilities
"""

import os
import yaml
import json
from pathlib import Path
from typing import Dict, Any, Optional, Union
from dataclasses import dataclass, field
from datetime import datetime
import threading
import logging

logger = logging.getLogger(__name__)

@dataclass
class SystemConfig:
    """Complete system configuration with validation"""
    
    hardware: Dict[str, Any] = field(default_factory=dict)
    llm_config: Dict[str, Any] = field(default_factory=dict)
    trading_config: Dict[str, Any] = field(default_factory=dict)
    backtest_config: Dict[str, Any] = field(default_factory=dict)
    strategy_lab: Dict[str, Any] = field(default_factory=dict)
    dashboard: Dict[str, Any] = field(default_factory=dict)
    logging: Dict[str, Any] = field(default_factory=dict)
    database: Dict[str, Any] = field(default_factory=dict)

class ConfigManager:
    """Thread-safe configuration manager with hot-reload support"""
    
    _instance = None
    _lock = threading.Lock()
    _config_lock = threading.RLock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        with self._config_lock:
            if self._initialized:
                return
                
            self.config_file = Path("config/system_config.yaml")
            self.config = SystemConfig()
            self._watchers = []
            self._last_modified = None
            self._initialized = True
            
            # Load initial configuration
            self.load_config()
    
    def load_config(self) -> None:
        """Load configuration from YAML file"""
        try:
            if not self.config_file.exists():
                raise FileNotFoundError(f"Configuration file not found: {self.config_file}")
            
            with open(self.config_file, 'r') as f:
                config_data = yaml.safe_load(f)
            
            # Update configuration
            with self._config_lock:
                for key, value in config_data.items():
                    if hasattr(self.config, key):
                        setattr(self.config, key, value)
                
                self._last_modified = self.config_file.stat().st_mtime
            
            logger.info("Configuration loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            raise
    
    def save_config(self) -> None:
        """Save current configuration to file"""
        try:
            config_dict = {}
            for key in self.config.__dataclass_fields__.keys():
                config_dict[key] = getattr(self.config, key)
            
            with open(self.config_file, 'w') as f:
                yaml.dump(config_dict, f, default_flow_style=False, indent=2)
            
            logger.info("Configuration saved successfully")
            
        except Exception as e:
            logger.error(f"Failed to save configuration: {e}")
            raise
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value using dot notation"""
        with self._config_lock:
            keys = key.split('.')
            value = self.config
            
            try:
                for k in keys:
                    if isinstance(value, dict) and k in value:
                        value = value[k]
                    elif hasattr(value, k):
                        value = getattr(value, k)
                    else:
                        return default
                
                return value
            except Exception:
                return default
    
    def set(self, key: str, value: Any) -> None:
        """Set configuration value using dot notation"""
        with self._config_lock:
            keys = key.split('.')
            config = self.config
            
            for k in keys[:-1]:
                if isinstance(config, dict):
                    if k not in config:
                        config[k] = {}
                    config = config[k]
                elif hasattr(config, k):
                    config = getattr(config, k)
                else:
                    return
            
            final_key = keys[-1]
            if isinstance(config, dict):
                config[final_key] = value
            elif hasattr(config, final_key):
                setattr(config, final_key, value)
    
    def add_watcher(self, callback: callable) -> None:
        """Add configuration change watcher"""
        self._watchers.append(callback)
    
    def remove_watcher(self, callback: callable) -> None:
        """Remove configuration change watcher"""
        if callback in self._watchers:
            self._watchers.remove(callback)
    
    def check_for_changes(self) -> bool:
        """Check if configuration file has been modified"""
        try:
            current_mtime = self.config_file.stat().st_mtime
            if current_mtime != self._last_modified:
                logger.info("Configuration file changed, reloading...")
                self.load_config()
                self._notify_watchers()
                return True
            return False
        except Exception as e:
            logger.error(f"Error checking config changes: {e}")
            return False
    
    def _notify_watchers(self) -> None:
        """Notify all watchers of configuration changes"""
        for watcher in self._watchers:
            try:
                watcher(self)
            except Exception as e:
                logger.error(f"Error in config watcher: {e}")
    
    def validate_config(self) -> Dict[str, Any]:
        """Validate current configuration and return validation report"""
        report = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        # Validate LLM configuration
        models = self.get('llm_config.models', {})
        if not models:
            report['errors'].append("No LLM models configured")
            report['valid'] = False
        
        for model_name, model_config in models.items():
            if not model_config.get('model_name'):
                report['errors'].append(f"Model {model_name} missing model_name")
                report['valid'] = False
        
        # Validate trading configuration
        max_position = self.get('trading_config.max_position_size', 0)
        if max_position <= 0 or max_position > 1:
            report['warnings'].append(f"Max position size should be between 0 and 1, got {max_position}")
        
        # Validate backtest configuration
        min_sharpe = self.get('backtest_config.validation_criteria.min_sharpe_ratio', 0)
        if min_sharpe < 0:
            report['warnings'].append(f"Minimum Sharpe ratio should be non-negative, got {min_sharpe}")
        
        return report
    
    def export_config(self, format: str = 'json') -> str:
        """Export configuration to string"""
        config_dict = {}
        for key in self.config.__dataclass_fields__.keys():
            config_dict[key] = getattr(self.config, key)
        
        if format.lower() == 'json':
            return json.dumps(config_dict, indent=2)
        elif format.lower() == 'yaml':
            return yaml.dump(config_dict, default_flow_style=False, indent=2)
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def import_config(self, config_str: str, format: str = 'json') -> None:
        """Import configuration from string"""
        if format.lower() == 'json':
            config_data = json.loads(config_str)
        elif format.lower() == 'yaml':
            config_data = yaml.safe_load(config_str)
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        with self._config_lock:
            for key, value in config_data.items():
                if hasattr(self.config, key):
                    setattr(self.config, key, value)
        
        self.save_config()
        self._notify_watchers()

# Global configuration instance
config_manager = ConfigManager()