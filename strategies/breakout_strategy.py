"""
Breakout Strategy Implementation
"""

import numpy as np
import pandas as pd
from typing import List, Dict, Any, Optional
from datetime import datetime
from .base import BaseStrategy, StrategyType, StrategyParameters, MarketData, Signal

class BreakoutStrategy(BaseStrategy):
    """Breakout strategy based on price channel breaks"""
    
    def __init__(self, strategy_id: str, parameters: Dict[str, Any] = None):
        super().__init__(strategy_id, parameters)
        self.channel_high = []
        self.channel_low = []
        self.atr_values = []
    
    def get_required_parameters(self) -> List[StrategyParameters]:
        """Get required parameters for breakout strategy"""
        return [
            StrategyParameters(
                name="lookback_period",
                type="int",
                default=20,
                min_value=5,
                max_value=100,
                description="Period for calculating price channels"
            ),
            StrategyParameters(
                name="atr_period",
                type="int",
                default=14,
                min_value=5,
                max_value=50,
                description="Period for ATR calculation"
            ),
            StrategyParameters(
                name="atr_multiplier",
                type="float",
                default=2.0,
                min_value=0.5,
                max_value=5.0,
                description="ATR multiplier for stop loss"
            ),
            StrategyParameters(
                name="min_breakout_strength",
                type="float",
                default=0.002,
                min_value=0.0005,
                max_value=0.01,
                description="Minimum breakout strength (0.05% to 1%)"
            ),
            StrategyParameters(
                name="max_position_size",
                type="float",
                default=0.1,
                min_value=0.01,
                max_value=0.5,
                description="Maximum position size as fraction of account"
            ),
            StrategyParameters(
                name="volatility_threshold",
                type="float",
                default=0.02,
                min_value=0.005,
                max_value=0.1,
                description="Volatility threshold for position sizing"
            ),
            StrategyParameters(
                name="min_hold_period",
                type="int",
                default=5,
                min_value=1,
                max_value=50,
                description="Minimum bars to hold position"
            )
        ]
    
    def get_strategy_type(self) -> StrategyType:
        """Get strategy type"""
        return StrategyType.BREAKOUT
    
    def generate_signals(self, market_data: List[MarketData]) -> List[Signal]:
        """Generate breakout signals"""
        signals = []
        
        if len(market_data) < self.get_parameter('lookback_period') + 10:
            return signals
        
        # Convert to DataFrame for easier calculation
        df = self._to_dataframe(market_data)
        
        # Calculate indicators
        indicators = self.calculate_indicators(market_data)
        
        # Get current market data
        current_data = market_data[-1]
        current_price = current_data.close
        current_time = current_data.timestamp
        
        # Calculate channel levels
        lookback = self.get_parameter('lookback_period')
        channel_high = df['high'].rolling(window=lookback).max().iloc[-2]  # Previous bar
        channel_low = df['low'].rolling(window=lookback).min().iloc[-2]    # Previous bar
        
        # Calculate ATR for stop loss
        atr = self._calculate_atr(df)
        current_atr = atr.iloc[-1]
        
        # Check for breakout signals
        breakout_strength = 0
        direction = None
        
        # Bullish breakout
        if current_price > channel_high:
            breakout_strength = (current_price - channel_high) / channel_high
            if breakout_strength >= self.get_parameter('min_breakout_strength'):
                direction = 'long'
        
        # Bearish breakout
        elif current_price < channel_low:
            breakout_strength = (channel_low - current_price) / channel_low
            if breakout_strength >= self.get_parameter('min_breakout_strength'):
                direction = 'short'
        
        # Generate signal if breakout detected
        if direction:
            confidence = min(1.0, breakout_strength / self.get_parameter('min_breakout_strength') * 0.8)
            
            # Calculate stop loss and take profit
            if direction == 'long':
                stop_loss = current_price - current_atr * self.get_parameter('atr_multiplier')
                take_profit = current_price + current_atr * self.get_parameter('atr_multiplier') * 2
            else:  # short
                stop_loss = current_price + current_atr * self.get_parameter('atr_multiplier')
                take_profit = current_price - current_atr * self.get_parameter('atr_multiplier') * 2
            
            signal = Signal(
                timestamp=current_time,
                symbol=current_data.symbol,
                direction=direction,
                confidence=confidence,
                entry_price=current_price,
                stop_loss=stop_loss,
                take_profit=take_profit,
                timeframe=current_data.timeframe,
                metadata={
                    'breakout_strength': breakout_strength,
                    'channel_high': channel_high,
                    'channel_low': channel_low,
                    'atr': current_atr,
                    'strategy_type': self.get_strategy_type().value
                }
            )
            
            signals.append(signal)
        
        return signals
    
    def calculate_indicators(self, market_data: List[MarketData]) -> Dict[str, float]:
        """Calculate technical indicators"""
        if len(market_data) < 20:
            return {}
        
        df = self._to_dataframe(market_data)
        
        # Calculate moving averages
        df['sma_fast'] = df['close'].rolling(window=10).mean()
        df['sma_slow'] = df['close'].rolling(window=30).mean()
        
        # Calculate ATR
        atr = self._calculate_atr(df)
        df['atr'] = atr
        
        # Calculate RSI
        df['rsi'] = self._calculate_rsi(df)
        
        # Calculate channel levels
        lookback = self.get_parameter('lookback_period')
        df['channel_high'] = df['high'].rolling(window=lookback).max()
        df['channel_low'] = df['low'].rolling(window=lookback).min()
        
        # Return latest indicator values
        latest = df.iloc[-1]
        return {
            'sma_fast': latest['sma_fast'],
            'sma_slow': latest['sma_slow'],
            'atr': latest['atr'],
            'rsi': latest['rsi'],
            'channel_high': latest['channel_high'],
            'channel_low': latest['channel_low']
        }
    
    def _to_dataframe(self, market_data: List[MarketData]) -> pd.DataFrame:
        """Convert market data to DataFrame"""
        data = []
        for md in market_data:
            data.append({
                'timestamp': md.timestamp,
                'open': md.open,
                'high': md.high,
                'low': md.low,
                'close': md.close,
                'volume': md.volume,
                **md.indicators
            })
        
        df = pd.DataFrame(data)
        df.set_index('timestamp', inplace=True)
        return df
    
    def _calculate_atr(self, df: pd.DataFrame, period: Optional[int] = None) -> pd.Series:
        """Calculate Average True Range"""
        if period is None:
            period = self.get_parameter('atr_period')
        
        high_low = df['high'] - df['low']
        high_close_prev = np.abs(df['high'] - df['close'].shift(1))
        low_close_prev = np.abs(df['low'] - df['close'].shift(1))
        
        true_range = np.maximum(high_low, np.maximum(high_close_prev, low_close_prev))
        atr = true_range.rolling(window=period).mean()
        
        return atr
    
    def _calculate_rsi(self, df: pd.DataFrame, period: int = 14) -> pd.Series:
        """Calculate Relative Strength Index"""
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi

