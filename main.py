#!/usr/bin/env python3
"""
AI Trading Swarm - Main Application Entry Point
===============================================

This is the main entry point for the AI Trading Swarm system.
It initializes all components and starts the trading system.

Usage:
    python main.py [--mode MODE] [--config CONFIG]

Arguments:
    --mode MODE     Trading mode: paper, live, backtest (default: paper)
    --config CONFIG Configuration file path (default: config/system_config.yaml)
"""

import asyncio
import sys
import argparse
import signal
from pathlib import Path
import traceback

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from core.config_manager import config_manager
from core.logging_system import get_logger
from lab.orchestrator import lab_orchestrator
from orchestration.multi_pair_manager import multi_pair_manager
from dashboard.app import dashboard

logger = get_logger("Main")

class TradingSwarm:
    """Main AI Trading Swarm application class"""
    
    def __init__(self, mode: str = "paper", config_path: str = None):
        self.mode = mode
        self.config_path = config_path
        self.running = False
        self.tasks = []
        
        # Load configuration
        if config_path:
            config_manager.load_config()
        
        # Set trading mode
        config_manager.set('trading_mode', mode)
        
        logger.info(f"AI Trading Swarm initialized in {mode} mode")
    
    async def start(self):
        """Start the trading system"""
        
        print("AI Trading Swarm - Starting...")
        print("=" * 60)
        
        try:
            # Start multi-pair manager
            print("Starting multi-pair manager...")
            await multi_pair_manager.start()
            
            # Start lab orchestrator
            print("Starting lab orchestrator...")
            await lab_orchestrator.start()
            
            # Start dashboard (in separate task)
            print("Starting dashboard...")
            dashboard_task = asyncio.create_task(
                asyncio.to_thread(dashboard.run, host='0.0.0.0', port=8080, debug=False)
            )
            self.tasks.append(dashboard_task)
            
            self.running = True
            
            print("✓ Multi-pair manager started")
            print("✓ Lab orchestrator started")
            print("✓ Dashboard started")
            print("✓ All systems operational")
            
            print("\nAI Trading Swarm is running!")
            print(f"Mode: {self.mode.upper()}")
            print("Dashboard: http://localhost:8080")
            print("Press Ctrl+C to stop")
            
            # Keep running
            try:
                while self.running:
                    await asyncio.sleep(60)
                    
                    # Log status every minute
                    if self.running:
                        logger.info("System running normally")
                        
            except KeyboardInterrupt:
                print("\nShutdown signal received...")
                
        except Exception as e:
            logger.error(f"Fatal error during startup: {e}")
            print(f"Fatal error: {e}")
            traceback.print_exc()
            raise
        
        finally:
            await self.stop()
    
    async def stop(self):
        """Stop the trading system"""
        
        print("Shutting down AI Trading Swarm...")
        self.running = False
        
        try:
            # Stop multi-pair manager
            print("Stopping multi-pair manager...")
            await multi_pair_manager.stop()
            
            # Stop lab orchestrator
            print("Stopping lab orchestrator...")
            await lab_orchestrator.stop()
            
            # Cancel dashboard task
            print("Stopping dashboard...")
            for task in self.tasks:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
            
            print("AI Trading Swarm stopped.")
            
        except Exception as e:
            logger.error(f"Error during shutdown: {e}")
            print(f"Error during shutdown: {e}")

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    print(f"\nReceived signal {signum}")
    sys.exit(0)

def main():
    """Main function"""
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="AI Trading Swarm")
    parser.add_argument(
        "--mode",
        type=str,
        choices=["paper", "live", "backtest"],
        default="paper",
        help="Trading mode (default: paper)"
    )
    parser.add_argument(
        "--config",
        type=str,
        help="Configuration file path"
    )
    parser.add_argument(
        "--no-dashboard",
        action="store_true",
        help="Run without dashboard"
    )
    
    args = parser.parse_args()
    
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Create and run trading swarm
    swarm = TradingSwarm(mode=args.mode, config_path=args.config)
    
    try:
        asyncio.run(swarm.start())
    except KeyboardInterrupt:
        print("\nShutdown complete.")
    except Exception as e:
        print(f"Fatal error: {e}")
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()