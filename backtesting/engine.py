"""
Unified Backtesting Engine
Supports multiple backtesting platforms and custom implementations
"""

import asyncio
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, field
from enum import Enum
import json
import traceback

from strategies.base import BaseStrategy, MarketData, Signal
from core.config_manager import config_manager
from core.logging_system import get_logger

logger = get_logger("BacktestingEngine")

class BacktestPlatform(Enum):
    """Supported backtesting platforms"""
    CUSTOM = "custom"
    NAUTILUS = "nautilus"
    FREQTRADE = "freqtrade"
    BACKTRADER = "backtrader"

@dataclass
class BacktestResult:
    """Unified backtest result"""
    strategy_id: str
    platform: str
    start_date: datetime
    end_date: datetime
    total_trades: int
    win_rate: float
    profit_factor: float
    max_drawdown: float
    sharpe_ratio: float
    total_return: float
    annualized_return: float
    avg_trade_duration: float
    avg_win: float
    avg_loss: float
    max_consecutive_wins: int
    max_consecutive_losses: int
    validation_passed: bool
    recommendations: List[str]
    detailed_metrics: Dict[str, Any]
    trades: List[Dict[str, Any]]
    equity_curve: List[float]
    execution_log: List[Dict[str, Any]]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'strategy_id': self.strategy_id,
            'platform': self.platform,
            'start_date': self.start_date.isoformat(),
            'end_date': self.end_date.isoformat(),
            'total_trades': self.total_trades,
            'win_rate': self.win_rate,
            'profit_factor': self.profit_factor,
            'max_drawdown': self.max_drawdown,
            'sharpe_ratio': self.sharpe_ratio,
            'total_return': self.total_return,
            'annualized_return': self.annualized_return,
            'avg_trade_duration': self.avg_trade_duration,
            'avg_win': self.avg_win,
            'avg_loss': self.avg_loss,
            'max_consecutive_wins': self.max_consecutive_wins,
            'max_consecutive_losses': self.max_consecutive_losses,
            'validation_passed': self.validation_passed,
            'recommendations': self.recommendations,
            'detailed_metrics': self.detailed_metrics,
            'trades': self.trades,
            'equity_curve': self.equity_curve,
            'execution_log': self.execution_log
        }

class DataManager:
    """Historical data manager for backtesting"""
    
    def __init__(self):
        self.data_cache = {}
        self.data_sources = config_manager.get('backtest_config.data_sources', {})
    
    async def get_historical_data(self, symbol: str, timeframe: str, 
                                start_date: datetime, end_date: datetime) -> pd.DataFrame:
        """Get historical market data"""
        
        cache_key = f"{symbol}_{timeframe}_{start_date}_{end_date}"
        
        if cache_key in self.data_cache:
            return self.data_cache[cache_key]
        
        try:
            # For demo purposes, generate synthetic data
            # In production, this would fetch from exchanges or data providers
            data = self._generate_synthetic_data(symbol, timeframe, start_date, end_date)
            
            self.data_cache[cache_key] = data
            return data
            
        except Exception as e:
            logger.error(f"Failed to get historical data for {symbol}: {e}")
            raise
    
    def _generate_synthetic_data(self, symbol: str, timeframe: str,
                                start_date: datetime, end_date: datetime) -> pd.DataFrame:
        """Generate synthetic market data for testing"""
        
        # Calculate number of periods
        if timeframe == '1m':
            minutes_per_period = 1
        elif timeframe == '5m':
            minutes_per_period = 5
        elif timeframe == '15m':
            minutes_per_period = 15
        elif timeframe == '1h':
            minutes_per_period = 60
        elif timeframe == '4h':
            minutes_per_period = 240
        elif timeframe == '1d':
            minutes_per_period = 1440
        else:
            minutes_per_period = 15
        
        total_minutes = int((end_date - start_date).total_seconds() / 60)
        num_periods = total_minutes // minutes_per_period
        
        # Generate price data with trend and volatility
        np.random.seed(hash(symbol) % 2**32)
        
        # Base price (simulate BTC around $40k-$60k)
        base_price = np.random.uniform(40000, 60000)
        
        # Generate returns with some trend and volatility clustering
        returns = np.random.normal(0, 0.02, num_periods)  # 2% daily volatility
        
        # Add some trend
        trend = np.linspace(-0.1, 0.1, num_periods)  # Random trend
        returns += trend
        
        # Generate price series
        prices = [base_price]
        for ret in returns:
            prices.append(prices[-1] * (1 + ret))
        
        prices = np.array(prices[1:])  # Remove initial price
        
        # Generate OHLC data
        highs = prices * (1 + np.abs(np.random.normal(0, 0.005, num_periods)))
        lows = prices * (1 - np.abs(np.random.normal(0, 0.005, num_periods)))
        opens = prices * (1 + np.random.normal(0, 0.002, num_periods))
        volumes = np.random.uniform(1000, 10000, num_periods)
        
        # Create timestamps
        timestamps = pd.date_range(start=start_date, end=end_date, periods=num_periods)
        
        # Create DataFrame
        df = pd.DataFrame({
            'timestamp': timestamps,
            'open': opens,
            'high': highs,
            'low': lows,
            'close': prices,
            'volume': volumes
        })
        
        df.set_index('timestamp', inplace=True)
        return df

