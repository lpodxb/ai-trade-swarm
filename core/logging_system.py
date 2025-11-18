"""
Enhanced Logging System
Provides structured logging with multiple handlers and levels
"""

import logging
import logging.handlers
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional
import threading
import queue
import traceback

class StructuredFormatter(logging.Formatter):
    """JSON formatter for structured logging"""
    
    def format(self, record):
        log_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno,
            'thread': record.thread,
            'thread_name': record.threadName
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data['exception'] = {
                'type': record.exc_info[0].__name__ if record.exc_info[0] else None,
                'message': str(record.exc_info[1]) if record.exc_info[1] else None,
                'traceback': traceback.format_exception(*record.exc_info)
            }
        
        # Add extra fields
        for key, value in record.__dict__.items():
            if key not in ('name', 'msg', 'args', 'levelname', 'levelno', 'pathname',
                          'filename', 'module', 'exc_info', 'exc_text', 'stack_info',
                          'lineno', 'funcName', 'created', 'msecs', 'relativeCreated',
                          'thread', 'threadName', 'processName', 'process', 'message'):
                log_data[key] = value
        
        return json.dumps(log_data)

class ColoredFormatter(logging.Formatter):
    """Colored console formatter"""
    
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Green
        'WARNING': '\033[33m',    # Yellow
        'ERROR': '\033[31m',      # Red
        'CRITICAL': '\033[35m',   # Magenta
        'RESET': '\033[0m'        # Reset
    }
    
    def format(self, record):
        color = self.COLORS.get(record.levelname, self.COLORS['RESET'])
        reset = self.COLORS['RESET']
        
        # Format time
        log_time = datetime.fromtimestamp(record.created).strftime('%Y-%m-%d %H:%M:%S')
        
        # Create formatted message
        message = f"{color}[{log_time}] {record.levelname:8} | {record.name:20} | {record.getMessage()}{reset}"
        
        # Add exception info if present
        if record.exc_info:
            message += f"\n{''.join(traceback.format_exception(*record.exc_info))}"
        
        return message

class AsyncHandler(logging.handlers.QueueHandler):
    """Async logging handler using queue"""
    
    def __init__(self, queue):
        super().__init__(queue)
        self.listener = None
    
    def set_listener(self, listener):
        self.listener = listener

