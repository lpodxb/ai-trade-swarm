"""
Lab Orchestrator - Strategy Management and Promotion System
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

from strategies.base import BaseStrategy, StrategyStatus, StrategyType, StrategyFactory
from strategies.registry import strategy_registry
from backtesting.engine import backtest_manager, BacktestResult
from core.config_manager import config_manager
from core.logging_system import get_logger
from agents.llm_agents import StrategyDeveloperAgent

logger = get_logger("LabOrchestrator")

class PromotionDecision(Enum):
    """Promotion decision outcomes"""
    PROMOTE = "promote"
    DEMOTE = "demote"
    HOLD = "hold"
    RETIRE = "retire"

@dataclass
class StrategyEvaluation:
    """Strategy evaluation result"""
    strategy_id: str
    current_status: StrategyStatus
    proposed_status: StrategyStatus
    decision: PromotionDecision
    confidence: float
    reasoning: List[str]
    metrics: Dict[str, Any]
    backtest_results: Dict[str, Any]
    risk_assessment: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)

class LabOrchestrator:
    """Central orchestrator for strategy lab operations"""
    
    def __init__(self):
        self.config = config_manager
        self.developer_agent = StrategyDeveloperAgent()
        self.evaluation_queue = asyncio.Queue()
        self.running = False
        self.worker_task = None
        self.lock = threading.RLock()
        
        # Load promotion rules
        self.promotion_rules = self.config.get('strategy_lab.promotion_rules', {})
        self.risk_limits = self.config.get('strategy_lab.risk_limits', {})
        
        logger.info("Lab Orchestrator initialized")
    
    async def start(self):
        """Start the orchestrator"""
        if self.running:
            return
        
        self.running = True
        self.worker_task = asyncio.create_task(self._evaluation_worker())
        logger.info("Lab Orchestrator started")
    
    async def stop(self):
        """Stop the orchestrator"""
        self.running = False
        if self.worker_task:
            await self.worker_task
        logger.info("Lab Orchestrator stopped")
    
    async def submit_strategy_for_evaluation(self, strategy: BaseStrategy) -> bool:
        """Submit strategy for evaluation"""
        try:
            await self.evaluation_queue.put(strategy)
            logger.info(f"Strategy {strategy.strategy_id} submitted for evaluation")
            return True
        except Exception as e:
            logger.error(f"Failed to submit strategy {strategy.strategy_id}: {e}")
            return False
    
    async def _evaluation_worker(self):
        """Background worker for strategy evaluation"""
        while self.running:
            try:
                # Get strategy from queue
                strategy = await asyncio.wait_for(self.evaluation_queue.get(), timeout=1.0)
                
                # Evaluate strategy
                evaluation = await self.evaluate_strategy(strategy)
                
                # Process evaluation result
                await self._process_evaluation_result(evaluation)
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Error in evaluation worker: {e}")
                await asyncio.sleep(5)  # Brief pause on error
    
    async def evaluate_strategy(self, strategy: BaseStrategy) -> StrategyEvaluation:
        """Comprehensive strategy evaluation"""
        logger.info(f"Evaluating strategy {strategy.strategy_id}")
        
        try:
            # Get current strategy info
            current_status = strategy.status
            
            # Run backtests
            backtest_results = await self._run_strategy_backtests(strategy)
            
            # Analyze performance
            performance_analysis = self._analyze_performance(strategy, backtest_results)
            
            # Risk assessment
            risk_assessment = await self._assess_strategy_risk(strategy, backtest_results)
            
            # Make promotion decision
            decision, proposed_status, confidence, reasoning = await self._make_promotion_decision(
                strategy, backtest_results, performance_analysis, risk_assessment
            )
            
            # Create evaluation result
            evaluation = StrategyEvaluation(
                strategy_id=strategy.strategy_id,
                current_status=current_status,
                proposed_status=proposed_status,
                decision=decision,
                confidence=confidence,
                reasoning=reasoning,
                metrics=performance_analysis,
                backtest_results=backtest_results,
                risk_assessment=risk_assessment
            )
            
            logger.info(f"Strategy {strategy.strategy_id} evaluation completed: {decision.value}")
            return evaluation
            
        except Exception as e:
            logger.error(f"Strategy evaluation failed for {strategy.strategy_id}: {e}")
            return StrategyEvaluation(
                strategy_id=strategy.strategy_id,
                current_status=strategy.status,
                proposed_status=strategy.status,
                decision=PromotionDecision.HOLD,
                confidence=0.0,
                reasoning=[f"Evaluation failed: {str(e)}"],
                metrics={},
                backtest_results={},
                risk_assessment={}
            )
    
    async def _run_strategy_backtests(self, strategy: BaseStrategy) -> Dict[str, Any]:
        """Run backtests across multiple platforms"""
        
        symbol = strategy.parameters.get('symbol', 'BTC/USDT')
        timeframe = strategy.parameters.get('timeframe', '15m')
        
        # Run backtests
        results = await backtest_manager.compare_platforms(
            strategy, symbol, timeframe, days=365
        )
        
        return results
    
    def _analyze_performance(self, strategy: BaseStrategy, 
                           backtest_results: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze strategy performance across platforms"""
        
        if not backtest_results.get('platforms'):
            return {'error': 'No backtest results available'}
        
        platforms = backtest_results['platforms']
        
        # Extract key metrics
        metrics = {}
        for platform, result in platforms.items():
            if isinstance(result, dict):
                metrics[platform] = {
                    'total_trades': result.get('total_trades', 0),
                    'win_rate': result.get('win_rate', 0.0),
                    'profit_factor': result.get('profit_factor', 0.0),
                    'sharpe_ratio': result.get('sharpe_ratio', 0.0),
                    'max_drawdown': result.get('max_drawdown', 0.0),
                    'total_return': result.get('total_return', 0.0),
                    'validation_passed': result.get('validation_passed', False)
                }
        
        # Calculate aggregate metrics
        if metrics:
            avg_metrics = {
                'avg_total_trades': np.mean([m['total_trades'] for m in metrics.values()]),
                'avg_win_rate': np.mean([m['win_rate'] for m in metrics.values()]),
                'avg_sharpe_ratio': np.mean([m['sharpe_ratio'] for m in metrics.values()]),
                'avg_max_drawdown': np.mean([m['max_drawdown'] for m in metrics.values()]),
                'platforms_passed': sum(1 for m in metrics.values() if m['validation_passed']),
                'total_platforms': len(metrics)
            }
            
            metrics['aggregate'] = avg_metrics
        
        return metrics
    
    async def _assess_strategy_risk(self, strategy: BaseStrategy, 
                                  backtest_results: Dict[str, Any]) -> Dict[str, Any]:
        """Assess strategy risk"""
        
        risk_assessment = {
            'risk_score': 0.0,
            'risk_factors': [],
            'recommendations': []
        }
        
        try:
            # Get strategy parameters
            max_position_size = strategy.get_parameter('max_position_size', 0.1)
            volatility_threshold = strategy.get_parameter('volatility_threshold', 0.02)
            
            # Calculate risk score (0-100, higher = more risky)
            risk_score = 0
            
            # Position size risk
            if max_position_size > 0.2:
                risk_score += 20
                risk_assessment['risk_factors'].append('High position size')
            
            # Volatility risk
            if volatility_threshold > 0.05:
                risk_score += 15
                risk_assessment['risk_factors'].append('High volatility threshold')
            
            # Performance-based risk
            if backtest_results.get('platforms'):
                platforms = backtest_results['platforms']
                avg_drawdown = np.mean([
                    result.get('max_drawdown', 0) for result in platforms.values()
                    if isinstance(result, dict)
                ])
                
                if avg_drawdown > 0.15:
                    risk_score += 25
                    risk_assessment['risk_factors'].append('High historical drawdown')
                
                consistency_score = backtest_results.get('consistency_score', 0)
                if consistency_score < 0.7:
                    risk_score += 15
                    risk_assessment['risk_factors'].append('Low platform consistency')
            
            # Strategy-specific risk factors
            strategy_type = strategy.get_strategy_type().value
            if strategy_type == 'high_frequency':
                risk_score += 10
                risk_assessment['risk_factors'].append('High frequency trading')
            
            risk_assessment['risk_score'] = min(risk_score, 100)
            
            # Generate recommendations
            if risk_score > 70:
                risk_assessment['recommendations'].append("High risk strategy - reduce position sizes")
            elif risk_score > 50:
                risk_assessment['recommendations'].append("Medium risk strategy - monitor closely")
            
            if consistency_score < 0.5:
                risk_assessment['recommendations'].append("Inconsistent results across platforms")
            
        except Exception as e:
            logger.error(f"Risk assessment failed: {e}")
            risk_assessment['risk_factors'].append(f"Assessment error: {e}")
        
        return risk_assessment
    
    async def _make_promotion_decision(self, strategy: BaseStrategy,
                                     backtest_results: Dict[str, Any],
                                     performance_analysis: Dict[str, Any],
                                     risk_assessment: Dict[str, Any]) -> Tuple[PromotionDecision, StrategyStatus, float, List[str]]:
        """Make promotion/demotion decision"""
        
        current_status = strategy.status
        proposed_status = current_status
        confidence = 0.0
        reasoning = []
        
        try:
            # Get promotion rules
            lab_to_paper_rules = self.promotion_rules.get('lab_to_paper', {})
            paper_to_live_rules = self.promotion_rules.get('paper_to_live', {})
            
            # Analyze performance metrics
            aggregate_metrics = performance_analysis.get('aggregate', {})
            avg_sharpe = aggregate_metrics.get('avg_sharpe_ratio', 0)
            avg_win_rate = aggregate_metrics.get('avg_win_rate', 0)
            platforms_passed = aggregate_metrics.get('platforms_passed', 0)
            total_platforms = aggregate_metrics.get('total_platforms', 1)
            
            # Risk factors
            risk_score = risk_assessment.get('risk_score', 0)
            
            # Decision logic based on current status
            if current_status == StrategyStatus.LAB:
                # Lab to Paper promotion criteria
                if (avg_sharpe >= lab_to_paper_rules.get('min_sharpe', 1.5) and
                    avg_win_rate >= lab_to_paper_rules.get('min_win_rate', 0.5) and
                    platforms_passed >= max(1, total_platforms * 0.5) and
                    risk_score <= 60):
                    
                    proposed_status = StrategyStatus.PAPER
                    decision = PromotionDecision.PROMOTE
                    confidence = min(0.95, avg_sharpe / 2.0)  # Confidence based on Sharpe ratio
                    reasoning = [
                        f"Sharpe ratio {avg_sharpe:.2f} meets criteria",
                        f"Win rate {avg_win_rate:.1%} meets criteria",
                        f"Validated on {platforms_passed}/{total_platforms} platforms",
                        "Ready for paper trading"
                    ]
                else:
                    decision = PromotionDecision.HOLD
                    confidence = 0.3
                    reasoning = [
                        "Does not meet paper trading criteria",
                        f"Sharpe ratio {avg_sharpe:.2f} (required: {lab_to_paper_rules.get('min_sharpe', 1.5)})",
                        f"Win rate {avg_win_rate:.1%} (required: {lab_to_paper_rules.get('min_win_rate', 0.5)})",
                        f"Risk score {risk_score}/100"
                    ]
            
            elif current_status == StrategyStatus.PAPER:
                # Paper to Live promotion criteria
                # This would check paper trading performance over time
                paper_days = (datetime.now() - strategy.created_at).days
                min_paper_days = paper_to_live_rules.get('paper_trading_days', 30)
                
                if (paper_days >= min_paper_days and
                    avg_sharpe >= paper_to_live_rules.get('min_paper_sharpe', 1.0) and
                    risk_score <= 50):
                    
                    proposed_status = StrategyStatus.LIVE
                    decision = PromotionDecision.PROMOTE
                    confidence = 0.8
                    reasoning = [
                        f"Paper traded for {paper_days} days",
                        f"Sharpe ratio {avg_sharpe:.2f} meets live criteria",
                        "Ready for live trading"
                    ]
                else:
                    decision = PromotionDecision.HOLD
                    confidence = 0.5
                    reasoning = [
                        "Not ready for live trading",
                        f"Paper trading days: {paper_days}/{min_paper_days}",
                        f"Sharpe ratio: {avg_sharpe:.2f}"
                    ]
            
            elif current_status == StrategyStatus.LIVE:
                # Live strategy monitoring
                if avg_sharpe < 0.5 or risk_score > 70:
                    proposed_status = StrategyStatus.PAPER
                    decision = PromotionDecision.DEMOTE
                    confidence = 0.7
                    reasoning = [
                        "Live performance degraded",
                        f"Sharpe ratio {avg_sharpe:.2f} below threshold",
                        f"Risk score {risk_score} too high",
                        "Demoting to paper trading"
                    ]
                else:
                    decision = PromotionDecision.HOLD
                    confidence = 0.8
                    reasoning = ["Live performance acceptable"]
            
            else:
                decision = PromotionDecision.HOLD
                confidence = 0.0
                reasoning = ["Unknown strategy status"]
            
        except Exception as e:
            logger.error(f"Promotion decision failed: {e}")
            decision = PromotionDecision.HOLD
            confidence = 0.0
            reasoning = [f"Decision error: {e}"]
        
        return decision, proposed_status, confidence, reasoning
    
    async def _process_evaluation_result(self, evaluation: StrategyEvaluation) -> bool:
        """Process evaluation result and update strategy status"""
        
        try:
            # Update strategy status if promoted/demoted
            if evaluation.decision in [PromotionDecision.PROMOTE, PromotionDecision.DEMOTE]:
                success = strategy_registry.update_strategy_status(
                    evaluation.strategy_id, evaluation.proposed_status
                )
                
                if success:
                    logger.info(f"Strategy {evaluation.strategy_id} status updated to {evaluation.proposed_status.value}")
                else:
                    logger.error(f"Failed to update strategy {evaluation.strategy_id} status")
                    return False
            
            # Record evaluation result
            await self._record_evaluation(evaluation)
            
            # Update strategy performance metrics
            if evaluation.metrics:
                strategy_registry.update_strategy_performance(
                    evaluation.strategy_id, evaluation.metrics
                )
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to process evaluation result: {e}")
            return False
    
    async def _record_evaluation(self, evaluation: StrategyEvaluation) -> bool:
        """Record evaluation result for historical tracking"""
        
        try:
            # This would typically save to a database
            # For now, just log the evaluation
            logger.info(f"Evaluation recorded for {evaluation.strategy_id}: {evaluation.decision.value}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to record evaluation: {e}")
            return False
    
    async def generate_new_strategies(self, market_analysis: Dict[str, Any], 
                                    count: int = 3) -> List[BaseStrategy]:
        """Generate new strategies using AI"""
        
        logger.info(f"Generating {count} new strategies")
        
        new_strategies = []
        
        try:
            # Use AI agent to generate strategy ideas
            strategy_ideas = await self.developer_agent.generate_strategy_ideas(
                market_analysis, count
            )
            
            # Convert ideas to strategies
            for i, idea in enumerate(strategy_ideas):
                strategy_id = f"ai_generated_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{i}"
                
                # Create strategy based on idea
                strategy = StrategyFactory.create(
                    idea['strategy_type'],
                    strategy_id,
                    idea['parameters']
                )
                
                # Register strategy
                if strategy_registry.register_strategy(strategy):
                    new_strategies.append(strategy)
                    logger.info(f"Generated strategy: {strategy_id}")
            
            return new_strategies
            
        except Exception as e:
            logger.error(f"Strategy generation failed: {e}")
            return []
    
    async def optimize_strategy_parameters(self, strategy: BaseStrategy) -> BaseStrategy:
        """Optimize strategy parameters using genetic algorithms"""
        
        logger.info(f"Optimizing parameters for {strategy.strategy_id}")
        
        try:
            # Get current parameters
            current_params = strategy.parameters.copy()
            
            # Generate parameter variations
            optimized_params = await self.developer_agent.optimize_parameters(
                strategy, current_params
            )
            
            # Create new strategy with optimized parameters
            new_strategy_id = f"{strategy.strategy_id}_opt_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            new_strategy = StrategyFactory.create(
                strategy.get_strategy_type().value,
                new_strategy_id,
                optimized_params
            )
            
            # Register optimized strategy
            if strategy_registry.register_strategy(new_strategy):
                logger.info(f"Created optimized strategy: {new_strategy_id}")
                return new_strategy
            
            return strategy
            
        except Exception as e:
            logger.error(f"Parameter optimization failed: {e}")
            return strategy
    
    def get_lab_statistics(self) -> Dict[str, Any]:
        """Get strategy lab statistics"""
        
        try:
            # Get all strategies
            all_strategies = strategy_registry.get_strategies()
            
            # Count by status
            status_counts = {}
            for status in StrategyStatus:
                status_counts[status.value] = len([
                    s for s in all_strategies if s['status'] == status.value
                ])
            
            # Get top performing strategies
            top_strategies = strategy_registry.get_top_strategies(limit=10)
            
            return {
                'total_strategies': len(all_strategies),
                'status_distribution': status_counts,
                'top_performers': top_strategies,
                'active_strategies': len([s for s in all_strategies if s['status'] in ['paper', 'live']]),
                'lab_strategies': len([s for s in all_strategies if s['status'] == 'lab'])
            }
            
        except Exception as e:
            logger.error(f"Failed to get lab statistics: {e}")
            return {}

# Global lab orchestrator instance
lab_orchestrator = LabOrchestrator()