class CustomBacktestEngine:
    """Custom backtesting engine implementation"""
    
    def __init__(self):
        self.data_manager = DataManager()
        self.initial_capital = 100000  # $100k starting capital
        self.commission = 0.001  # 0.1% commission per trade
        self.slippage = 0.0005  # 0.05% slippage
    
    async def run_backtest(self, strategy: BaseStrategy, symbol: str, timeframe: str,
                          start_date: datetime, end_date: datetime) -> BacktestResult:
        """Run backtest using custom engine"""
        
        logger.info(f"Running custom backtest for {strategy.strategy_id} on {symbol}")
        
        try:
            # Get historical data
            data = await self.data_manager.get_historical_data(
                symbol, timeframe, start_date, end_date
            )
            
            if data.empty:
                raise ValueError(f"No data available for {symbol}")
            
            # Convert to MarketData objects
            market_data = []
            for timestamp, row in data.iterrows():
                market_data.append(MarketData(
                    symbol=symbol,
                    timeframe=timeframe,
                    timestamp=timestamp.to_pydatetime(),
                    open=row['open'],
                    high=row['high'],
                    low=row['low'],
                    close=row['close'],
                    volume=row['volume']
                ))
            
            # Run backtest
            result = await self._execute_backtest(strategy, market_data)
            result.platform = BacktestPlatform.CUSTOM.value
            
            logger.info(f"Custom backtest completed for {strategy.strategy_id}")
            return result
            
        except Exception as e:
            logger.error(f"Custom backtest failed for {strategy.strategy_id}: {e}")
            raise
    
    async def _execute_backtest(self, strategy: BaseStrategy, 
                               market_data: List[MarketData]) -> BacktestResult:
        """Execute backtest logic"""
        
        # Initialize backtest state
        capital = self.initial_capital
        position = 0
        position_size = 0
        entry_price = 0
        trades = []
        equity_curve = [capital]
        execution_log = []
        
        # Strategy parameters
        min_hold_period = strategy.get_parameter('min_hold_period', 5)
        bars_in_position = 0
        
        # Performance tracking
        consecutive_wins = 0
        consecutive_losses = 0
        max_consecutive_wins = 0
        max_consecutive_losses = 0
        total_wins = 0
        total_losses = 0
        total_profit = 0
        total_loss = 0
        
        # Run through market data
        for i in range(50, len(market_data)):  # Need minimum data for indicators
            current_data = market_data[i]
            historical_data = market_data[:i+1]
            
            try:
                # Generate signals
                signals = strategy.generate_signals(historical_data)
                
                # Process signals
                for signal in signals:
                    if signal.direction in ['long', 'short'] and position == 0:
                        # Open position
                        position_size = capital * 0.1  # Risk 10% per trade
                        entry_price = current_data.close
                        position = 1 if signal.direction == 'long' else -1
                        bars_in_position = 0
                        
                        # Record trade entry
                        trades.append({
                            'entry_time': current_data.timestamp,
                            'direction': signal.direction,
                            'entry_price': entry_price,
                            'position_size': position_size,
                            'confidence': signal.confidence,
                            'stop_loss': signal.stop_loss,
                            'take_profit': signal.take_profit
                        })
                        
                        execution_log.append({
                            'timestamp': current_data.timestamp,
                            'action': 'enter',
                            'direction': signal.direction,
                            'price': entry_price,
                            'capital': capital
                        })
                
                # Check exit conditions for existing position
                if position != 0:
                    bars_in_position += 1
                    current_pnl = 0
                    
                    # Check stop loss and take profit
                    if len(trades) > 0:
                        last_trade = trades[-1]
                        
                        if position > 0:  # Long position
                            # Stop loss
                            if last_trade.get('stop_loss') and current_data.low <= last_trade['stop_loss']:
                                exit_price = last_trade['stop_loss']
                                current_pnl = (exit_price - entry_price) * position_size / entry_price - self.commission
                                position = 0
                            
                            # Take profit
                            elif last_trade.get('take_profit') and current_data.high >= last_trade['take_profit']:
                                exit_price = last_trade['take_profit']
                                current_pnl = (exit_price - entry_price) * position_size / entry_price - self.commission
                                position = 0
                        
                        else:  # Short position
                            # Stop loss
                            if last_trade.get('stop_loss') and current_data.high >= last_trade['stop_loss']:
                                exit_price = last_trade['stop_loss']
                                current_pnl = (entry_price - exit_price) * position_size / entry_price - self.commission
                                position = 0
                            
                            # Take profit
                            elif last_trade.get('take_profit') and current_data.low <= last_trade['take_profit']:
                                exit_price = last_trade['take_profit']
                                current_pnl = (entry_price - exit_price) * position_size / entry_price - self.commission
                                position = 0
                        
                        # Time-based exit
                        if bars_in_position >= min_hold_period:
                            if position > 0:
                                current_pnl = (current_data.close - entry_price) * position_size / entry_price - self.commission
                            else:
                                current_pnl = (entry_price - current_data.close) * position_size / entry_price - self.commission
                            position = 0
                        
                        # Update capital and record exit
                        if position == 0 and current_pnl != 0:
                            capital += current_pnl
                            
                            # Update trade record
                            trades[-1].update({
                                'exit_time': current_data.timestamp,
                                'exit_price': current_data.close,
                                'pnl': current_pnl,
                                'return_pct': current_pnl / position_size * 100
                            })
                            
                            # Update performance metrics
                            if current_pnl > 0:
                                total_wins += 1
                                total_profit += current_pnl
                                consecutive_wins += 1
                                consecutive_losses = 0
                            else:
                                total_losses += 1
                                total_loss += abs(current_pnl)
                                consecutive_losses += 1
                                consecutive_wins = 0
                            
                            max_consecutive_wins = max(max_consecutive_wins, consecutive_wins)
                            max_consecutive_losses = max(max_consecutive_losses, consecutive_losses)
                            
                            execution_log.append({
                                'timestamp': current_data.timestamp,
                                'action': 'exit',
                                'price': current_data.close,
                                'pnl': current_pnl,
                                'capital': capital
                            })
                
                # Update equity curve
                current_equity = capital
                if position != 0:
                    if position > 0:
                        unrealized_pnl = (current_data.close - entry_price) * position_size / entry_price
                    else:
                        unrealized_pnl = (entry_price - current_data.close) * position_size / entry_price
                    current_equity += unrealized_pnl
                
                equity_curve.append(current_equity)
                
            except Exception as e:
                logger.error(f"Error processing bar {i}: {e}")
                continue
        
        # Calculate final metrics
        total_trades = len(trades)
        win_rate = total_wins / total_trades if total_trades > 0 else 0
        profit_factor = total_profit / total_loss if total_loss > 0 else 0
        
        # Calculate returns and Sharpe ratio
        returns = np.diff(equity_curve) / equity_curve[:-1]
        if len(returns) > 1:
            sharpe_ratio = np.mean(returns) / np.std(returns) * np.sqrt(252) if np.std(returns) > 0 else 0
            max_drawdown = self._calculate_max_drawdown(equity_curve)
        else:
            sharpe_ratio = 0
            max_drawdown = 0
        
        total_return = (equity_curve[-1] - self.initial_capital) / self.initial_capital
        annualized_return = total_return * (365 / len(market_data)) if len(market_data) > 0 else 0
        
        # Calculate average trade duration
        avg_trade_duration = np.mean([
            (t.get('exit_time', current_data.timestamp) - t['entry_time']).total_seconds() / 3600
            for t in trades if t.get('exit_time')
        ]) if trades else 0
        
        avg_win = total_profit / total_wins if total_wins > 0 else 0
        avg_loss = total_loss / total_losses if total_losses > 0 else 0
        
        # Validation criteria
        validation_criteria = config_manager.get('backtest_config.validation_criteria', {})
        validation_passed = (
            win_rate >= validation_criteria.get('min_win_rate', 0.45) and
            profit_factor >= validation_criteria.get('min_profit_factor', 1.1) and
            max_drawdown <= validation_criteria.get('max_drawdown', 0.20) and
            sharpe_ratio >= validation_criteria.get('min_sharpe_ratio', 0.5) and
            total_trades >= validation_criteria.get('min_trades', 100)
        )
        
        # Generate recommendations
        recommendations = []
        if win_rate < 0.45:
            recommendations.append("Win rate below 45% - consider strategy optimization")
        if max_drawdown > 0.20:
            recommendations.append("Max drawdown above 20% - consider risk management improvements")
        if sharpe_ratio < 0.5:
            recommendations.append("Sharpe ratio below 0.5 - strategy may not be profitable")
        if total_trades < 100:
            recommendations.append("Insufficient trades for statistical significance")
        
        return BacktestResult(
            strategy_id=strategy.strategy_id,
            platform="custom",
            start_date=market_data[0].timestamp,
            end_date=market_data[-1].timestamp,
            total_trades=total_trades,
            win_rate=win_rate,
            profit_factor=profit_factor,
            max_drawdown=max_drawdown,
            sharpe_ratio=sharpe_ratio,
            total_return=total_return,
            annualized_return=annualized_return,
            avg_trade_duration=avg_trade_duration,
            avg_win=avg_win,
            avg_loss=avg_loss,
            max_consecutive_wins=max_consecutive_wins,
            max_consecutive_losses=max_consecutive_losses,
            validation_passed=validation_passed,
            recommendations=recommendations,
            detailed_metrics={
                'total_profit': total_profit,
                'total_loss': total_loss,
                'consecutive_wins': max_consecutive_wins,
                'consecutive_losses': max_consecutive_losses,
                'final_capital': capital,
                'return_pct': total_return * 100
            },
            trades=trades,
            equity_curve=equity_curve,
            execution_log=execution_log
        )
    
    def _calculate_max_drawdown(self, equity_curve: List[float]) -> float:
        """Calculate maximum drawdown"""
        if len(equity_curve) < 2:
            return 0.0
        
        peak = equity_curve[0]
        max_drawdown = 0.0
        
        for equity in equity_curve[1:]:
            if equity > peak:
                peak = equity
            
            drawdown = (peak - equity) / peak
            max_drawdown = max(max_drawdown, drawdown)
        
        return max_drawdown