class Logger:
    """Enhanced logger with multiple handlers and structured logging"""
    
    _loggers = {}
    _lock = threading.Lock()
    
    def __init__(self, name: str, config: Optional[Dict[str, Any]] = None):
        self.name = name
        self.config = config or {}
        
        # Create logger
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        
        # Remove existing handlers
        self.logger.handlers.clear()
        
        # Setup handlers
        self._setup_handlers()
        
        # Store reference
        with self._lock:
            self._loggers[name] = self
    
    def _setup_handlers(self) -> None:
        """Setup logging handlers"""
        
        # Create logs directory
        log_dir = Path(self.config.get('log_dir', 'logs'))
        log_dir.mkdir(exist_ok=True)
        
        # Console handler
        console_level = self.config.get('console_level', 'INFO')
        console_handler = logging.StreamHandler()
        console_handler.setLevel(getattr(logging, console_level.upper()))
        
        if self.config.get('colored_console', True):
            console_formatter = ColoredFormatter()
        else:
            console_formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
        
        console_handler.setFormatter(console_formatter)
        self.logger.addHandler(console_handler)
        
        # File handler with rotation
        file_level = self.config.get('file_level', 'DEBUG')
        max_bytes = self.config.get('max_log_size', '10MB')
        backup_count = self.config.get('backup_count', 5)
        
        # Convert max_bytes to integer
        if isinstance(max_bytes, str):
            if max_bytes.endswith('MB'):
                max_bytes = int(max_bytes[:-2]) * 1024 * 1024
            elif max_bytes.endswith('KB'):
                max_bytes = int(max_bytes[:-2]) * 1024
            else:
                max_bytes = int(max_bytes)
        
        file_handler = logging.handlers.RotatingFileHandler(
            log_dir / f"{self.name}_{datetime.now().strftime('%Y%m%d')}.log",
            maxBytes=max_bytes,
            backupCount=backup_count
        )
        file_handler.setLevel(getattr(logging, file_level.upper()))
        
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
        )
        file_handler.setFormatter(file_formatter)
        self.logger.addHandler(file_handler)
        
        # Structured JSON handler for analysis
        if self.config.get('enable_structured', True):
            json_handler = logging.handlers.RotatingFileHandler(
                log_dir / f"{self.name}_structured_{datetime.now().strftime('%Y%m%d')}.json",
                maxBytes=max_bytes,
                backupCount=backup_count
            )
            json_handler.setLevel(getattr(logging, file_level.upper()))
            json_handler.setFormatter(StructuredFormatter())
            self.logger.addHandler(json_handler)
    
    def debug(self, message: str, **kwargs) -> None:
        """Log debug message"""
        self.logger.debug(message, extra=kwargs)
    
    def info(self, message: str, **kwargs) -> None:
        """Log info message"""
        self.logger.info(message, extra=kwargs)
    
    def warning(self, message: str, **kwargs) -> None:
        """Log warning message"""
        self.logger.warning(message, extra=kwargs)
    
    def error(self, message: str, exc_info: bool = True, **kwargs) -> None:
        """Log error message"""
        self.logger.error(message, exc_info=exc_info, extra=kwargs)
    
    def critical(self, message: str, exc_info: bool = True, **kwargs) -> None:
        """Log critical message"""
        self.logger.critical(message, exc_info=exc_info, extra=kwargs)
    
    def exception(self, message: str, **kwargs) -> None:
        """Log exception with traceback"""
        self.logger.exception(message, extra=kwargs)
    
    def log_performance(self, operation: str, duration: float, **kwargs) -> None:
        """Log performance metrics"""
        self.info(f"Performance: {operation} completed in {duration:.3f}s", 
                 extra={'operation': operation, 'duration': duration, **kwargs})
    
    def log_trade(self, trade_data: Dict[str, Any]) -> None:
        """Log trade execution"""
        self.info(f"Trade executed: {trade_data.get('symbol', 'Unknown')} {trade_data.get('action', 'Unknown')}",
                 extra={'trade': trade_data})
    
    def log_agent_decision(self, agent_id: str, decision: Dict[str, Any]) -> None:
        """Log agent decision"""
        self.info(f"Agent {agent_id} decision: {decision.get('direction', 'Unknown')}",
                 extra={'agent_id': agent_id, 'decision': decision})
    
    def log_strategy_performance(self, strategy_id: str, metrics: Dict[str, Any]) -> None:
        """Log strategy performance"""
        self.info(f"Strategy {strategy_id} performance update",
                 extra={'strategy_id': strategy_id, 'metrics': metrics})

class LoggingManager:
    """Central logging management"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.loggers = {}
        self.queue = queue.Queue()
        self.listener = None
        
        # Setup async logging
        self._setup_async_logging()
    
    def _setup_async_logging(self) -> None:
        """Setup async logging listener"""
        self.listener = logging.handlers.QueueListener(
            self.queue,
            logging.StreamHandler(),  # Default handler
            respect_handler_level=True
        )
        self.listener.start()
    
    def get_logger(self, name: str) -> Logger:
        """Get or create logger instance"""
        if name not in self.loggers:
            self.loggers[name] = Logger(name, self.config)
        
        return self.loggers[name]
    
    def set_global_level(self, level: str) -> None:
        """Set logging level for all loggers"""
        for logger in self.loggers.values():
            logger.logger.setLevel(getattr(logging, level.upper()))
    
    def shutdown(self) -> None:
        """Shutdown logging system"""
        if self.listener:
            self.listener.stop()
        
        # Close all handlers
        for logger in self.loggers.values():
            for handler in logger.logger.handlers:
                handler.close()

# Global logging manager
logging_manager = LoggingManager()

def get_logger(name: str) -> Logger:
    """Get logger instance"""
    return logging_manager.get_logger(name)