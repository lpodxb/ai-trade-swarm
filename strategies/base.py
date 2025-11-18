"""
Base Strategy Classes and Interfaces
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
from enum import Enum
import numpy as np
import pandas as pd

class StrategyStatus(Enum):
    """Strategy lifecycle status"""
    LAB = "lab"                    # In development/testing
    PAPER = "paper"                # Paper trading
    LIVE = "live"                  # Live trading
    RETIRED = "retired"            # Retired strategy
    FAILED = "failed"              # Failed validation

class StrategyType(Enum):
    """Strategy type classification"""
    TREND_FOLLOWING = "trend_following"
    MEAN_REVERSION = "mean_reversion"
    BREAKOUT = "breakout"
    MOMENTUM = "momentum"
    VOLATILITY = "volatility"
    ARBITRAGE = "arbitrage"
    NEWS_BASED = "news_based"
    MACHINE_LEARNING = "machine_learning"

@dataclass
class Signal:
    """Trading signal from strategy"""
    timestamp: datetime
    symbol: str
    direction: str  # 'long', 'short', 'close_long', 'close_short'
    confidence: float  # 0.0 to 1.0
    entry_price: Optional[float] = None
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    position_size: Optional[float] = None
    timeframe: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class MarketData:
    """Market data container"""
    symbol: str
    timeframe: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    indicators: Dict[str, float] = field(default_factory=dict)
    orderbook: Optional[Dict[str, Any]] = None
    funding_rate: Optional[float] = None
    sentiment_score: Optional[float] = None
    
    def to_series(self) -> pd.Series:
        """Convert to pandas Series"""
        return pd.Series({
            'open': self.open,
            'high': self.high,
            'low': self.low,
            'close': self.close,
            'volume': self.volume,
            **self.indicators
        })

@dataclass
class StrategyParameters:
    """Strategy parameter definition"""
    name: str
    type: str  # 'int', 'float', 'bool', 'str', 'list'
    default: Any
    min_value: Optional[Union[int, float]] = None
    max_value: Optional[Union[int, float]] = None
    options: Optional[List[Any]] = None
    description: str = ""
    required: bool = True

class BaseStrategy(ABC):
    """Base class for all trading strategies"""
    
    def __init__(self, strategy_id: str, parameters: Dict[str, Any] = None):
        self.strategy_id = strategy_id
        self.parameters = parameters or {}
        self.signals: List[Signal] = []
        self.performance_metrics: Dict[str, Any] = {}
        self.status = StrategyStatus.LAB
        self.created_at = datetime.now()
        self.updated_at = datetime.now()
        
        # Validate and set default parameters
        self._validate_parameters()
    
    @abstractmethod
    def get_required_parameters(self) -> List[StrategyParameters]:
        """Get list of required parameters for this strategy"""
        pass
    
    @abstractmethod
    def generate_signals(self, market_data: List[MarketData]) -> List[Signal]:
        """Generate trading signals based on market data"""
        pass
    
    @abstractmethod
    def get_strategy_type(self) -> StrategyType:
        """Get strategy type classification"""
        pass
    
    def _validate_parameters(self) -> None:
        """Validate and set default parameters"""
        required_params = self.get_required_parameters()
        
        for param in required_params:
            if param.name not in self.parameters:
                if param.required:
                    raise ValueError(f"Required parameter '{param.name}' not provided")
                else:
                    self.parameters[param.name] = param.default
            
            # Validate parameter type and range
            value = self.parameters[param.name]
            self._validate_parameter_value(param, value)
    
    def _validate_parameter_value(self, param: StrategyParameters, value: Any) -> None:
        """Validate individual parameter value"""
        
        # Type validation
        if param.type == 'int':
            if not isinstance(value, int):
                raise TypeError(f"Parameter '{param.name}' must be int, got {type(value)}")
        elif param.type == 'float':
            if not isinstance(value, (int, float)):
                raise TypeError(f"Parameter '{param.name}' must be float, got {type(value)}")
            value = float(value)
        elif param.type == 'bool':
            if not isinstance(value, bool):
                raise TypeError(f"Parameter '{param.name}' must be bool, got {type(value)}")
        elif param.type == 'list':
            if not isinstance(value, list):
                raise TypeError(f"Parameter '{param.name}' must be list, got {type(value)}")
        
        # Range validation
        if param.min_value is not None and value < param.min_value:
            raise ValueError(f"Parameter '{param.name}' must be >= {param.min_value}")
        
        if param.max_value is not None and value > param.max_value:
            raise ValueError(f"Parameter '{param.name}' must be <= {param.max_value}")
        
        # Options validation
        if param.options is not None and value not in param.options:
            raise ValueError(f"Parameter '{param.name}' must be one of {param.options}")
    
    def update_parameters(self, new_parameters: Dict[str, Any]) -> None:
        """Update strategy parameters"""
        for name, value in new_parameters.items():
            # Find parameter definition
            param_def = next((p for p in self.get_required_parameters() if p.name == name), None)
            if param_def:
                self._validate_parameter_value(param_def, value)
                self.parameters[name] = value
        
        self.updated_at = datetime.now()
    
    def get_parameter(self, name: str, default: Any = None) -> Any:
        """Get parameter value"""
        return self.parameters.get(name, default)
    
    def calculate_indicators(self, market_data: List[MarketData]) -> Dict[str, float]:
        """Calculate technical indicators (override in subclasses)"""
        return {}
    
    def calculate_position_size(self, confidence: float, volatility: float, 
                              account_balance: float) -> float:
        """Calculate position size based on confidence and risk parameters"""
        
        # Base position size from confidence
        base_size = confidence * self.get_parameter('max_position_size', 0.1)
        
        # Adjust for volatility (lower size for high volatility)
        volatility_adjustment = min(1.0, self.get_parameter('volatility_threshold', 0.5) / max(volatility, 0.001))
        
        # Kelly criterion adjustment
        win_rate = self.get_parameter('win_rate', 0.5)
        avg_win = self.get_parameter('avg_win', 0.02)
        avg_loss = self.get_parameter('avg_loss', 0.01)
        
        if avg_loss > 0:
            kelly_fraction = (win_rate * avg_win - (1 - win_rate) * avg_loss) / avg_loss
            kelly_fraction = max(0, min(kelly_fraction, self.get_parameter('max_kelly_fraction', 0.25)))
        else:
            kelly_fraction = 0
        
        # Final position size
        position_size = base_size * volatility_adjustment * (1 + kelly_fraction)
        
        return min(position_size, account_balance * self.get_parameter('max_position_size', 0.1))
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert strategy to dictionary"""
        return {
            'strategy_id': self.strategy_id,
            'strategy_type': self.get_strategy_type().value,
            'parameters': self.parameters,
            'status': self.status.value,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat(),
            'performance_metrics': self.performance_metrics
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BaseStrategy':
        """Create strategy from dictionary"""
        strategy = cls(data['strategy_id'], data['parameters'])
        strategy.status = StrategyStatus(data['status'])
        strategy.created_at = datetime.fromisoformat(data['created_at'])
        strategy.updated_at = datetime.fromisoformat(data['updated_at'])
        strategy.performance_metrics = data.get('performance_metrics', {})
        return strategy

class StrategyFactory:
    """Factory for creating strategy instances"""
    
    _strategies = {}
    
    @classmethod
    def register(cls, strategy_class: type):
        """Register a strategy class"""
        cls._strategies[strategy_class.__name__] = strategy_class
    
    @classmethod
    def create(cls, strategy_type: str, strategy_id: str, parameters: Dict[str, Any]) -> BaseStrategy:
        """Create strategy instance"""
        if strategy_type not in cls._strategies:
            raise ValueError(f"Unknown strategy type: {strategy_type}")
        
        return cls._strategies[strategy_type](strategy_id, parameters)
    
    @classmethod
    def get_available_strategies(cls) -> List[str]:
        """Get list of available strategy types"""
        return list(cls._strategies.keys())

# Example strategy implementations will be in separate files