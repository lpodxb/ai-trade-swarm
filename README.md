# AI Trading Swarm - Complete Trading System

## Overview

AI Trading Swarm is a comprehensive, AI-powered cryptocurrency trading system that combines multiple LLM agents, advanced strategy development, and sophisticated risk management to create a fully autonomous trading platform.

![System Architecture](docs/architecture.png)

## Features

### 🤖 AI-Powered Decision Making
- **Multi-Agent System**: 5 specialized LLM agents for sentiment, technical, risk, correlation, and decision analysis
- **Consensus Engine**: Intelligent weighting and arbitration between agent opinions
- **Strategy Development**: AI-powered strategy generation and optimization

### 📊 Advanced Strategy Lab
- **Strategy Registry**: Centralized management of trading strategies
- **Multi-Platform Backtesting**: Support for Nautilus Trader, Freqtrade, and custom engines
- **Strategy Lifecycle**: Automated promotion from lab → paper → live trading
- **Performance Validation**: Comprehensive metrics and risk assessment

### 🎯 Multi-Pair Trading
- **Portfolio Management**: Sophisticated multi-asset portfolio orchestration
- **Risk Management**: Dynamic position sizing and correlation-based risk adjustment
- **Real-time Monitoring**: Live performance tracking across all trading pairs

### 📈 Comprehensive Dashboard
- **Real-time Visualization**: Interactive charts and performance metrics
- **Strategy Monitoring**: Live tracking of all active strategies
- **Risk Metrics**: VaR, Sharpe ratio, drawdown analysis
- **Agent Consensus**: Visual representation of AI agent decisions

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    AI Trading Swarm                         │
├─────────────────────────────────────────────────────────────┤
│  Dashboard Layer     │  Strategy Lab      │  Trading Core   │
│  ┌─────────────┐     │  ┌──────────────┐  │  ┌────────────┐ │
│  │   Web UI    │     │  │ Orchestrator │  │  │   Agents   │ │
│  │  Charts     │     │  │  Registry    │  │  │ Consensus  │ │
│  │  Metrics    │     │  │  Backtests   │  │  │   Risk     │ │
│  └─────────────┘     │  └──────────────┘  │  └────────────┘ │
├─────────────────────────────────────────────────────────────┤
│  Infrastructure Layer                                       │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │   Ollama    │  │   Redis     │  │     PostgreSQL      │ │
│  │   LLM's     │  │   Cache     │  │     Database        │ │
│  └─────────────┘  └─────────────┘  └─────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

## Installation

### Quick Start

```bash
# Clone the repository
git clone https://github.com/yourusername/ai-trading-swarm.git
cd ai-trading-swarm

# Run installation script
chmod +x install.sh
./install.sh
```

### Manual Installation

```bash
# Create virtual environment
python3 -m venv trading_env
source trading_env/bin/activate  # On Windows: trading_env\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install PyTorch (choose appropriate version)
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Download LLM models
ollama pull phi4:latest
ollama pull qwen2.5:32b-instruct
ollama pull llama3.1:70b-instruct-q4_K_M
```

### Alternative Python Setup

```bash
# Run Python setup script
python setup.py
```

## Configuration

### System Configuration

Edit `config/system_config.yaml` to customize:

```yaml
# Hardware settings
hardware:
  gpu:
    model: "RTX 5070 Ti"
    vram: 16384
    optimizations:
      memory_fraction: 0.85
      allow_growth: true

# LLM Configuration
llm_config:
  models:
    sentiment_agent:
      model_name: "llama3.1:70b-instruct-q4_K_M"
      temperature: 0.1
      max_tokens: 2048

# Trading Configuration
trading_config:
  max_position_size: 0.1
  max_daily_loss: 0.05
  exchanges:
    binance:
      enabled: true
      api_key: "YOUR_API_KEY"
      secret: "YOUR_SECRET"

# Active Trading Pairs
active_pairs:
  - symbol: "BTC/USDT"
    timeframe: "15m"
    exchange: "binance"
    strategies: ["breakout", "momentum"]
```

### Environment Variables

Create `.env` file:

```bash
# Trading mode: paper, live, backtest
TRADING_MODE=paper

# Logging level
LOG_LEVEL=INFO

# Database connection
DATABASE_URL=sqlite:///data/trading_swarm.db

# Ollama configuration
OLLAMA_BASE_URL=http://localhost:11434
```

## Usage

### Starting the System

```bash
# Activate virtual environment
source trading_env/bin/activate

# Start the trading system
python main.py

# Or use startup script
./start_trading_swarm.sh
```

### Dashboard Access

Once running, access the dashboard at:
**http://localhost:8080**

### System Services

```bash
# Install as system service
sudo systemctl enable ai-trading-swarm
sudo systemctl start ai-trading-swarm

# Check status
sudo systemctl status ai-trading-swarm
```

## Strategy Development

### Creating a New Strategy

```python
from strategies.base import BaseStrategy, StrategyType, StrategyParameters, MarketData, Signal

class MyStrategy(BaseStrategy):
    def get_required_parameters(self):
        return [
            StrategyParameters(
                name="lookback_period",
                type="int",
                default=20,
                min_value=5,
                max_value=100
            )
        ]
    
    def get_strategy_type(self):
        return StrategyType.TREND_FOLLOWING
    
    def generate_signals(self, market_data):
        # Your strategy logic here
        signals = []
        # ... implementation
        return signals
```

### Strategy Registration

```python
from strategies.base import StrategyFactory
from strategies.my_strategy import MyStrategy

# Register the strategy
StrategyFactory.register(MyStrategy)
```

### AI Strategy Generation

