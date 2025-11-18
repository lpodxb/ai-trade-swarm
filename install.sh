#!/bin/bash
# AI Trading Swarm Installation Script
# Optimized for: Intel Ultra 9 285K, RTX 5070 Ti, 64GB RAM, Ubuntu 22.04 WSL

set -e

echo "=================================================="
echo "AI Trading Swarm Installation"
echo "=================================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running as root
if [ "$EUID" -eq 0 ]; then 
    print_error "Please don't run this script as root"
    exit 1
fi

# Check system requirements
print_status "Checking system requirements..."

# Check RAM
TOTAL_RAM=$(free -g | awk 'NR==2{printf "%.0f", $2}')
if [ $TOTAL_RAM -lt 16 ]; then
    print_warning "System has less than 16GB RAM. The system may not perform optimally."
fi

# Check for GPU
if command -v nvidia-smi &> /dev/null; then
    print_status "NVIDIA GPU detected:"
    nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
else
    print_warning "No NVIDIA GPU detected. CPU-only mode will be used."
fi

# Update system
print_status "Updating system packages..."
sudo apt update && sudo apt upgrade -y

# Install system dependencies
print_status "Installing system dependencies..."
sudo apt install -y \
    build-essential \
    cmake \
    git \
    wget \
    curl \
    python3-dev \
    python3-pip \
    python3-venv \
    libssl-dev \
    libffi-dev \
    libxml2-dev \
    libxslt1-dev \
    libjpeg-dev \
    libfreetype6-dev \
    libpng-dev \
    libblas-dev \
    liblapack-dev \
    gfortran \
    rustc \
    cargo \
    unzip \
    htop \
    screen \
    tmux

# Install additional trading dependencies
print_status "Installing trading system dependencies..."
sudo apt install -y \
    libta-lib0 \
    libta-lib-dev \
    ta-lib \
    sqlite3 \
    postgresql-client \
    redis-tools

