"""
Strategy Registry and Management
"""

import sqlite3
import json
import threading
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from .base import BaseStrategy, StrategyStatus, StrategyFactory
from core.config_manager import config_manager
from core.logging_system import get_logger

logger = get_logger("StrategyRegistry")

class StrategyRegistry:
    """Central registry for managing strategies"""
    
    def __init__(self, db_path: str = None):
        self.db_path = db_path or config_manager.get('database.path', './data/trading_swarm.db')
        self.connection = None
        self.lock = threading.RLock()
        
        # Ensure data directory exists
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize database
        self._init_database()
    
    def _init_database(self) -> None:
        """Initialize strategy database"""
        with self.lock:
            self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
            self.connection.row_factory = sqlite3.Row
            
            # Create strategies table
            self.connection.execute('''
                CREATE TABLE IF NOT EXISTS strategies (
                    strategy_id TEXT PRIMARY KEY,
                    strategy_type TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    timeframe TEXT NOT NULL,
                    parameters TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    performance_metrics TEXT,
                    last_signal TEXT,
                    total_trades INTEGER DEFAULT 0,
                    win_rate REAL DEFAULT 0.0,
                    profit_factor REAL DEFAULT 0.0,
                    sharpe_ratio REAL DEFAULT 0.0,
                    max_drawdown REAL DEFAULT 0.0,
                    total_return REAL DEFAULT 0.0
                )
            ''')
            
            # Create strategy_signals table
            self.connection.execute('''
                CREATE TABLE IF NOT EXISTS strategy_signals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    strategy_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    entry_price REAL,
                    stop_loss REAL,
                    take_profit REAL,
                    position_size REAL,
                    timeframe TEXT,
                    metadata TEXT,
                    executed BOOLEAN DEFAULT FALSE,
                    pnl REAL DEFAULT 0.0,
                    FOREIGN KEY (strategy_id) REFERENCES strategies (strategy_id)
                )
            ''')
            
            # Create strategy_performance table
            self.connection.execute('''
                CREATE TABLE IF NOT EXISTS strategy_performance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    strategy_id TEXT NOT NULL,
                    date TEXT NOT NULL,
                    total_return REAL DEFAULT 0.0,
                    daily_return REAL DEFAULT 0.0,
                    win_rate REAL DEFAULT 0.0,
                    sharpe_ratio REAL DEFAULT 0.0,
                    max_drawdown REAL DEFAULT 0.0,
                    total_trades INTEGER DEFAULT 0,
                    FOREIGN KEY (strategy_id) REFERENCES strategies (strategy_id)
                )
            ''')
            
            self.connection.commit()
            logger.info("Strategy database initialized")
    
    def register_strategy(self, strategy: BaseStrategy) -> bool:
        """Register a new strategy"""
        with self.lock:
            try:
                cursor = self.connection.execute('''
                    INSERT OR REPLACE INTO strategies (
                        strategy_id, strategy_type, symbol, timeframe,
                        parameters, status, created_at, updated_at,
                        performance_metrics
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    strategy.strategy_id,
                    strategy.get_strategy_type().value,
                    strategy.parameters.get('symbol', 'BTC/USDT'),
                    strategy.parameters.get('timeframe', '15m'),
                    json.dumps(strategy.parameters),
                    strategy.status.value,
                    strategy.created_at.isoformat(),
                    strategy.updated_at.isoformat(),
                    json.dumps(strategy.performance_metrics)
                ))
                
                self.connection.commit()
                logger.info(f"Strategy {strategy.strategy_id} registered successfully")
                return True
                
            except Exception as e:
                logger.error(f"Failed to register strategy {strategy.strategy_id}: {e}")
                return False
    
    def get_strategy(self, strategy_id: str) -> Optional[BaseStrategy]:
        """Get strategy by ID"""
        with self.lock:
            cursor = self.connection.execute('''
                SELECT * FROM strategies WHERE strategy_id = ?
            ''', (strategy_id,))
            
            row = cursor.fetchone()
            if row:
                strategy_data = dict(row)
                strategy_data['parameters'] = json.loads(strategy_data['parameters'])
                strategy_data['performance_metrics'] = json.loads(strategy_data['performance_metrics'] or '{}')
                
                # Create strategy instance
                strategy_type = strategy_data['strategy_type']
                strategy = StrategyFactory.create(
                    strategy_type,
                    strategy_data['strategy_id'],
                    strategy_data['parameters']
                )
                
                strategy.status = StrategyStatus(strategy_data['status'])
                strategy.created_at = datetime.fromisoformat(strategy_data['created_at'])
                strategy.updated_at = datetime.fromisoformat(strategy_data['updated_at'])
                strategy.performance_metrics = strategy_data['performance_metrics']
                
                return strategy
            
            return None
    
    def get_strategies(self, status: Optional[StrategyStatus] = None, 
                      symbol: Optional[str] = None,
                      strategy_type: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get strategies with optional filtering"""
        with self.lock:
            query = "SELECT * FROM strategies WHERE 1=1"
            params = []
            
            if status:
                query += " AND status = ?"
                params.append(status.value)
            
            if symbol:
                query += " AND symbol = ?"
                params.append(symbol)
            
            if strategy_type:
                query += " AND strategy_type = ?"
                params.append(strategy_type)
            
            query += " ORDER BY updated_at DESC"
            
            cursor = self.connection.execute(query, params)
            strategies = []
            
            for row in cursor.fetchall():
                strategy_data = dict(row)
                strategy_data['parameters'] = json.loads(strategy_data['parameters'])
                strategy_data['performance_metrics'] = json.loads(strategy_data['performance_metrics'] or '{}')
                strategies.append(strategy_data)
            
            return strategies
    
    def update_strategy_status(self, strategy_id: str, status: StrategyStatus) -> bool:
        """Update strategy status"""
        with self.lock:
            try:
                cursor = self.connection.execute('''
                    UPDATE strategies 
                    SET status = ?, updated_at = ?
                    WHERE strategy_id = ?
                ''', (status.value, datetime.now().isoformat(), strategy_id))
                
                self.connection.commit()
                return cursor.rowcount > 0
                
            except Exception as e:
                logger.error(f"Failed to update strategy {strategy_id} status: {e}")
                return False
    
    def update_strategy_performance(self, strategy_id: str, 
                                  metrics: Dict[str, Any]) -> bool:
        """Update strategy performance metrics"""
        with self.lock:
            try:
                cursor = self.connection.execute('''
                    UPDATE strategies 
                    SET performance_metrics = ?, 
                        total_trades = ?,
                        win_rate = ?,
                        profit_factor = ?,
                        sharpe_ratio = ?,
                        max_drawdown = ?,
                        total_return = ?,
                        updated_at = ?
                    WHERE strategy_id = ?
                ''', (
                    json.dumps(metrics),
                    metrics.get('total_trades', 0),
                    metrics.get('win_rate', 0.0),
                    metrics.get('profit_factor', 0.0),
                    metrics.get('sharpe_ratio', 0.0),
                    metrics.get('max_drawdown', 0.0),
                    metrics.get('total_return', 0.0),
                    datetime.now().isoformat(),
                    strategy_id
                ))
                
                self.connection.commit()
                return cursor.rowcount > 0
                
            except Exception as e:
                logger.error(f"Failed to update strategy {strategy_id} performance: {e}")
                return False
    
    def record_signal(self, signal: Dict[str, Any]) -> bool:
        """Record strategy signal"""
        with self.lock:
            try:
                cursor = self.connection.execute('''
                    INSERT INTO strategy_signals (
                        strategy_id, timestamp, symbol, direction,
                        confidence, entry_price, stop_loss, take_profit,
                        position_size, timeframe, metadata
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    signal['strategy_id'],
                    signal['timestamp'].isoformat(),
                    signal['symbol'],
                    signal['direction'],
                    signal['confidence'],
                    signal.get('entry_price'),
                    signal.get('stop_loss'),
                    signal.get('take_profit'),
                    signal.get('position_size'),
                    signal.get('timeframe'),
                    json.dumps(signal.get('metadata', {}))
                ))
                
                self.connection.commit()
                return True
                
            except Exception as e:
                logger.error(f"Failed to record signal: {e}")
                return False
    
    def get_strategy_signals(self, strategy_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Get strategy signals"""
        with self.lock:
            cursor = self.connection.execute('''
                SELECT * FROM strategy_signals 
                WHERE strategy_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            ''', (strategy_id, limit))
            
            signals = []
            for row in cursor.fetchall():
                signal_data = dict(row)
                signal_data['metadata'] = json.loads(signal_data['metadata'] or '{}')
                signal_data['timestamp'] = datetime.fromisoformat(signal_data['timestamp'])
                signals.append(signal_data)
            
            return signals
    
    def update_signal_execution(self, signal_id: int, executed: bool, pnl: float = 0.0) -> bool:
        """Update signal execution status"""
        with self.lock:
            try:
                cursor = self.connection.execute('''
                    UPDATE strategy_signals 
                    SET executed = ?, pnl = ?
                    WHERE id = ?
                ''', (executed, pnl, signal_id))
                
                self.connection.commit()
                return cursor.rowcount > 0
                
            except Exception as e:
                logger.error(f"Failed to update signal execution: {e}")
                return False
    
    def record_performance(self, strategy_id: str, performance_data: Dict[str, Any]) -> bool:
        """Record daily performance"""
        with self.lock:
            try:
                cursor = self.connection.execute('''
                    INSERT INTO strategy_performance (
                        strategy_id, date, total_return, daily_return,
                        win_rate, sharpe_ratio, max_drawdown, total_trades
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    strategy_id,
                    performance_data['date'].isoformat(),
                    performance_data.get('total_return', 0.0),
                    performance_data.get('daily_return', 0.0),
                    performance_data.get('win_rate', 0.0),
                    performance_data.get('sharpe_ratio', 0.0),
                    performance_data.get('max_drawdown', 0.0),
                    performance_data.get('total_trades', 0)
                ))
                
                self.connection.commit()
                return True
                
            except Exception as e:
                logger.error(f"Failed to record performance: {e}")
                return False
    
    def get_performance_history(self, strategy_id: str, days: int = 30) -> List[Dict[str, Any]]:
        """Get performance history"""
        with self.lock:
            cursor = self.connection.execute('''
                SELECT * FROM strategy_performance 
                WHERE strategy_id = ?
                ORDER BY date DESC
                LIMIT ?
            ''', (strategy_id, days))
            
            performance = []
            for row in cursor.fetchall():
                perf_data = dict(row)
                perf_data['date'] = datetime.fromisoformat(perf_data['date']).date()
                performance.append(perf_data)
            
            return performance
    
    def get_top_strategies(self, metric: str = 'sharpe_ratio', 
                          limit: int = 10,
                          status: Optional[StrategyStatus] = None) -> List[Dict[str, Any]]:
        """Get top performing strategies"""
        with self.lock:
            query = f"SELECT * FROM strategies WHERE 1=1"
            params = []
            
            if status:
                query += " AND status = ?"
                params.append(status.value)
            
            query += f" ORDER BY {metric} DESC LIMIT ?"
            params.append(limit)
            
            cursor = self.connection.execute(query, params)
            strategies = []
            
            for row in cursor.fetchall():
                strategy_data = dict(row)
                strategy_data['parameters'] = json.loads(strategy_data['parameters'])
                strategy_data['performance_metrics'] = json.loads(strategy_data['performance_metrics'] or '{}')
                strategies.append(strategy_data)
            
            return strategies
    
    def cleanup_old_data(self, days: int = 90) -> int:
        """Clean up old signal and performance data"""
        with self.lock:
            try:
                cutoff_date = datetime.now() - pd.Timedelta(days=days)
                
                # Clean old signals
                cursor1 = self.connection.execute('''
                    DELETE FROM strategy_signals 
                    WHERE timestamp < ?
                ''', (cutoff_date.isoformat(),))
                
                # Clean old performance data
                cursor2 = self.connection.execute('''
                    DELETE FROM strategy_performance 
                    WHERE date < ?
                ''', (cutoff_date.isoformat(),))
                
                self.connection.commit()
                total_deleted = cursor1.rowcount + cursor2.rowcount
                
                logger.info(f"Cleaned up {total_deleted} old records")
                return total_deleted
                
            except Exception as e:
                logger.error(f"Failed to cleanup old data: {e}")
                return 0
    
    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()

# Global strategy registry instance
strategy_registry = StrategyRegistry()