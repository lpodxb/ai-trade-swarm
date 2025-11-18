"""
Multi-Pair Trading Orchestration System
"""

import asyncio
import json
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import threading
import traceback

from strategies.base import BaseStrategy, MarketData, Signal
from strategies.registry import strategy_registry
from agents.llm_agents import consensus_engine
from backtesting.engine import backtest_manager
from lab.orchestrator import lab_orchestrator
from core.config_manager import config_manager
from core.logging_system import get_logger

logger = get_logger("MultiPairManager")

class TradingMode(Enum):
    """Trading operation modes"""
    PAPER = "paper"
    LIVE = "live"
    BACKTEST = "backtest"

@dataclass
class MarketPairConfig:
    """Configuration for a trading pair"""
    symbol: str
    exchange: str
    timeframe: str
    enabled: bool = True
    max_position_size: float = 0.1
    max_strategies: int = 5
    risk_multiplier: float = 1.0
    strategies: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'symbol': self.symbol,
            'exchange': self.exchange,
            'timeframe': self.timeframe,
            'enabled': self.enabled,
            'max_position_size': self.max_position_size,
            'max_strategies': self.max_strategies,
            'risk_multiplier': self.risk_multiplier,
            'strategies': self.strategies
        }

@dataclass
class PortfolioState:
    """Portfolio state for a trading pair"""
    symbol: str
    timestamp: datetime
    total_value: float
    position_value: float
    cash_value: float
    unrealized_pnl: float
    realized_pnl: float
    current_position: float  # -1 to 1
    active_strategies: List[str]
    risk_metrics: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'symbol': self.symbol,
            'timestamp': self.timestamp.isoformat(),
            'total_value': self.total_value,
            'position_value': self.position_value,
            'cash_value': self.cash_value,
            'unrealized_pnl': self.unrealized_pnl,
            'realized_pnl': self.realized_pnl,
            'current_position': self.current_position,
            'active_strategies': self.active_strategies,
            'risk_metrics': self.risk_metrics
        }

class MarketDataManager:
    """Manages market data for multiple pairs"""
    
    def __init__(self):
        self.data_cache = {}
        self.cache_timeout = timedelta(minutes=5)
        self.lock = threading.RLock()
    
    async def get_market_data(self, symbol: str, timeframe: str) -> Dict[str, Any]:
        """Get market data for a symbol"""
        cache_key = f"{symbol}_{timeframe}"
        
        with self.lock:
            if cache_key in self.data_cache:
                cached_data, timestamp = self.data_cache[cache_key]
                if datetime.now() - timestamp < self.cache_timeout:
                    return cached_data
        
        # Fetch fresh data (simplified for demo)
        market_data = await self._fetch_market_data(symbol, timeframe)
        
        with self.lock:
            self.data_cache[cache_key] = (market_data, datetime.now())
        
        return market_data
    
    async def _fetch_market_data(self, symbol: str, timeframe: str) -> Dict[str, Any]:
        """Fetch market data from exchange"""
        
        # Generate realistic market data for demo
        np.random.seed(hash(symbol + timeframe) % 2**32)
        
        base_price = {
            'BTC/USDT': 50000,
            'ETH/USDT': 3000,
            'ADA/USDT': 1.5,
            'SOL/USDT': 100,
            'DOT/USDT': 20
        }.get(symbol, 100)
        
        current_price = base_price * (1 + np.random.normal(0, 0.02))
        
        return {
            'symbol': symbol,
            'timeframe': timeframe,
            'price': current_price,
            'change_24h': np.random.uniform(-10, 10),
            'volume': np.random.uniform(1000000, 10000000),
            'price_history': [current_price * (1 + np.random.normal(0, 0.001)) for _ in range(100)],
            'news': ['Market showing mixed signals', 'Institutional interest growing'],
            'social_sentiment': {'twitter': np.random.uniform(0.3, 0.8), 'reddit': np.random.uniform(0.2, 0.7)},
            'volatility': np.random.uniform(0.01, 0.05),
            'correlations': {
                'btc': 1.0 if 'BTC' in symbol else np.random.uniform(0.3, 0.9),
                'eth': 0.8 if 'ETH' in symbol else np.random.uniform(0.2, 0.8),
                'sp500': np.random.uniform(0.1, 0.4),
                'gold': np.random.uniform(-0.2, 0.2),
                'dxy': np.random.uniform(-0.5, -0.1)
            },
            'market_regime': np.random.choice(['trending', 'choppy', 'volatile', 'normal'])
        }