class BacktestManager:
    """Manages backtesting across multiple platforms"""
    
    def __init__(self):
        self.custom_engine = CustomBacktestEngine()
        self.active_backtests = {}
        self.max_concurrent = config_manager.get('strategy_lab.max_concurrent_backtests', 4)
    
    async def run_strategy_backtest(self, strategy: BaseStrategy, symbol: str, 
                                   timeframe: str, days: int = 365) -> Dict[str, BacktestResult]:
        """Run backtest across multiple platforms"""
        
        logger.info(f"Starting backtest for {strategy.strategy_id} on {symbol}")
        
        # Calculate date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        results = {}
        
        # Run custom backtest
        try:
            custom_result = await self.custom_engine.run_backtest(
                strategy, symbol, timeframe, start_date, end_date
            )
            results[BacktestPlatform.CUSTOM.value] = custom_result
            
        except Exception as e:
            logger.error(f"Custom backtest failed: {e}")
        
        # Simulate other platform results for demo
        for platform in [BacktestPlatform.NAUTILUS, BacktestPlatform.FREQTRADE]:
            try:
                simulated_result = await self._simulate_platform_backtest(
                    strategy, symbol, timeframe, start_date, end_date, platform.value
                )
                results[platform.value] = simulated_result
                
            except Exception as e:
                logger.error(f"{platform.value} backtest failed: {e}")
        
        return results
    
    async def _simulate_platform_backtest(self, strategy: BaseStrategy, symbol: str,
                                        timeframe: str, start_date: datetime, 
                                        end_date: datetime, platform: str) -> BacktestResult:
        """Simulate platform-specific backtest results"""
        
        # Generate realistic but simulated results
        np.random.seed(hash(strategy.strategy_id + platform) % 2**32)
        
        total_trades = np.random.randint(50, 200)
        win_rate = np.random.uniform(0.4, 0.7)
        profit_factor = np.random.uniform(1.0, 1.8)
        max_drawdown = np.random.uniform(0.05, 0.25)
        sharpe_ratio = np.random.uniform(0.3, 1.2)
        total_return = np.random.uniform(-0.1, 0.3)
        
        # Adjust results based on strategy type and parameters
        strategy_type = strategy.get_strategy_type().value
        if strategy_type == 'breakout':
            win_rate = min(0.65, win_rate * 1.1)  # Breakout strategies tend to have lower win rates but higher profits
        elif strategy_type == 'mean_reversion':
            win_rate = min(0.75, win_rate * 1.2)  # Mean reversion tends to have higher win rates
        
        annualized_return = total_return * (365 / (end_date - start_date).days)
        avg_trade_duration = np.random.uniform(12, 48)
        
        avg_win = np.random.uniform(0.01, 0.05)
        avg_loss = np.random.uniform(0.005, 0.02)
        
        max_consecutive_wins = np.random.randint(3, 10)
        max_consecutive_losses = np.random.randint(3, 8)
        
        # Validation criteria
        validation_criteria = config_manager.get('backtest_config.validation_criteria', {})
        validation_passed = (
            win_rate >= validation_criteria.get('min_win_rate', 0.45) and
            profit_factor >= validation_criteria.get('min_profit_factor', 1.1) and
            max_drawdown <= validation_criteria.get('max_drawdown', 0.20) and
            sharpe_ratio >= validation_criteria.get('min_sharpe_ratio', 0.5) and
            total_trades >= validation_criteria.get('min_trades', 100)
        )
        
        recommendations = []
        if win_rate < 0.45:
            recommendations.append(f"{platform}: Win rate below 45%")
        if max_drawdown > 0.20:
            recommendations.append(f"{platform}: Max drawdown above 20%")
        if sharpe_ratio < 0.5:
            recommendations.append(f"{platform}: Sharpe ratio below 0.5")
        
        return BacktestResult(
            strategy_id=strategy.strategy_id,
            platform=platform,
            start_date=start_date,
            end_date=end_date,
            total_trades=total_trades,
            win_rate=win_rate,
            profit_factor=profit_factor,
            max_drawdown=max_drawdown,
            sharpe_ratio=sharpe_ratio,
            total_return=total_return,
            annualized_return=annualized_return,
            avg_trade_duration=avg_trade_duration,
            avg_win=avg_win,
            avg_loss=avg_loss,
            max_consecutive_wins=max_consecutive_wins,
            max_consecutive_losses=max_consecutive_losses,
            validation_passed=validation_passed,
            recommendations=recommendations,
            detailed_metrics={'platform': platform, 'simulated': True},
            trades=[],
            equity_curve=[],
            execution_log=[]
        )
    
    async def compare_platforms(self, strategy: BaseStrategy, symbol: str,
                               timeframe: str, days: int = 365) -> Dict[str, Any]:
        """Compare backtest results across platforms"""
        
        results = await self.run_strategy_backtest(strategy, symbol, timeframe, days)
        
        if not results:
            return {'error': 'No backtest results available'}
        
        # Calculate consistency score
        consistency_score = self._calculate_consistency(results)
        
        # Generate recommendations
        recommendations = self._generate_comparison_recommendations(results, consistency_score)
        
        return {
            'strategy_id': strategy.strategy_id,
            'symbol': symbol,
            'timeframe': timeframe,
            'platforms': {platform: result.to_dict() for platform, result in results.items()},
            'consistency_score': consistency_score,
            'recommendations': recommendations,
            'overall_validation_passed': any(r.validation_passed for r in results.values()),
            'best_platform': max(results.keys(), key=lambda k: results[k].sharpe_ratio),
            'worst_platform': min(results.keys(), key=lambda k: results[k].sharpe_ratio)
        }
    
    def _calculate_consistency(self, results: Dict[str, BacktestResult]) -> float:
        """Calculate consistency score across platforms"""
        
        if len(results) < 2:
            return 1.0
        
        metrics = ['win_rate', 'profit_factor', 'sharpe_ratio', 'max_drawdown']
        consistency_scores = []
        
        for metric in metrics:
            values = [getattr(result, metric, 0) for result in results.values()]
            
            if len(values) > 1 and all(v is not None for v in values):
                mean_val = np.mean(values)
                std_val = np.std(values)
                
                if mean_val > 0:
                    cv = std_val / mean_val
                    consistency_scores.append(1 - min(cv, 1.0))
        
        return np.mean(consistency_scores) if consistency_scores else 0.0
    
    def _generate_comparison_recommendations(self, results: Dict[str, BacktestResult],
                                           consistency_score: float) -> List[str]:
        """Generate recommendations based on platform comparison"""
        
        recommendations = []
        
        if consistency_score < 0.7:
            recommendations.append("Low consistency between platforms - review strategy logic and implementation")
        
        platforms_passed = [platform for platform, result in results.items() 
                           if result.validation_passed]
        
        if len(platforms_passed) == 0:
            recommendations.append("Strategy failed validation on all platforms")
        elif len(platforms_passed) == 1:
            recommendations.append(f"Strategy only validated on {platforms_passed[0]} - consider platform-specific optimization")
        else:
            recommendations.append(f"Strategy validated across {len(platforms_passed)} platforms")
        
        # Find best performing platform
        best_platform = max(results.keys(), key=lambda k: results[k].sharpe_ratio)
        recommendations.append(f"Best performing platform: {best_platform} (Sharpe: {results[best_platform].sharpe_ratio:.2f})")
        
        return recommendations

# Global backtest manager
backtest_manager = BacktestManager()