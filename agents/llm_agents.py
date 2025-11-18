"""
Enhanced AI Agents for Trading and Strategy Development
"""

import asyncio
import json
import numpy as np
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
import traceback

from core.config_manager import config_manager
from core.logging_system import get_logger
from strategies.base import BaseStrategy, StrategyType, StrategyParameters, MarketData, Signal

logger = get_logger("LLMAgents")

class BaseLLMAgent(ABC):
    """Base class for LLM-powered agents"""
    
    def __init__(self, agent_id: str, model_config: Dict[str, Any]):
        self.agent_id = agent_id
        self.model_config = model_config
        self.memory = []
        self.learning_rate = 0.01
        self.performance_history = []
        self.client = None
        
        # Initialize LLM client (placeholder for Ollama integration)
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize LLM client"""
        # This would integrate with Ollama or other LLM services
        # For now, we'll use a mock implementation
        self.client = MockLLMClient(self.model_config)
    
    @abstractmethod
    async def analyze(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze market data and generate insights"""
        pass
    
    async def query_llm(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """Query the LLM with a prompt"""
        try:
            response = await self.client.generate(prompt, **kwargs)
            return response
        except Exception as e:
            logger.error(f"LLM query failed for {self.agent_id}: {e}")
            return self._generate_fallback_response()
    
    def _generate_fallback_response(self) -> Dict[str, Any]:
        """Generate fallback response when LLM fails"""
        return {
            'confidence': 0.5,
            'direction': 'neutral',
            'reasoning': ['LLM unavailable - using fallback logic'],
            'metadata': {'fallback': True}
        }
    
    def update_performance(self, analysis: Dict[str, Any], outcome: Dict[str, Any]) -> None:
        """Update agent performance based on outcome"""
        self.performance_history.append({
            'analysis': analysis,
            'outcome': outcome,
            'timestamp': datetime.now()
        })
        
        # Update learning rate based on performance
        if outcome.get('success', False):
            self.learning_rate *= 1.01
        else:
            self.learning_rate *= 0.99
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get agent performance metrics"""
        if not self.performance_history:
            return {'accuracy': 0, 'total_analyses': 0, 'learning_rate': self.learning_rate}
        
        total_analyses = len(self.performance_history)
        successful_analyses = sum(1 for outcome in self.performance_history 
                                if outcome['outcome'].get('success', False))
        
        return {
            'accuracy': successful_analyses / total_analyses if total_analyses > 0 else 0,
            'total_analyses': total_analyses,
            'learning_rate': self.learning_rate
        }

class MockLLMClient:
    """Mock LLM client for demonstration"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.model_name = config.get('model_name', 'mock-model')
    
    async def generate(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """Generate mock LLM response"""
        
        # Simulate processing delay
        await asyncio.sleep(0.1)
        
        # Generate realistic but random response
        np.random.seed(hash(prompt) % 2**32)
        
        confidence = np.random.uniform(0.6, 0.95)
        direction = np.random.choice(['long', 'short', 'neutral'], p=[0.4, 0.4, 0.2])
        
        # Generate reasoning based on prompt content
        if 'sentiment' in prompt.lower():
            reasoning = [
                "Market sentiment analysis indicates bullish bias",
                "Social media sentiment score: 0.7",
                "News flow predominantly positive"
            ]
        elif 'technical' in prompt.lower():
            reasoning = [
                "Technical indicators show oversold conditions",
                "Support level holding at current price",
                "Volume patterns suggest accumulation"
            ]
        elif 'risk' in prompt.lower():
            reasoning = [
                "Volatility within acceptable ranges",
                "Risk-adjusted return metrics favorable",
                "Correlation with market moderate"
            ]
        else:
            reasoning = [
                "Comprehensive analysis completed",
                "Multiple factors considered",
                "Decision based on weighted evidence"
            ]
        
        return {
            'confidence': confidence,
            'direction': direction,
            'reasoning': reasoning,
            'metadata': {
                'model': self.model_name,
                'processing_time': 0.1,
                'prompt_length': len(prompt)
            }
        }

class SentimentAgent(BaseLLMAgent):
    """Market sentiment analysis agent"""
    
    def __init__(self):
        config = config_manager.get('llm_config.models.sentiment_agent', {})
        super().__init__("SentimentAgent", config)
    
    async def analyze(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze market sentiment"""
        
        prompt = f"""
        Analyze the market sentiment for {market_data.get('symbol', 'BTC/USDT')} based on:
        
        Price Data:
        - Current Price: ${market_data.get('price', 0):,.2f}
        - 24h Change: {market_data.get('change_24h', 0):.2f}%
        - Volume: {market_data.get('volume', 0):,.0f}
        
        News Headlines: {market_data.get('news', [])[:5]}
        Social Media Sentiment: {market_data.get('social_sentiment', {})}
        
        On-chain Metrics: {market_data.get('onchain_metrics', {})}
        
        Provide sentiment analysis including:
        1. Overall sentiment score (-1 to 1)
        2. Key sentiment drivers
        3. Risk assessment
        4. Trading recommendation
        
        Format response as JSON with keys: confidence, direction, reasoning, sentiment_score
        """
        
        response = await self.query_llm(prompt, temperature=0.1, max_tokens=2048)
        
        # Add sentiment-specific metrics
        response['sentiment_score'] = np.random.uniform(-1, 1)
        response['sentiment_sources'] = ['news', 'social', 'onchain']
        
        return response

class TechnicalAgent(BaseLLMAgent):
    """Technical analysis agent"""
    
    def __init__(self):
        config = config_manager.get('llm_config.models.technical_agent', {})
        super().__init__("TechnicalAgent", config)
        self.indicators_cache = {}
    
    async def analyze(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze technical indicators"""
        
        price_history = market_data.get('price_history', [])
        
        if len(price_history) < 50:
            return {
                'confidence': 0.5,
                'direction': 'neutral',
                'reasoning': ['Insufficient data for technical analysis'],
                'metadata': {'data_points': len(price_history)}
            }
        
        # Calculate technical indicators
        indicators = self._calculate_indicators(price_history)
        
        prompt = f"""
        Perform technical analysis for {market_data.get('symbol', 'BTC/USDT')}:
        
        Current Price: ${price_history[-1]:,.2f}
        
        Technical Indicators:
        - RSI(14): {indicators.get('rsi', 0):.2f}
        - MACD: {indicators.get('macd', 0):.4f}
        - Signal Line: {indicators.get('macd_signal', 0):.4f}
        - Bollinger Upper: ${indicators.get('bb_upper', 0):,.2f}
        - Bollinger Lower: ${indicators.get('bb_lower', 0):,.2f}
        - 20-day SMA: ${indicators.get('sma_20', 0):,.2f}
        - 50-day SMA: ${indicators.get('sma_50', 0):,.2f}
        
        Support/Resistance Levels:
        - Next Support: ${indicators.get('support_1', 0):,.2f}
        - Next Resistance: ${indicators.get('resistance_1', 0):,.2f}
        
        Analyze:
        1. Trend direction and strength
        2. Momentum indicators
        3. Support/resistance levels
        4. Entry/exit signals
        5. Risk levels
        
        Provide specific price targets and stop losses.
        """
        
        response = await self.query_llm(prompt, temperature=0.2, max_tokens=1536)
        
        # Add technical analysis metadata
        response['indicators'] = indicators
        response['analysis_type'] = 'technical'
        
        return response
    
    def _calculate_indicators(self, price_history: List[float]) -> Dict[str, float]:
        """Calculate technical indicators"""
        if len(price_history) < 20:
            return {}
        
        prices = np.array(price_history)
        
        # Simple Moving Averages
        sma_20 = np.mean(prices[-20:]) if len(prices) >= 20 else prices[-1]
        sma_50 = np.mean(prices[-50:]) if len(prices) >= 50 else sma_20
        
        # RSI calculation
        rsi = self._calculate_rsi(prices)
        
        # MACD calculation (simplified)
        ema_12 = np.mean(prices[-12:]) if len(prices) >= 12 else prices[-1]
        ema_26 = np.mean(prices[-26:]) if len(prices) >= 26 else prices[-1]
        macd = ema_12 - ema_26
        macd_signal = macd * 0.9  # Simplified signal line
        
        # Bollinger Bands
        bb_period = 20
        bb_std = np.std(prices[-bb_period:]) if len(prices) >= bb_period else prices[-1] * 0.02
        bb_middle = sma_20
        bb_upper = bb_middle + (bb_std * 2)
        bb_lower = bb_middle - (bb_std * 2)
        
        # Support/Resistance levels (simplified)
        recent_high = np.max(prices[-20:])
        recent_low = np.min(prices[-20:])
        
        return {
            'sma_20': sma_20,
            'sma_50': sma_50,
            'rsi': rsi,
            'macd': macd,
            'macd_signal': macd_signal,
            'bb_upper': bb_upper,
            'bb_lower': bb_lower,
            'bb_middle': bb_middle,
            'support_1': recent_low,
            'resistance_1': recent_high
        }
    
    def _calculate_rsi(self, prices: np.ndarray, period: int = 14) -> float:
        """Calculate RSI"""
        if len(prices) < period + 1:
            return 50.0
        
        deltas = np.diff(prices)
        seed = deltas[:period]
        up = seed[seed >= 0].sum() / period
        down = -seed[seed < 0].sum() / period
        rs = up / down if down != 0 else 1
        rsi = 100 - (100 / (1 + rs))
        
        return rsi

class RiskAgent(BaseLLMAgent):
    """Risk assessment agent"""
    
    def __init__(self):
        config = config_manager.get('llm_config.models.risk_agent', {})
        super().__init__("RiskAgent", config)
    
    async def analyze(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """Assess market risk"""
        
        price_history = market_data.get('price_history', [])
        
        if len(price_history) < 20:
            volatility = 0.1
        else:
            returns = np.diff(np.log(price_history))
            volatility = np.std(returns) * np.sqrt(24 * 365)  # Annualized volatility
        
        prompt = f"""
        Perform comprehensive risk assessment for {market_data.get('symbol', 'BTC/USDT')}:
        
        Market Conditions:
        - Current Volatility: {volatility:.2%}
        - Price Level: ${price_history[-1]:,.2f} if price_history else 0
        - Market Cap: {market_data.get('market_cap', 'Unknown')}
        - 24h Volume: {market_data.get('volume', 0):,.0f}
        
        Risk Factors to Analyze:
        1. Market volatility risk
        2. Liquidity risk
        3. Correlation risk
        4. Tail risk (black swan events)
        5. Regulatory risk
        6. Technical risk (exchange issues)
        
        Current Portfolio Context:
        - Existing positions: {market_data.get('existing_positions', [])}
        - Total exposure: {market_data.get('total_exposure', 0):.2%}
        - Available capital: {market_data.get('available_capital', 0):,.2f}
        
        Provide:
        1. Overall risk score (0-100)
        2. Risk-adjusted position size recommendation
        3. Specific risk mitigation measures
        4. Emergency exit criteria
        """
        
        response = await self.query_llm(prompt, temperature=0.05, max_tokens=1024)
        
        # Add risk-specific metrics
        risk_score = min(100, volatility * 1000)  # Simple risk score
        
        response['risk_score'] = risk_score
        response['volatility'] = volatility
        response['risk_level'] = 'high' if risk_score > 70 else 'medium' if risk_score > 40 else 'low'
        
        return response

class CorrelationAgent(BaseLLMAgent):
    """Market correlation and regime analysis agent"""
    
    def __init__(self):
        config = config_manager.get('llm_config.models.correlation_agent', {})
        super().__init__("CorrelationAgent", config)
    
    async def analyze(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze market correlations and regime"""
        
        # Get correlation data
        correlations = market_data.get('correlations', {})
        
        prompt = f"""
        Analyze market correlations and regime for {market_data.get('symbol', 'BTC/USDT')}:
        
        Correlation Analysis:
        - BTC Correlation: {correlations.get('btc', 1.0):.2f}
        - ETH Correlation: {correlations.get('eth', 0.8):.2f}
        - Stock Market Correlation: {correlations.get('sp500', 0.3):.2f}
        - Gold Correlation: {correlations.get('gold', -0.1):.2f}
        - USD Index Correlation: {correlations.get('dxy', -0.4):.2f}
        
        Market Regime Indicators:
        - Volatility Regime: {market_data.get('volatility_regime', 'normal')}
        - Trend Strength: {market_data.get('trend_strength', 0.5):.2f}
        - Market Breadth: {market_data.get('market_breadth', 0.6):.2f}
        - Risk-On/Risk-Off: {market_data.get('risk_on_off', 'neutral')}
        
        Identify:
        1. Current market regime (trending/choppy, risk-on/off)
        2. Correlation patterns and changes
        3. Leading/lagging indicators
        4. Best strategy types for current regime
        5. Diversification opportunities
        
        Provide regime-based trading recommendations.
        """
        
        response = await self.query_llm(prompt, temperature=0.15, max_tokens=1280)
        
        # Add correlation analysis
        response['correlations'] = correlations
        response['regime'] = market_data.get('volatility_regime', 'normal')
        response['recommended_strategies'] = self._get_regime_strategies(market_data)
        
        return response
    
    def _get_regime_strategies(self, market_data: Dict[str, Any]) -> List[str]:
        """Get recommended strategies for current regime"""
        regime = market_data.get('volatility_regime', 'normal')
        
        strategy_map = {
            'low_volatility': ['mean_reversion', 'arbitrage'],
            'high_volatility': ['breakout', 'momentum'],
            'trending': ['momentum', 'trend_following'],
            'choppy': ['mean_reversion', 'range_trading'],
            'normal': ['balanced', 'diversified']
        }
        
        return strategy_map.get(regime, ['balanced'])

class DecisionAgent(BaseLLMAgent):
    """Final decision-making agent"""
    
    def __init__(self):
        config = config_manager.get('llm_config.models.decision_agent', {})
        super().__init__("DecisionAgent", config)
        self.agents = []
    
    def add_agent(self, agent: BaseLLMAgent):
        """Add sub-agent for consensus"""
        self.agents.append(agent)
    
    async def analyze(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """Make final decision based on all agent inputs"""
        
        # Collect inputs from all agents
        agent_inputs = {}
        for agent in self.agents:
            try:
                analysis = await agent.analyze(market_data)
                agent_inputs[agent.agent_id] = analysis
            except Exception as e:
                logger.error(f"Agent {agent.agent_id} failed: {e}")
                agent_inputs[agent.agent_id] = agent._generate_fallback_response()
        
        # Create consensus prompt
        prompt = f"""
        Synthesize final trading decision based on multi-agent analysis:
        
        Agent Inputs:
        {json.dumps(agent_inputs, indent=2, default=str)}
        
        Market Context:
        - Symbol: {market_data.get('symbol', 'BTC/USDT')}
        - Current Price: ${market_data.get('price', 0):,.2f}
        - Timeframe: {market_data.get('timeframe', '15m')}
        
        Decision Framework:
        1. Weight agent inputs by their historical accuracy
        2. Consider current market regime and risk environment
        3. Apply position sizing based on confidence and risk
        4. Define clear entry/exit criteria
        5. Account for correlation and portfolio effects
        
        Provide final decision with:
        - Direction (long/short/neutral)
        - Confidence score (0-1)
        - Position size recommendation
        - Entry price/targets
        - Risk management rules
        - Expected holding period
        """
        
        response = await self.query_llm(prompt, temperature=0.3, max_tokens=512)
        
        # Add consensus information
        response['agent_consensus'] = agent_inputs
        response['num_agents'] = len(self.agents)
        response['consensus_strength'] = self._calculate_consensus_strength(agent_inputs)
        
        return response
    
    def _calculate_consensus_strength(self, agent_inputs: Dict[str, Any]) -> float:
        """Calculate strength of consensus among agents"""
        if not agent_inputs:
            return 0.0
        
        directions = [input.get('direction', 'neutral') for input in agent_inputs.values()]
        
        # Count directional consensus
        long_count = directions.count('long')
        short_count = directions.count('short')
        neutral_count = directions.count('neutral')
        
        total = len(directions)
        max_consensus = max(long_count, short_count, neutral_count)
        
        return max_consensus / total

class StrategyDeveloperAgent(BaseLLMAgent):
    """AI agent for strategy development and optimization"""
    
    def __init__(self):
        config = config_manager.get('llm_config.models.strategy_developer_agent', {})
        super().__init__("StrategyDeveloperAgent", config)
    
    async def analyze(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze market for strategy development opportunities"""
        
        prompt = f"""
        Analyze market conditions for strategy development opportunities:
        
        Market Data:
        - Symbol: {market_data.get('symbol', 'BTC/USDT')}
        - Volatility: {market_data.get('volatility', 0):.2%}
        - Trend: {market_data.get('trend', 'neutral')}
        - Volume Profile: {market_data.get('volume_profile', 'normal')}
        
        Historical Performance:
        - Best performing strategy types: {market_data.get('best_strategies', [])}
        - Market regime: {market_data.get('market_regime', 'normal')}
        
        Identify:
        1. Market inefficiencies to exploit
        2. Optimal strategy types for current conditions
        3. Parameter ranges to test
        4. Risk management requirements
        5. Expected performance characteristics
        
        Provide strategy development recommendations.
        """
        
        response = await self.query_llm(prompt, temperature=0.4, max_tokens=4096)
        
        return response
    
    async def generate_strategy_ideas(self, market_analysis: Dict[str, Any], 
                                    count: int = 3) -> List[Dict[str, Any]]:
        """Generate new strategy ideas"""
        
        ideas = []
        
        for i in range(count):
            idea = await self._generate_single_strategy_idea(market_analysis, i)
            ideas.append(idea)
        
        return ideas
    
    async def _generate_single_strategy_idea(self, market_analysis: Dict[str, Any], 
                                           index: int) -> Dict[str, Any]:
        """Generate a single strategy idea"""
        
        # Determine strategy type based on market conditions
        strategy_types = list(StrategyType)
        weights = self._get_strategy_weights(market_analysis)
        
        strategy_type = np.random.choice(strategy_types, p=weights)
        
        # Generate parameters based on strategy type
        parameters = self._generate_strategy_parameters(strategy_type, market_analysis)
        
        return {
            'strategy_type': strategy_type.value,
            'parameters': parameters,
            'confidence': np.random.uniform(0.6, 0.9),
            'rationale': f"Generated strategy based on {market_analysis.get('market_regime', 'normal')} market conditions"
        }
    
    def _get_strategy_weights(self, market_analysis: Dict[str, Any]) -> List[float]:
        """Get strategy type weights based on market conditions"""
        regime = market_analysis.get('market_regime', 'normal')
        
        # Define weights for different market regimes
        weight_map = {
            'trending': [0.1, 0.1, 0.3, 0.3, 0.1, 0.05, 0.025, 0.025],
            'choppy': [0.1, 0.3, 0.1, 0.1, 0.2, 0.1, 0.05, 0.05],
            'volatile': [0.05, 0.1, 0.4, 0.2, 0.15, 0.05, 0.025, 0.025],
            'normal': [0.15, 0.15, 0.2, 0.2, 0.15, 0.05, 0.05, 0.05]
        }
        
        return weight_map.get(regime, [0.15, 0.15, 0.2, 0.2, 0.15, 0.05, 0.05, 0.05])
    
    def _generate_strategy_parameters(self, strategy_type: StrategyType, 
                                    market_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Generate strategy parameters"""
        
        volatility = market_analysis.get('volatility', 0.02)
        symbol = market_analysis.get('symbol', 'BTC/USDT')
        
        base_params = {
            'symbol': symbol,
            'timeframe': '15m',
            'max_position_size': min(0.15, 0.02 / max(volatility, 0.01)),
            'volatility_threshold': volatility * 2
        }
        
        # Strategy-specific parameters
        if strategy_type == StrategyType.BREAKOUT:
            base_params.update({
                'lookback_period': np.random.randint(15, 35),
                'atr_multiplier': np.random.uniform(1.5, 3.0),
                'min_breakout_strength': np.random.uniform(0.001, 0.005)
            })
        
        elif strategy_type == StrategyType.MEAN_REVERSION:
            base_params.update({
                'mean_period': np.random.randint(20, 50),
                'std_multiplier': np.random.uniform(1.5, 2.5),
                'reversion_threshold': np.random.uniform(0.01, 0.03)
            })
        
        elif strategy_type == StrategyType.MOMENTUM:
            base_params.update({
                'momentum_period': np.random.randint(10, 25),
                'momentum_threshold': np.random.uniform(0.02, 0.05),
                'trend_confirmation': np.random.choice([True, False])
            })
        
        return base_params
    
    async def optimize_parameters(self, strategy: BaseStrategy, 
                                current_params: Dict[str, Any]) -> Dict[str, Any]:
        """Optimize strategy parameters using genetic algorithm approach"""
        
        optimized_params = current_params.copy()
        
        # Mutate some parameters
        for param_name, param_value in current_params.items():
            if isinstance(param_value, (int, float)) and np.random.random() < 0.3:
                # Apply mutation
                mutation_strength = 0.1
                if isinstance(param_value, int):
                    mutation = np.random.randint(-2, 3)
                    optimized_params[param_name] = max(1, param_value + mutation)
                else:
                    mutation = np.random.normal(0, param_value * mutation_strength)
                    optimized_params[param_name] = max(0.001, param_value + mutation)
        
        return optimized_params
    
    async def review_strategy_performance(self, strategy: BaseStrategy, 
                                        performance_data: Dict[str, Any]) -> Dict[str, Any]:
        """Review strategy performance and suggest improvements"""
        
        prompt = f"""
        Review strategy performance and suggest improvements:
        
        Strategy: {strategy.strategy_id}
        Type: {strategy.get_strategy_type().value}
        Parameters: {json.dumps(strategy.parameters, indent=2)}
        
        Performance Metrics:
        - Total Return: {performance_data.get('total_return', 0):.2%}
        - Sharpe Ratio: {performance_data.get('sharpe_ratio', 0):.2f}
        - Win Rate: {performance_data.get('win_rate', 0):.2%}
        - Max Drawdown: {performance_data.get('max_drawdown', 0):.2%}
        - Total Trades: {performance_data.get('total_trades', 0)}
        
        Analyze:
        1. Performance strengths and weaknesses
        2. Parameter optimization opportunities
        3. Risk management improvements
        4. Market condition adaptations
        5. Strategy lifecycle assessment
        
        Provide specific recommendations for improvement.
        """
        
        response = await self.query_llm(prompt, temperature=0.3, max_tokens=2048)
        
        return response

class ConsensusEngine:
    """Multi-agent consensus engine"""
    
    def __init__(self):
        self.agents = []
        self.consensus_history = []
        self.logger = get_logger("ConsensusEngine")
        self.decision_agent = DecisionAgent()
    
    def add_agent(self, agent: BaseLLMAgent) -> None:
        """Add AI agent to consensus engine"""
        self.agents.append(agent)
        self.decision_agent.add_agent(agent)
        self.logger.info(f"Added agent: {agent.agent_id}")
    
    async def get_consensus(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """Get consensus decision from all agents"""
        
        if not self.agents:
            raise ValueError("No agents available for consensus")
        
        # Use decision agent to synthesize consensus
        consensus = await self.decision_agent.analyze(market_data)
        
        # Store in history
        self.consensus_history.append({
            'timestamp': datetime.now(),
            'market_data': market_data,
            'consensus': consensus
        })
        
        return consensus
    
    def get_fallback_decision(self) -> Dict[str, Any]:
        """Return fallback decision when agents fail"""
        return {
            'direction': 'neutral',
            'confidence': 0.0,
            'position_size': 0.0,
            'reasoning': ['Agent consensus failed'],
            'should_trade': False,
            'timestamp': datetime.now()
        }

# Initialize consensus engine with all agents
consensus_engine = ConsensusEngine()

# Add all agents to consensus engine
sentiment_agent = SentimentAgent()
technical_agent = TechnicalAgent()
risk_agent = RiskAgent()
correlation_agent = CorrelationAgent()

consensus_engine.add_agent(sentiment_agent)
consensus_engine.add_agent(technical_agent)
consensus_engine.add_agent(risk_agent)
consensus_engine.add_agent(correlation_agent)