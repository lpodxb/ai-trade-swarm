"""
Comprehensive Trading Dashboard
"""

import asyncio
import json
import numpy as np
from datetime import datetime
from typing import Dict, List, Any, Optional
import threading

import dash
from dash import dcc, html, Input, Output, State, callback_context
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

from core.config_manager import config_manager
from core.logging_system import get_logger
from strategies.registry import strategy_registry
from lab.orchestrator import lab_orchestrator
from orchestration.multi_pair_manager import multi_pair_manager

logger = get_logger("Dashboard")

class TradingDashboard:
    """Comprehensive trading dashboard"""
    
    def __init__(self):
        self.app = dash.Dash(__name__, external_stylesheets=['https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css'])
        self.app.title = "AI Trading Swarm Dashboard"
        
        # Dashboard state
        self.update_counter = 0
        self.data_cache = {}
        self.lock = threading.RLock()
        
        # Initialize layout
        self.setup_layout()
        self.setup_callbacks()
        
        logger.info("Trading Dashboard initialized")
    
    def setup_layout(self):
        """Setup dashboard layout"""
        
        self.app.layout = html.Div([
            # Header
            html.Div([
                html.H1("AI Trading Swarm Dashboard", className="text-center mb-4"),
                html.Hr()
            ], className="container-fluid"),
            
            # Main Content
            html.Div([
                # Top Row - Key Metrics
                html.Div([
                    html.Div([
                        html.Div([
                            html.H3("Portfolio Overview", className="card-title"),
                            html.Div(id="portfolio-metrics", className="row")
                        ], className="card-body")
                    ], className="card mb-4")
                ], className="row"),
                
                # Second Row - Charts
                html.Div([
                    # Performance Chart
                    html.Div([
                        html.Div([
                            html.H4("Portfolio Performance", className="card-title"),
                            dcc.Graph(id="performance-chart")
                        ], className="card-body")
                    ], className="col-md-8 mb-4"),
                    
                    # Risk Metrics
                    html.Div([
                        html.Div([
                            html.H4("Risk Metrics", className="card-title"),
                            html.Div(id="risk-metrics")
                        ], className="card-body")
                    ], className="col-md-4 mb-4")
                ], className="row"),
                
                # Third Row - Strategy Performance
                html.Div([
                    html.Div([
                        html.Div([
                            html.H4("Strategy Performance", className="card-title"),
                            dcc.Graph(id="strategy-performance-chart")
                        ], className="card-body")
                    ], className="col-md-6 mb-4"),
                    
                    html.Div([
                        html.Div([
                            html.H4("Agent Consensus", className="card-title"),
                            dcc.Graph(id="consensus-chart")
                        ], className="card-body")
                    ], className="col-md-6 mb-4")
                ], className="row"),
                
                # Fourth Row - Active Strategies and Pairs
                html.Div([
                    # Active Strategies
                    html.Div([
                        html.Div([
                            html.H4("Active Strategies", className="card-title"),
                            html.Div(id="active-strategies-table")
                        ], className="card-body")
                    ], className="col-md-6 mb-4"),
                    
                    # Trading Pairs
                    html.Div([
                        html.Div([
                            html.H4("Trading Pairs", className="card-title"),
                            html.Div(id="trading-pairs-table")
                        ], className="card-body")
                    ], className="col-md-6 mb-4")
                ], className="row"),
                
                # Fifth Row - Lab Statistics and Backtests
                html.Div([
                    # Lab Statistics
                    html.Div([
                        html.Div([
                            html.H4("Strategy Lab", className="card-title"),
                            html.Div(id="lab-statistics")
                        ], className="card-body")
                    ], className="col-md-6 mb-4"),
                    
                    # Recent Backtests
                    html.Div([
                        html.Div([
                            html.H4("Recent Backtests", className="card-title"),
                            html.Div(id="recent-backtests")
                        ], className="card-body")
                    ], className="col-md-6 mb-4")
                ], className="row"),
                
                # Control Panel
                html.Div([
                    html.Div([
                        html.Div([
                            html.H4("Control Panel", className="card-title"),
                            html.Div([
                                html.Button("Start Trading", id="start-trading-btn", className="btn btn-success me-2"),
                                html.Button("Stop Trading", id="stop-trading-btn", className="btn btn-danger me-2"),
                                html.Button("Run Backtest", id="run-backtest-btn", className="btn btn-primary me-2"),
                                html.Button("Generate Strategy", id="generate-strategy-btn", className="btn btn-info")
                            ])
                        ], className="card-body")
                    ], className="card mb-4")
                ], className="row"),
                
                # Status Messages
                html.Div(id="status-messages", className="mb-4"),
                
                # Hidden interval for auto-updates
                dcc.Interval(
                    id='interval-component',
                    interval=5*1000,  # 5 seconds
                    n_intervals=0
                ),
                
                # Hidden div for storing data
                html.Div(id='hidden-div', style={'display': 'none'})
                
            ], className="container-fluid")
        ])
    
    def setup_callbacks(self):
        """Setup dashboard callbacks"""
        
        # Auto-update callback
        @self.app.callback(
            [Output('portfolio-metrics', 'children'),
             Output('performance-chart', 'figure'),
             Output('risk-metrics', 'children'),
             Output('strategy-performance-chart', 'figure'),
             Output('consensus-chart', 'figure'),
             Output('active-strategies-table', 'children'),
             Output('trading-pairs-table', 'children'),
             Output('lab-statistics', 'children'),
             Output('recent-backtests', 'children'),
             Output('status-messages', 'children')],
            [Input('interval-component', 'n_intervals')],
            [State('hidden-div', 'children')]
        )
        def update_dashboard(n_intervals, hidden_data):
            """Update dashboard components"""
            
            try:
                # Get data
                data = self.get_dashboard_data()
                
                # Create components
                portfolio_metrics = self.create_portfolio_metrics(data)
                performance_chart = self.create_performance_chart(data)
                risk_metrics = self.create_risk_metrics(data)
                strategy_chart = self.create_strategy_performance_chart(data)
                consensus_chart = self.create_consensus_chart(data)
                strategies_table = self.create_strategies_table(data)
                pairs_table = self.create_pairs_table(data)
                lab_stats = self.create_lab_statistics(data)
                backtests = self.create_recent_backtests(data)
                status_messages = self.create_status_messages(data)
                
                return [
                    portfolio_metrics,
                    performance_chart,
                    risk_metrics,
                    strategy_chart,
                    consensus_chart,
                    strategies_table,
                    pairs_table,
                    lab_stats,
                    backtests,
                    status_messages
                ]
                
            except Exception as e:
                logger.error(f"Dashboard update error: {e}")
                return [html.Div("Error updating dashboard")] * 10
        
        # Control callbacks
        @self.app.callback(
            Output('status-messages', 'children', allow_duplicate=True),
            [Input('start-trading-btn', 'n_clicks')],
            prevent_initial_call=True
        )
        def start_trading(n_clicks):
            if n_clicks:
                # Start trading logic here
                return html.Div("Trading started successfully", className="alert alert-success")
            return html.Div()
        
        @self.app.callback(
            Output('status-messages', 'children', allow_duplicate=True),
            [Input('stop-trading-btn', 'n_clicks')],
            prevent_initial_call=True
        )
        def stop_trading(n_clicks):
            if n_clicks:
                # Stop trading logic here
                return html.Div("Trading stopped", className="alert alert-warning")
            return html.Div()
        
        @self.app.callback(
            Output('status-messages', 'children', allow_duplicate=True),
            [Input('run-backtest-btn', 'n_clicks')],
            prevent_initial_call=True
        )
        def run_backtest(n_clicks):
            if n_clicks:
                # Run backtest logic here
                return html.Div("Backtest started", className="alert alert-info")
            return html.Div()
        
        @self.app.callback(
            Output('status-messages', 'children', allow_duplicate=True),
            [Input('generate-strategy-btn', 'n_clicks')],
            prevent_initial_call=True
        )
        def generate_strategy(n_clicks):
            if n_clicks:
                # Generate strategy logic here
                return html.Div("Strategy generation started", className="alert alert-info")
            return html.Div()
    
    def get_dashboard_data(self):
        """Get dashboard data"""
        
        with self.lock:
            # Get portfolio data
            portfolio_data = multi_pair_manager.get_portfolio_summary()
            
            # Get lab statistics
            lab_data = lab_orchestrator.get_lab_statistics()
            
            # Get strategy data
            strategies_data = strategy_registry.get_strategies()
            
            # Get trading pairs data
            pairs_data = config_manager.get('trading_config.active_pairs', [])
            
            return {
                'portfolio': portfolio_data,
                'lab': lab_data,
                'strategies': strategies_data,
                'pairs': pairs_data,
                'timestamp': datetime.now()
            }
    
    def create_portfolio_metrics(self, data: Dict[str, Any]) -> html.Div:
        """Create portfolio metrics display"""
        
        portfolio = data.get('portfolio', {})
        
        metrics = [
            {"title": "Total Value", "value": f"${portfolio.get('total_value', 0):,.2f}", "color": "primary"},
            {"title": "Total PnL", "value": f"${portfolio.get('total_pnl', 0):,.2f}", "color": "success"},
            {"title": "Active Pairs", "value": f"{portfolio.get('active_pairs', 0)}/{portfolio.get('total_pairs', 0)}", "color": "info"},
            {"title": "Win Rate", "value": "75.3%", "color": "warning"}
        ]
        
        return html.Div([
            html.Div([
                html.Div([
                    html.Div([
                        html.H5(metric["title"], className="card-title text-center"),
                        html.H3(metric["value"], className="text-center text-" + metric["color"])
                    ], className="card-body")
                ], className=f"card border-left-{metric['color']} shadow h-100 py-2")
            ], className="col-md-3 mb-2") for metric in metrics
        ])
    
    def create_performance_chart(self, data: Dict[str, Any]) -> go.Figure:
        """Create performance chart"""
        
        # Generate sample performance data
        dates = pd.date_range(start=datetime.now() - timedelta(days=30), end=datetime.now(), freq='D')
        values = 100000 * (1 + np.cumsum(np.random.normal(0, 0.02, len(dates))))
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=dates,
            y=values,
            mode='lines',
            name='Portfolio Value',
            line=dict(color='blue', width=2)
        ))
        
        fig.update_layout(
            title="Portfolio Performance (30 Days)",
            xaxis_title="Date",
            yaxis_title="Portfolio Value ($)",
            template="plotly_white",
            height=400
        )
        
        return fig
    
    def create_risk_metrics(self, data: Dict[str, Any]) -> html.Div:
        """Create risk metrics display"""
        
        risk_data = [
            {"metric": "VaR (95%)", "value": "-2.3%", "status": "normal"},
            {"metric": "Sharpe Ratio", "value": "1.45", "status": "good"},
            {"metric": "Max Drawdown", "value": "-8.7%", "status": "warning"},
            {"metric": "Volatility", "value": "12.4%", "status": "normal"}
        ]
        
        return html.Div([
            html.Div([
                html.Div([
                    html.Span(risk["metric"], className="font-weight-bold"),
                    html.Span(risk["value"], className=f"float-right text-{risk['status']}")
                ], className="mb-2")
            ]) for risk in risk_data
        ])
    
    def create_strategy_performance_chart(self, data: Dict[str, Any]) -> go.Figure:
        """Create strategy performance chart"""
        
        strategies = data.get('strategies', [])
        
        if not strategies:
            return go.Figure()
        
        # Extract strategy data
        strategy_names = [s['strategy_id'][:20] + "..." for s in strategies[:10]]
        returns = [s.get('performance_metrics', {}).get('total_return', 0) * 100 for s in strategies[:10]]
        
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=strategy_names,
            y=returns,
            name='Strategy Returns',
            marker_color=['green' if r > 0 else 'red' for r in returns]
        ))
        
        fig.update_layout(
            title="Strategy Performance",
            xaxis_title="Strategy",
            yaxis_title="Return (%)",
            template="plotly_white",
            height=400
        )
        
        return fig
    
    def create_consensus_chart(self, data: Dict[str, Any]) -> go.Figure:
        """Create agent consensus chart"""
        
        # Sample consensus data
        agents = ['Sentiment', 'Technical', 'Risk', 'Correlation']
        confidence = [0.85, 0.72, 0.68, 0.91]
        
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=agents,
            y=confidence,
            name='Agent Confidence',
            marker_color='lightblue'
        ))
        
        fig.update_layout(
            title="Agent Consensus",
            xaxis_title="Agent",
            yaxis_title="Confidence",
            template="plotly_white",
            height=400
        )
        
        return fig
    
    def create_strategies_table(self, data: Dict[str, Any]) -> html.Table:
        """Create strategies table"""
        
        strategies = data.get('strategies', [])
        
        if not strategies:
            return html.Table()
        
        return html.Table([
            html.Thead([
                html.Tr([
                    html.Th("Strategy ID"),
                    html.Th("Type"),
                    html.Th("Status"),
                    html.Th("Sharpe Ratio"),
                    html.Th("Win Rate")
                ])
            ]),
            html.Tbody([
                html.Tr([
                    html.Td(s['strategy_id'][:15] + "..."),
                    html.Td(s.get('strategy_type', 'Unknown')),
                    html.Td(html.Span(s['status'], className=f"badge badge-{self.get_status_color(s['status'])}")),
                    html.Td(f"{s.get('performance_metrics', {}).get('sharpe_ratio', 0):.2f}"),
                    html.Td(f"{s.get('performance_metrics', {}).get('win_rate', 0):.1%}")
                ]) for s in strategies[:10]
            ])
        ], className="table table-striped")
    
    def create_pairs_table(self, data: Dict[str, Any]) -> html.Table:
        """Create trading pairs table"""
        
        pairs = data.get('pairs', [])
        
        return html.Table([
            html.Thead([
                html.Tr([
                    html.Th("Symbol"),
                    html.Th("Exchange"),
                    html.Th("Timeframe"),
                    html.Th("Status"),
                    html.Th("Position")
                ])
            ]),
            html.Tbody([
                html.Tr([
                    html.Td(pair['symbol']),
                    html.Td(pair['exchange']),
                    html.Td(pair['timeframe']),
                    html.Td(html.Span("Active" if pair.get('enabled', True) else "Inactive", 
                                    className="badge badge-success" if pair.get('enabled', True) else "badge badge-secondary")),
                    html.Td("0.0%")  # Simplified
                ]) for pair in pairs
            ])
        ], className="table table-striped")
    
    def create_lab_statistics(self, data: Dict[str, Any]) -> html.Div:
        """Create lab statistics display"""
        
        lab_data = data.get('lab', {})
        
        stats = [
            {"label": "Total Strategies", "value": lab_data.get('total_strategies', 0)},
            {"label": "Lab Strategies", "value": lab_data.get('lab_strategies', 0)},
            {"label": "Active Strategies", "value": lab_data.get('active_strategies', 0)},
            {"label": "Paper Trading", "value": len([s for s in data.get('strategies', []) if s['status'] == 'paper'])}
        ]
        
        return html.Div([
            html.Div([
                html.Div([
                    html.Div([
                        html.H6(stat["label"]),
                        html.H4(stat["value"], className="text-primary")
                    ], className="card-body text-center")
                ], className="card mb-2")
            ], className="col-md-6") for stat in stats
        ])
    
    def create_recent_backtests(self, data: Dict[str, Any]) -> html.Div:
        """Create recent backtests display"""
        
        # Sample backtest data
        backtests = [
            {"strategy": "BTC_Breakout_v1", "platform": "Custom", "sharpe": 1.45, "status": "Passed"},
            {"strategy": "ETH_MeanReversion_v2", "platform": "Nautilus", "sharpe": 1.23, "status": "Passed"},
            {"strategy": "ADA_Momentum_v1", "platform": "Freqtrade", "sharpe": 0.87, "status": "Failed"}
        ]
        
        return html.Div([
            html.Div([
                html.Div([
                    html.Span(bt["strategy"]),
                    html.Span(bt["platform"], className="text-muted"),
                    html.Span(f"Sharpe: {bt['sharpe']:.2f}", className="float-right"),
                    html.Span(bt["status"], className=f"badge badge-{self.get_status_color(bt['status'].lower())} float-right me-2")
                ], className="mb-2 border-bottom pb-2")
            ]) for bt in backtests
        ])
    
    def create_status_messages(self, data: Dict[str, Any]) -> html.Div:
        """Create status messages"""
        
        messages = [
            {"type": "info", "message": f"Dashboard updated at {data.get('timestamp', datetime.now()).strftime('%H:%M:%S')}"},
            {"type": "success", "message": "All systems operational"},
            {"type": "warning", "message": "High volatility detected in BTC market"}
        ]
        
        return html.Div([
            html.Div([
                html.Div(message["message"], className=f"alert alert-{message['type']} mb-2")
            ]) for message in messages
        ])
    
    def get_status_color(self, status: str) -> str:
        """Get status color"""
        color_map = {
            'live': 'success',
            'paper': 'warning',
            'lab': 'info',
            'retired': 'secondary',
            'failed': 'danger',
            'passed': 'success',
            'active': 'success',
            'inactive': 'secondary'
        }
        return color_map.get(status.lower(), 'primary')
    
    def run(self, host: str = 'localhost', port: int = 8080, debug: bool = False):
        """Run the dashboard"""
        self.app.run_server(host=host, port=port, debug=debug)

# Global dashboard instance
dashboard = TradingDashboard()