# Install CUDA Toolkit for WSL if NVIDIA GPU detected
if command -v nvidia-smi &> /dev/null; then
    print_status "Installing CUDA Toolkit..."
    
    # Check if CUDA is already installed
    if ! command -v nvcc &> /dev/null; then
        wget https://developer.download.nvidia.com/compute/cuda/repos/wsl-ubuntu/x86_64/cuda-wsl-ubuntu.pin
        sudo mv cuda-wsl-ubuntu.pin /etc/apt/preferences.d/cuda-repository-pin-600
        
        # Download and install CUDA
        CUDA_VERSION="12.4"
        wget https://developer.download.nvidia.com/compute/cuda/${CUDA_VERSION}.0/local_installers/cuda-repo-wsl-ubuntu-${CUDA_VERSION//./-}-local_${CUDA_VERSION}.0-1_amd64.deb
        sudo dpkg -i cuda-repo-wsl-ubuntu-${CUDA_VERSION//./-}-local_${CUDA_VERSION}.0-1_amd64.deb
        sudo cp /var/cuda-repo-wsl-ubuntu-${CUDA_VERSION//./-}-local/cuda-*-keyring.gpg /usr/share/keyrings/
        sudo apt-get update
        sudo apt-get -y install cuda-toolkit-${CUDA_VERSION//./-}
        
        # Set CUDA environment
        echo 'export PATH=/usr/local/cuda/bin:$PATH' >> ~/.bashrc
        echo 'export LD_LIBRARY_PATH=/usr/local/cuda/lib64:$LD_LIBRARY_PATH' >> ~/.bashrc
        
        print_status "CUDA Toolkit installed successfully"
    else
        print_status "CUDA Toolkit already installed"
    fi
else
    print_status "Skipping CUDA installation (no NVIDIA GPU)"
fi

# Create Python virtual environment
print_status "Creating Python virtual environment..."
python3 -m venv trading_env
source trading_env/bin/activate

# Upgrade pip
print_status "Upgrading pip and setuptools..."
pip install --upgrade pip setuptools wheel

# Install PyTorch with CUDA support
print_status "Installing PyTorch with CUDA support..."
if command -v nvidia-smi &> /dev/null; then
    pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
else
    pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
fi

# Install scientific packages
print_status "Installing scientific packages..."
pip install numpy pandas scipy matplotlib seaborn plotly scikit-learn

# Install async and web packages
print_status "Installing async and web packages..."
pip install aiohttp asyncpg redis websockets

# Install database packages
print_status "Installing database packages..."
pip install sqlalchemy alembic psycopg2-binary

# Install trading packages
print_status "Installing trading packages..."
pip install ccxt ta-lib yfinance

# Install backtesting platforms
print_status "Installing backtesting platforms..."
pip install backtrader

# Install Nautilus Trader (requires manual installation for latest version)
print_status "Installing Nautilus Trader..."
pip install nautilus-trader || print_warning "Nautilus Trader installation failed. Please install manually."

# Install Freqtrade (requires manual installation)
print_status "Installing Freqtrade..."
pip install freqtrade || print_warning "Freqtrade installation failed. Please install manually."

# Install LLM and AI packages
print_status "Installing LLM and AI packages..."
pip install transformers openai

# Install GUI and visualization packages
print_status "Installing GUI packages..."
pip install PySide6 dash plotly

# Install additional dependencies
print_status "Installing additional dependencies..."
pip install python-dotenv pyyaml schedule psutil black flake8 mypy pytest pytest-asyncio

# Install Ollama for LLM support
print_status "Installing Ollama..."
if ! command -v ollama &> /dev/null; then
    curl -fsSL https://ollama.ai/install.sh | sh
else
    print_status "Ollama already installed"
fi

# Create project structure
print_status "Creating project structure..."
mkdir -p ai_trading_swarm/{agents,infrastructure,workers,widgets,backtesting,utils}
mkdir -p ai_trading_swarm/backtesting/{nautilus,freqtrade,comparison}
mkdir -p ai_trading_swarm/{data,configs,logs,reports,models}

# Create data directories
mkdir -p data/{backtests,models,logs,reports}
chmod 755 data

# Download LLM models (this will take time)
print_status "Downloading LLM models..."
print_warning "This may take a significant amount of time and disk space"

# Check available disk space
AVAILABLE_SPACE=$(df -BG . | awk 'NR==2 {print $4}' | sed 's/G//')
if [ $AVAILABLE_SPACE -lt 100 ]; then
    print_warning "Less than 100GB available. Some models may not be downloaded."
fi

# Download models based on available space
if command -v ollama &> /dev/null; then
    # Start Ollama service
    sudo systemctl start ollama || print_warning "Could not start Ollama service"
    
    # Download smaller models first
    print_status "Downloading Phi4 model..."
    ollama pull phi4:latest || print_warning "Failed to download phi4"
    
    print_status "Downloading Qwen2.5 14B model..."
    ollama pull qwen2.5:14b-instruct-q5_K_M || print_warning "Failed to download qwen2.5:14b"
    
    # Check if we have enough space for larger models
    AVAILABLE_SPACE=$(df -BG . | awk 'NR==2 {print $4}' | sed 's/G//')
    if [ $AVAILABLE_SPACE -gt 50 ]; then
        print_status "Downloading Qwen2.5 32B model..."
        ollama pull qwen2.5:32b-instruct || print_warning "Failed to download qwen2.5:32b"
    fi
    
    if [ $AVAILABLE_SPACE -gt 100 ]; then
        print_status "Downloading Mixtral model..."
        ollama pull mixtral:8x7b-instruct-v0.1-q4_K_M || print_warning "Failed to download mixtral"
        
        print_status "Downloading Llama 3.1 70B model..."
        ollama pull llama3.1:70b-instruct-q4_K_M || print_warning "Failed to download llama3.1:70b"
    fi
else
    print_error "Ollama not found. Please install Ollama manually."
fi

# Set up environment variables
print_status "Setting up environment variables..."
cat > .env << EOF
# AI Trading Swarm Environment Variables
TRADING_MODE=paper
LOG_LEVEL=INFO
DATABASE_URL=sqlite:///data/trading_swarm.db
OLLAMA_BASE_URL=http://localhost:11434
REDIS_URL=redis://localhost:6379
EOF

# Create systemd service files
print_status "Creating systemd service files..."
sudo tee /etc/systemd/system/ai-trading-swarm.service > /dev/null <<EOF
[Unit]
Description=AI Trading Swarm
After=network.target redis.service ollama.service

[Service]
Type=simple
User=$USER
WorkingDirectory=$PWD
Environment=PATH=$PWD/trading_env/bin
ExecStart=$PWD/trading_env/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

sudo tee /etc/systemd/system/ai-trading-dashboard.service > /dev/null <<EOF
[Unit]
Description=AI Trading Dashboard
After=network.target ai-trading-swarm.service

[Service]
Type=simple
User=$USER
WorkingDirectory=$PWD
Environment=PATH=$PWD/trading_env/bin
ExecStart=$PWD/trading_env/bin/python dashboard/app.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Reload systemd
sudo systemctl daemon-reload

# Create startup script
print_status "Creating startup script..."
cat > start_trading_swarm.sh << 'EOF'
#!/bin/bash
echo "Starting AI Trading Swarm..."
source trading_env/bin/activate
python main.py &
sleep 5
python dashboard/app.py &
echo "AI Trading Swarm started. Dashboard available at http://localhost:8080"
EOF

chmod +x start_trading_swarm.sh

# Create main.py if it doesn't exist
if [ ! -f main.py ]; then
    print_status "Creating main.py..."
    cat > main.py << 'EOF'
#!/usr/bin/env python3
"""
AI Trading Swarm - Main Application
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from core.config_manager import config_manager
from core.logging_system import get_logger
from lab.orchestrator import lab_orchestrator
from orchestration.multi_pair_manager import multi_pair_manager

logger = get_logger("Main")

async def main():
    """Main application entry point"""
    
    print("AI Trading Swarm - Starting...")
    print("=" * 60)
    
    try:
        # Initialize components
        logger.info("Initializing AI Trading Swarm...")
        
        # Start multi-pair manager
        await multi_pair_manager.start()
        
        # Start lab orchestrator
        await lab_orchestrator.start()
        
        print("✓ Multi-pair manager started")
        print("✓ Lab orchestrator started")
        print("✓ All systems operational")
        
        print("\nAI Trading Swarm is running!")
        print("Dashboard: http://localhost:8080")
        print("Press Ctrl+C to stop")
        
        # Keep running
        try:
            while True:
                await asyncio.sleep(60)
        except KeyboardInterrupt:
            print("\nShutting down AI Trading Swarm...")
            
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        print(f"Fatal error: {e}")
        
    finally:
        # Cleanup
        await multi_pair_manager.stop()
        await lab_orchestrator.stop()
        print("AI Trading Swarm stopped.")

if __name__ == "__main__":
    asyncio.run(main())
EOF
fi

# Create requirements.txt for reference
print_status "Creating requirements file..."
pip freeze > requirements_installed.txt

# Final instructions
print_status "Installation completed!"
echo ""
echo "To start the AI Trading Swarm:"
echo "1. Activate virtual environment: source trading_env/bin/activate"
echo "2. Run: python main.py"
echo "3. Dashboard will be available at: http://localhost:8080"
echo ""
echo "Alternative startup: ./start_trading_swarm.sh"
echo ""
echo "System services (optional):"
echo "- Start: sudo systemctl start ai-trading-swarm ai-trading-dashboard"
echo "- Enable: sudo systemctl enable ai-trading-swarm ai-trading-dashboard"
echo ""
echo "Configuration files:"
echo "- Main config: config/system_config.yaml"
echo "- Environment: .env"
echo ""
echo "Important notes:"
echo "- Ensure Ollama service is running: sudo systemctl start ollama"
echo "- Some large models may still be downloading"
echo "- Add your exchange API keys to config/system_config.yaml"
echo "- Review and adjust trading parameters before live trading"
echo ""
print_status "Happy trading! 🚀"