```python
from lab.orchestrator import lab_orchestrator

# Generate new strategies based on market analysis
new_strategies = await lab_orchestrator.generate_new_strategies(
    market_analysis={
        'volatility': 0.02,
        'trend': 'bullish',
        'market_regime': 'trending'
    },
    count=3
)
```

## Backtesting

### Running Backtests

```python
from backtesting.engine import backtest_manager
from strategies.registry import strategy_registry

# Get strategy
strategy = strategy_registry.get_strategy("my_strategy_id")

# Run backtest
results = await backtest_manager.run_strategy_backtest(
    strategy=strategy,
    symbol="BTC/USDT",
    timeframe="15m",
    days=365
)

# Compare across platforms
comparison = await backtest_manager.compare_platforms(
    strategy=strategy,
    symbol="BTC/USDT",
    timeframe="15m"
)
```

### Backtest Results

```python
# Access results
for platform, result in results.items():
    print(f"Platform: {platform}")
    print(f"Total Return: {result.total_return:.2%}")
    print(f"Sharpe Ratio: {result.sharpe_ratio:.2f}")
    print(f"Max Drawdown: {result.max_drawdown:.2%}")
    print(f"Win Rate: {result.win_rate:.1%}")
```

## Risk Management

### Position Sizing

The system uses sophisticated position sizing based on:
- Kelly Criterion
- Volatility adjustment
- Portfolio correlation
- Risk limits

### Risk Metrics

- **Value at Risk (VaR)**: 95% confidence level
- **Sharpe Ratio**: Risk-adjusted returns
- **Maximum Drawdown**: Peak-to-trough decline
- **Correlation Risk**: Portfolio diversification

## AI Agents

### Agent Types

1. **SentimentAgent**: Market sentiment analysis
2. **TechnicalAgent**: Technical indicator analysis
3. **RiskAgent**: Risk assessment and management
4. **CorrelationAgent**: Market correlation analysis
5. **DecisionAgent**: Final consensus decision making
6. **StrategyDeveloperAgent**: Strategy generation and optimization

### Consensus Mechanism

```python
from agents.llm_agents import consensus_engine

# Get AI consensus
consensus = await consensus_engine.get_consensus(market_data)

# Access decision
direction = consensus['direction']  # 'long', 'short', 'neutral'
confidence = consensus['confidence']  # 0.0 to 1.0
reasoning = consensus['reasoning']    # List of reasons
```

## Multi-Pair Trading

### Adding Trading Pairs

```python
from orchestration.multi_pair_manager import multi_pair_manager, MarketPairConfig

# Add new trading pair
new_pair = MarketPairConfig(
    symbol="ETH/USDT",
    exchange="binance",
    timeframe="1h",
    enabled=True,
    max_position_size=0.1,
    strategies=["momentum", "mean_reversion"]
)

await multi_pair_manager.add_pair(new_pair)
```

### Portfolio Management

```python
# Get portfolio summary
portfolio = multi_pair_manager.get_portfolio_summary()

print(f"Total Value: ${portfolio['total_value']:,.2f}")
print(f"Total PnL: ${portfolio['total_pnl']:,.2f}")
print(f"Active Pairs: {portfolio['active_pairs']}")
```

## Monitoring and Alerts

### Dashboard Features

- **Real-time Performance**: Live P&L and metrics
- **Strategy Monitoring**: Individual strategy performance
- **Risk Dashboard**: VaR, drawdown, and risk metrics
- **Agent Consensus**: Visual representation of AI decisions
- **Trade History**: Complete transaction log

### Logging

```python
from core.logging_system import get_logger

logger = get_logger("MyComponent")

logger.info("Information message")
logger.warning("Warning message")
logger.error("Error message")
logger.debug("Debug message")
```

## Performance Optimization

### GPU Utilization

The system automatically optimizes GPU usage:
- **Model Loading**: Intelligent GPU memory management
- **Batch Processing**: Optimal batch sizes for inference
- **Memory Fraction**: Configurable GPU memory allocation

### CPU Optimization

- **Multi-processing**: Leverage multiple CPU cores
- **Async Operations**: Non-blocking I/O operations
- **Caching**: Intelligent data caching strategies

## Troubleshooting

### Common Issues

1. **Ollama Connection Failed**
   ```bash
   # Check Ollama service
   sudo systemctl status ollama
   
   # Start Ollama
   sudo systemctl start ollama
   ```

2. **GPU Memory Issues**
   ```python
   # Reduce GPU memory fraction
   config_manager.set('llm_config.gpu_optimization.gpu_memory_fraction', 0.6)
   ```

3. **Strategy Validation Failed**
   ```python
   # Adjust validation criteria
   config_manager.set('backtest_config.validation_criteria.min_sharpe_ratio', 0.3)
   ```

### Debug Mode

```bash
# Enable debug logging
export LOG_LEVEL=DEBUG
python main.py
```

## Security Considerations

### API Key Management

- Store API keys in environment variables
- Use encrypted configuration files
- Implement key rotation
- Monitor API usage

### Risk Controls

- **Position Limits**: Maximum position sizes
- **Loss Limits**: Daily loss limits
- **Emergency Stop**: Immediate trading halt
- **Audit Trail**: Complete transaction logging

## Contributing

1. Fork the repository
2. Create a feature branch
3. Implement your changes
4. Add tests
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Disclaimer

**Important**: This is a sophisticated trading system that involves significant financial risk. Always:

- Start with paper trading
- Understand the risks involved
- Never trade with money you can't afford to lose
- Monitor the system closely
- Keep backups of all configurations

## Support

For support and questions:
- Create an issue in the repository
- Check the documentation
- Review the troubleshooting section

---

**Happy Trading! 🚀**

*Built with ❤️ for the trading community*