class MovingAverageCrossoverStrategy(BaseStrategy):
    """Moving Average Crossover Strategy"""
    
    def get_required_parameters(self) -> List[StrategyParameters]:
        return [
            StrategyParameters(
                name="fast_period",
                type="int",
                default=10,
                min_value=5,
                max_value=50,
                description="Fast moving average period"
            ),
            StrategyParameters(
                name="slow_period",
                type="int",
                default=30,
                min_value=10,
                max_value=200,
                description="Slow moving average period"
            ),
            StrategyParameters(
                name="ma_type",
                type="str",
                default="sma",
                options=["sma", "ema", "wma"],
                description="Moving average type"
            ),
            StrategyParameters(
                name="confirmation_bars",
                type="int",
                default=1,
                min_value=1,
                max_value=5,
                description="Number of bars to confirm crossover"
            )
        ]
    
    def get_strategy_type(self) -> StrategyType:
        return StrategyType.TREND_FOLLOWING
    
    def generate_signals(self, market_data: List[MarketData]) -> List[Signal]:
        """Generate MA crossover signals"""
        signals = []
        
        if len(market_data) < self.get_parameter('slow_period') + 5:
            return signals
        
        df = self._to_dataframe(market_data)
        
        # Calculate moving averages
        fast_period = self.get_parameter('fast_period')
        slow_period = self.get_parameter('slow_period')
        ma_type = self.get_parameter('ma_type')
        
        if ma_type == 'sma':
            df['ma_fast'] = df['close'].rolling(window=fast_period).mean()
            df['ma_slow'] = df['close'].rolling(window=slow_period).mean()
        elif ma_type == 'ema':
            df['ma_fast'] = df['close'].ewm(span=fast_period).mean()
            df['ma_slow'] = df['close'].ewm(span=slow_period).mean()
        
        # Check for crossovers
        current_data = market_data[-1]
        current_time = current_data.timestamp
        
        # Get recent MA values
        fast_ma_current = df['ma_fast'].iloc[-1]
        slow_ma_current = df['ma_slow'].iloc[-1]
        fast_ma_prev = df['ma_fast'].iloc[-2]
        slow_ma_prev = df['ma_slow'].iloc[-2]
        
        # Golden cross (bullish)
        if fast_ma_prev <= slow_ma_prev and fast_ma_current > slow_ma_current:
            signal = Signal(
                timestamp=current_time,
                symbol=current_data.symbol,
                direction='long',
                confidence=0.7,
                entry_price=current_data.close,
                timeframe=current_data.timeframe,
                metadata={
                    'signal_type': 'golden_cross',
                    'fast_ma': fast_ma_current,
                    'slow_ma': slow_ma_current,
                    'strategy_type': self.get_strategy_type().value
                }
            )
            signals.append(signal)
        
        # Death cross (bearish)
        elif fast_ma_prev >= slow_ma_prev and fast_ma_current < slow_ma_current:
            signal = Signal(
                timestamp=current_time,
                symbol=current_data.symbol,
                direction='short',
                confidence=0.7,
                entry_price=current_data.close,
                timeframe=current_data.timeframe,
                metadata={
                    'signal_type': 'death_cross',
                    'fast_ma': fast_ma_current,
                    'slow_ma': slow_ma_current,
                    'strategy_type': self.get_strategy_type().value
                }
            )
            signals.append(signal)
        
        return signals
    
    def _to_dataframe(self, market_data: List[MarketData]) -> pd.DataFrame:
        """Convert market data to DataFrame"""
        data = []
        for md in market_data:
            data.append({
                'timestamp': md.timestamp,
                'open': md.open,
                'high': md.high,
                'low': md.low,
                'close': md.close,
                'volume': md.volume
            })
        
        df = pd.DataFrame(data)
        df.set_index('timestamp', inplace=True)
        return df

# Register strategies
from .base import StrategyFactory

StrategyFactory.register(BreakoutStrategy)
StrategyFactory.register(MovingAverageCrossoverStrategy)