class MultiPairManager:
    """Manages trading across multiple pairs"""
    
    def __init__(self):
        self.config = config_manager
        self.data_manager = MarketDataManager()
        self.active_pairs = {}
        self.portfolio_state = {}
        self.running = False
        self.worker_tasks = []
        self.lock = threading.RLock()
        
        # Initialize from configuration
        self._load_pair_configs()
        
        logger.info("MultiPairManager initialized")
    
    def _load_pair_configs(self):
        """Load pair configurations from config"""
        pair_configs = self.config.get('trading_config.active_pairs', [])
        
        for config in pair_configs:
            pair_config = MarketPairConfig(
                symbol=config['symbol'],
                exchange=config['exchange'],
                timeframe=config['timeframe'],
                enabled=config.get('enabled', True),
                max_position_size=config.get('max_position_size', 0.1),
                max_strategies=config.get('max_strategies', 5),
                risk_multiplier=config.get('risk_multiplier', 1.0),
                strategies=config.get('strategies', [])
            )
            
            self.active_pairs[pair_config.symbol] = pair_config
            
            # Initialize portfolio state
            self.portfolio_state[pair_config.symbol] = PortfolioState(
                symbol=pair_config.symbol,
                timestamp=datetime.now(),
                total_value=100000,  # $100k per pair
                position_value=0,
                cash_value=100000,
                unrealized_pnl=0,
                realized_pnl=0,
                current_position=0,
                active_strategies=[],
                risk_metrics={
                    'var_95': 0,
                    'sharpe_ratio': 0,
                    'max_drawdown': 0
                }
            )
    
    async def start(self):
        """Start multi-pair trading"""
        if self.running:
            return
        
        self.running = True
        
        # Start worker tasks for each enabled pair
        for symbol, pair_config in self.active_pairs.items():
            if pair_config.enabled:
                task = asyncio.create_task(self._pair_worker(symbol))
                self.worker_tasks.append(task)
                logger.info(f"Started worker for {symbol}")
        
        # Start portfolio management task
        portfolio_task = asyncio.create_task(self._portfolio_manager())
        self.worker_tasks.append(portfolio_task)
        
        logger.info("MultiPairManager started")
    
    async def stop(self):
        """Stop multi-pair trading"""
        self.running = False
        
        # Cancel all worker tasks
        for task in self.worker_tasks:
            task.cancel()
        
        # Wait for tasks to complete
        await asyncio.gather(*self.worker_tasks, return_exceptions=True)
        
        logger.info("MultiPairManager stopped")
    
    async def _pair_worker(self, symbol: str):
        """Worker task for individual pair"""
        pair_config = self.active_pairs[symbol]
        
        while self.running:
            try:
                # Get market data
                market_data = await self.data_manager.get_market_data(
                    symbol, pair_config.timeframe
                )
                
                # Get AI consensus
                consensus = await consensus_engine.get_consensus(market_data)
                
                # Strategy selection and execution
                await self._execute_pair_strategy(symbol, market_data, consensus)
                
                # Update portfolio state
                await self._update_portfolio_state(symbol, market_data)
                
                # Sleep until next cycle
                await asyncio.sleep(60)  # 1 minute cycles
                
            except Exception as e:
                logger.error(f"Error in {symbol} worker: {e}")
                await asyncio.sleep(10)  # Brief pause on error
    
    async def _execute_pair_strategy(self, symbol: str, market_data: Dict[str, Any], 
                                   consensus: Dict[str, Any]):
        """Execute strategy for a specific pair"""
        
        pair_config = self.active_pairs[symbol]
        
        if not consensus.get('should_trade', False):
            return
        
        # Get active strategies for this pair
        active_strategies = await self._get_active_strategies(symbol)
        
        # Strategy selection based on consensus
        selected_strategies = await self._select_strategies(
            symbol, consensus, active_strategies
        )
        
        # Execute strategy signals
        for strategy in selected_strategies:
            try:
                # Convert market data to MarketData objects
                market_data_objects = self._convert_to_market_data(market_data)
                
                # Generate signals
                signals = strategy.generate_signals(market_data_objects)
                
                # Process signals
                for signal in signals:
                    await self._process_signal(symbol, strategy, signal, consensus)
                    
            except Exception as e:
                logger.error(f"Strategy execution failed for {strategy.strategy_id}: {e}")
    
    async def _get_active_strategies(self, symbol: str) -> List[BaseStrategy]:
        """Get active strategies for a symbol"""
        
        pair_config = self.active_pairs[symbol]
        strategies = []
        
        # Get strategies from registry
        for strategy_id in pair_config.strategies:
            strategy = strategy_registry.get_strategy(strategy_id)
            if strategy and strategy.status in [StrategyStatus.PAPER, StrategyStatus.LIVE]:
                strategies.append(strategy)
        
        return strategies
    
    async def _select_strategies(self, symbol: str, consensus: Dict[str, Any], 
                               active_strategies: List[BaseStrategy]) -> List[BaseStrategy]:
        """Select strategies based on consensus and market conditions"""
        
        if not active_strategies:
            return []
        
        # Score strategies based on consensus
        scored_strategies = []
        for strategy in active_strategies:
            score = self._score_strategy(strategy, consensus)
            scored_strategies.append((strategy, score))
        
        # Select top strategies
        scored_strategies.sort(key=lambda x: x[1], reverse=True)
        
        pair_config = self.active_pairs[symbol]
        max_strategies = pair_config.max_strategies
        
        return [strategy for strategy, score in scored_strategies[:max_strategies]]
    
    def _score_strategy(self, strategy: BaseStrategy, consensus: Dict[str, Any]) -> float:
        """Score strategy based on consensus and performance"""
        
        score = 0.0
        
        # Consensus alignment
        strategy_type = strategy.get_strategy_type().value
        recommended_strategies = consensus.get('recommended_strategies', [])
        
        if strategy_type in recommended_strategies:
            score += 0.4
        
        # Performance metrics
        metrics = strategy.performance_metrics
        if metrics:
            score += metrics.get('sharpe_ratio', 0) * 0.3
            score += metrics.get('win_rate', 0) * 0.2
        
        # Confidence boost
        score += consensus.get('confidence', 0) * 0.1
        
        return min(1.0, score)
    
    def _convert_to_market_data(self, market_data: Dict[str, Any]) -> List[MarketData]:
        """Convert dict market data to MarketData objects"""
        
        # Simplified conversion for demo
        price_history = market_data.get('price_history', [])
        
        return [
            MarketData(
                symbol=market_data.get('symbol', ''),
                timeframe=market_data.get('timeframe', '15m'),
                timestamp=datetime.now() - timedelta(minutes=i),
                open=price * 0.999,
                high=price * 1.001,
                low=price * 0.998,
                close=price,
                volume=np.random.uniform(1000, 10000),
                indicators={'rsi': np.random.uniform(30, 70)}
            )
            for i, price in enumerate(price_history[-50:])
        ]
    
    async def _process_signal(self, symbol: str, strategy: BaseStrategy, 
                            signal: Signal, consensus: Dict[str, Any]):
        """Process trading signal"""
        
        pair_config = self.active_pairs[symbol]
        portfolio = self.portfolio_state[symbol]
        
        # Risk-adjusted position sizing
        position_size = self._calculate_position_size(
            signal, consensus, pair_config, portfolio
        )
        
        # Create trade decision
        trade_decision = {
            'symbol': symbol,
            'strategy_id': strategy.strategy_id,
            'direction': signal.direction,
            'position_size': position_size,
            'confidence': signal.confidence * consensus.get('confidence', 0),
            'entry_price': signal.entry_price,
            'stop_loss': signal.stop_loss,
            'take_profit': signal.take_profit,
            'signal_metadata': signal.metadata
        }
        
        # Log trade decision
        logger.info(f"Trade decision for {symbol}: {trade_decision}")
        
        # Update portfolio state (simplified)
        await self._update_position(symbol, trade_decision)
    
    def _calculate_position_size(self, signal: Signal, consensus: Dict[str, Any],
                               pair_config: MarketPairConfig, 
                               portfolio: PortfolioState) -> float:
        """Calculate risk-adjusted position size"""
        
        # Base position size from signal confidence
        base_size = signal.confidence * pair_config.max_position_size
        
        # Adjust for consensus confidence
        consensus_adjustment = consensus.get('confidence', 0.5)
        base_size *= consensus_adjustment
        
        # Adjust for portfolio risk
        portfolio_risk = abs(portfolio.current_position)
        risk_adjustment = 1.0 - portfolio_risk
        base_size *= risk_adjustment
        
        # Apply pair-specific risk multiplier
        base_size *= pair_config.risk_multiplier
        
        return min(base_size, pair_config.max_position_size)
    
    async def _update_position(self, symbol: str, trade_decision: Dict[str, Any]):
        """Update portfolio position (simplified)"""
        
        portfolio = self.portfolio_state[symbol]
        
        with self.lock:
            # Update position
            if trade_decision['direction'] == 'long':
                portfolio.current_position = min(1.0, portfolio.current_position + trade_decision['position_size'])
            elif trade_decision['direction'] == 'short':
                portfolio.current_position = max(-1.0, portfolio.current_position - trade_decision['position_size'])
            
            # Update values (simplified)
            portfolio.position_value = portfolio.total_value * abs(portfolio.current_position)
            portfolio.cash_value = portfolio.total_value - portfolio.position_value
    
    async def _update_portfolio_state(self, symbol: str, market_data: Dict[str, Any]):
        """Update portfolio state"""
        
        portfolio = self.portfolio_state[symbol]
        
        with self.lock:
            portfolio.timestamp = datetime.now()
            
            # Update P&L (simplified)
            price_change = market_data.get('change_24h', 0) / 100
            portfolio.unrealized_pnl = portfolio.position_value * price_change * portfolio.current_position
            
            # Update total value
            portfolio.total_value += portfolio.unrealized_pnl
    
    async def _portfolio_manager(self):
        """Portfolio management task"""
        
        while self.running:
            try:
                # Rebalance portfolio
                await self._rebalance_portfolio()
                
                # Risk management
                await self._portfolio_risk_management()
                
                # Performance reporting
                await self._generate_portfolio_report()
                
                # Sleep
                await asyncio.sleep(300)  # 5 minute cycles
                
            except Exception as e:
                logger.error(f"Portfolio manager error: {e}")
                await asyncio.sleep(30)
    
    async def _rebalance_portfolio(self):
        """Rebalance portfolio across pairs"""
        
        total_value = sum(p.total_value for p in self.portfolio_state.values())
        
        if total_value == 0:
            return
        
        # Calculate target allocations
        target_allocations = {}
        for symbol, portfolio in self.portfolio_state.items():
            pair_config = self.active_pairs[symbol]
            target_allocations[symbol] = portfolio.total_value / total_value
        
        # Log rebalancing decisions
        logger.info(f"Portfolio rebalancing: {target_allocations}")
    
    async def _portfolio_risk_management(self):
        """Portfolio-level risk management"""
        
        total_exposure = sum(abs(p.current_position) for p in self.portfolio_state.values())
        max_total_exposure = len(self.portfolio_state) * 0.8  # 80% max exposure
        
        if total_exposure > max_total_exposure:
            logger.warning(f"High portfolio exposure: {total_exposure:.2f}")
            
            # Reduce positions
            for symbol, portfolio in self.portfolio_state.items():
                if abs(portfolio.current_position) > 0.5:
                    portfolio.current_position *= 0.8  # Reduce by 20%
    
    async def _generate_portfolio_report(self):
        """Generate portfolio performance report"""
        
        total_value = sum(p.total_value for p in self.portfolio_state.values())
        total_pnl = sum(p.realized_pnl + p.unrealized_pnl for p in self.portfolio_state.values())
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'total_value': total_value,
            'total_pnl': total_pnl,
            'pairs': {symbol: state.to_dict() for symbol, state in self.portfolio_state.items()}
        }
        
        logger.info(f"Portfolio report: {json.dumps(report, indent=2)}")
    
    def get_portfolio_summary(self) -> Dict[str, Any]:
        """Get portfolio summary"""
        
        total_value = sum(p.total_value for p in self.portfolio_state.values())
        total_pnl = sum(p.realized_pnl + p.unrealized_pnl for p in self.portfolio_state.values())
        active_pairs = sum(1 for p in self.portfolio_state.values() if abs(p.current_position) > 0)
        
        return {
            'total_value': total_value,
            'total_pnl': total_pnl,
            'active_pairs': active_pairs,
            'total_pairs': len(self.portfolio_state),
            'pairs': {symbol: state.to_dict() for symbol, state in self.portfolio_state.items()}
        }
    
    async def add_pair(self, pair_config: MarketPairConfig) -> bool:
        """Add new trading pair"""
        
        try:
            self.active_pairs[pair_config.symbol] = pair_config
            
            # Initialize portfolio state
            self.portfolio_state[pair_config.symbol] = PortfolioState(
                symbol=pair_config.symbol,
                timestamp=datetime.now(),
                total_value=100000,
                position_value=0,
                cash_value=100000,
                unrealized_pnl=0,
                realized_pnl=0,
                current_position=0,
                active_strategies=[],
                risk_metrics={}
            )
            
            # Start worker if running
            if self.running and pair_config.enabled:
                task = asyncio.create_task(self._pair_worker(pair_config.symbol))
                self.worker_tasks.append(task)
            
            logger.info(f"Added trading pair: {pair_config.symbol}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add pair {pair_config.symbol}: {e}")
            return False
    
    async def remove_pair(self, symbol: str) -> bool:
        """Remove trading pair"""
        
        try:
            if symbol in self.active_pairs:
                del self.active_pairs[symbol]
                del self.portfolio_state[symbol]
                
                logger.info(f"Removed trading pair: {symbol}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to remove pair {symbol}: {e}")
            return False

# Global multi-pair manager instance
multi_pair_manager = MultiPairManager()