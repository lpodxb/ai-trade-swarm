"""
AI Trading Swarm - Setup Script
Alternative to install.sh for Python-based installation
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path
import platform
import psutil

class TradingSwarmSetup:
    """Setup class for AI Trading Swarm"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.venv_path = self.project_root / "trading_env"
        self.requirements_file = self.project_root / "requirements.txt"
        self.config_dir = self.project_root / "config"
        self.data_dir = self.project_root / "data"
        
        # Colors for output
        self.GREEN = '\033[0;32m'
        self.RED = '\033[0;31m'
        self.YELLOW = '\033[1;33m'
        self.BLUE = '\033[0;34m'
        self.NC = '\033[0m'  # No Color
    
    def print_status(self, message):
        """Print status message"""
        print(f"{self.GREEN}[INFO]{self.NC} {message}")
    
    def print_warning(self, message):
        """Print warning message"""
        print(f"{self.YELLOW}[WARNING]{self.NC} {message}")
    
    def print_error(self, message):
        """Print error message"""
        print(f"{self.RED}[ERROR]{self.NC} {message}")
    
    def print_header(self, message):
        """Print header message"""
        print(f"\n{self.BLUE}={self.NC}" * 60)
        print(f"{self.BLUE}{message}{self.NC}")
        print(f"{self.BLUE}={self.NC}" * 60)
    
    def check_system_requirements(self):
        """Check system requirements"""
        self.print_header("Checking System Requirements")
        
        # Check Python version
        python_version = platform.python_version()
        self.print_status(f"Python version: {python_version}")
        
        if sys.version_info < (3, 8):
            self.print_error("Python 3.8 or higher is required")
            return False
        
        # Check RAM
        total_ram = psutil.virtual_memory().total / (1024**3)  # GB
        self.print_status(f"Total RAM: {total_ram:.1f} GB")
        
        if total_ram < 16:
            self.print_warning("System has less than 16GB RAM. Performance may be limited.")
        
        # Check disk space
        disk_space = shutil.disk_usage(self.project_root).free / (1024**3)  # GB
        self.print_status(f"Available disk space: {disk_space:.1f} GB")
        
        if disk_space < 50:
            self.print_warning("Less than 50GB available. Some models may not be downloaded.")
        
        # Check for NVIDIA GPU
        try:
            result = subprocess.run(['nvidia-smi'], capture_output=True, text=True)
            if result.returncode == 0:
                self.print_status("NVIDIA GPU detected:")
                gpu_info = result.stdout.split('\n')[8]  # Usually contains GPU info
                self.print_status(f"  {gpu_info.strip()}")
                return True
            else:
                self.print_warning("No NVIDIA GPU detected. CPU-only mode will be used.")
                return True
        except FileNotFoundError:
            self.print_warning("nvidia-smi not found. Assuming CPU-only mode.")
            return True
    
    def create_directories(self):
        """Create necessary directories"""
        self.print_header("Creating Project Structure")
        
        directories = [
            self.config_dir,
            self.data_dir,
            self.data_dir / "backtests",
            self.data_dir / "models",
            self.data_dir / "logs",
            self.data_dir / "reports",
            self.project_root / "logs",
            self.project_root / "models"
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            self.print_status(f"Created directory: {directory}")
    
    def create_virtual_environment(self):
        """Create Python virtual environment"""
        self.print_header("Creating Virtual Environment")
        
        if self.venv_path.exists():
            self.print_warning("Virtual environment already exists")
            return True
        
        try:
            subprocess.run([sys.executable, '-m', 'venv', str(self.venv_path)], 
                         check=True, capture_output=True)
            self.print_status("Virtual environment created successfully")
            return True
        except subprocess.CalledProcessError as e:
            self.print_error(f"Failed to create virtual environment: {e}")
            return False
    
    def install_dependencies(self):
        """Install Python dependencies"""
        self.print_header("Installing Python Dependencies")
        
        # Activate virtual environment
        if platform.system() == "Windows":
            pip_path = self.venv_path / "Scripts" / "pip"
            python_path = self.venv_path / "Scripts" / "python"
        else:
            pip_path = self.venv_path / "bin" / "pip"
            python_path = self.venv_path / "bin" / "python"
        
        if not pip_path.exists():
            self.print_error("Virtual environment not found properly")
            return False
        
        # Upgrade pip
        try:
            subprocess.run([str(pip_path), 'install', '--upgrade', 'pip', 'setuptools', 'wheel'], 
                         check=True, capture_output=True)
            self.print_status("Upgraded pip, setuptools, and wheel")
        except subprocess.CalledProcessError as e:
            self.print_error(f"Failed to upgrade pip: {e}")
            return False
        
        # Install PyTorch
        self.print_status("Installing PyTorch...")
        
        if self.check_nvidia_gpu():
            pytorch_cmd = [str(pip_path), 'install', 'torch', 'torchvision', 'torchaudio', 
                          '--index-url', 'https://download.pytorch.org/whl/cu118']
        else:
            pytorch_cmd = [str(pip_path), 'install', 'torch', 'torchvision', 'torchaudio', 
                          '--index-url', 'https://download.pytorch.org/whl/cpu']
        
        try:
            subprocess.run(pytorch_cmd, check=True, capture_output=True)
            self.print_status("PyTorch installed successfully")
        except subprocess.CalledProcessError as e:
            self.print_error(f"Failed to install PyTorch: {e}")
            return False
        
        # Install other dependencies
        self.print_status("Installing other dependencies...")
        
        # Core dependencies
        core_deps = [
            'numpy', 'pandas', 'scipy', 'matplotlib', 'seaborn', 'plotly',
            'scikit-learn', 'aiohttp', 'asyncpg', 'redis', 'websockets',
            'sqlalchemy', 'alembic', 'python-dotenv', 'pyyaml', 'schedule',
            'psutil', 'PySide6', 'dash', 'transformers', 'openai'
        ]
        
        for dep in core_deps:
            try:
                subprocess.run([str(pip_path), 'install', dep], check=True, capture_output=True)
                self.print_status(f"Installed {dep}")
            except subprocess.CalledProcessError as e:
                self.print_warning(f"Failed to install {dep}: {e}")
        
        # Install trading packages
        trading_deps = ['ccxt', 'yfinance', 'ta-lib', 'backtrader']
        
        for dep in trading_deps:
            try:
                subprocess.run([str(pip_path), 'install', dep], check=True, capture_output=True)
                self.print_status(f"Installed {dep}")
            except subprocess.CalledProcessError as e:
                self.print_warning(f"Failed to install {dep}: {e}")
        
        return True
    
    def check_nvidia_gpu(self):
        """Check if NVIDIA GPU is available"""
        try:
            result = subprocess.run(['nvidia-smi'], capture_output=True, text=True)
            return result.returncode == 0
        except FileNotFoundError:
            return False
    
    def install_ollama(self):
        """Install Ollama"""
        self.print_header("Installing Ollama")
        
        # Check if Ollama is already installed
        try:
            result = subprocess.run(['which', 'ollama'], capture_output=True, text=True)
            if result.returncode == 0:
                self.print_status("Ollama already installed")
                return True
        except:
            pass
        
        # Install Ollama
        try:
            if platform.system() == "Linux" or platform.system() == "Darwin":
                subprocess.run(['curl', '-fsSL', 'https://ollama.ai/install.sh'], 
                             check=True, stdout=subprocess.PIPE)
                subprocess.run(['sh'], input=subprocess.PIPE, check=True)
            else:
                self.print_warning("Please install Ollama manually on Windows")
                return True
            
            self.print_status("Ollama installed successfully")
            return True
        except subprocess.CalledProcessError as e:
            self.print_error(f"Failed to install Ollama: {e}")
            return False
    
    def download_models(self):
        """Download LLM models"""
        self.print_header("Downloading LLM Models")
        
        # Check if Ollama is running
        try:
            result = subprocess.run(['curl', '-s', 'http://localhost:11434'], 
                                  capture_output=True, text=True)
            if result.returncode != 0:
                self.print_warning("Ollama service not running. Starting it...")
                subprocess.run(['sudo', 'systemctl', 'start', 'ollama'], check=True)
        except:
            self.print_warning("Cannot check Ollama service status")
        
        # Download models based on available space
        available_space = shutil.disk_usage(self.project_root).free / (1024**3)
        
        models_to_download = []
        
        # Always download smaller models
        models_to_download.extend([
            ('phi4:latest', 5),
            ('qwen2.5:14b-instruct-q5_K_M', 10)
        ])
        
        # Download larger models if space available
        if available_space > 50:
            models_to_download.append(('qwen2.5:32b-instruct', 20))
        
        if available_space > 100:
            models_to_download.extend([
                ('mixtral:8x7b-instruct-v0.1-q4_K_M', 30),
                ('llama3.1:70b-instruct-q4_K_M', 45)
            ])
        
        for model, size_gb in models_to_download:
            if available_space > size_gb:
                self.print_status(f"Downloading {model} ({size_gb}GB)...")
                try:
                    subprocess.run(['ollama', 'pull', model], check=True)
                    self.print_status(f"Downloaded {model}")
                except subprocess.CalledProcessError as e:
                    self.print_warning(f"Failed to download {model}: {e}")
                
                # Update available space
                available_space = shutil.disk_usage(self.project_root).free / (1024**3)
            else:
                self.print_warning(f"Skipping {model} (insufficient space)")
    
    def create_config_files(self):
        """Create configuration files"""
        self.print_header("Creating Configuration Files")
        
        # Create .env file
        env_file = self.project_root / ".env"
        if not env_file.exists():
            env_content = """# AI Trading Swarm Environment Variables
TRADING_MODE=paper
LOG_LEVEL=INFO
DATABASE_URL=sqlite:///data/trading_swarm.db
OLLAMA_BASE_URL=http://localhost:11434
REDIS_URL=redis://localhost:6379
"""
            with open(env_file, 'w') as f:
                f.write(env_content)
            self.print_status("Created .env file")
        
        # Create main.py if it doesn't exist
        main_py = self.project_root / "main.py"
        if not main_py.exists():
            main_content = '''#!/usr/bin/env python3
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
        
        print("\\nAI Trading Swarm is running!")
        print("Dashboard: http://localhost:8080")
        print("Press Ctrl+C to stop")
        
        # Keep running
        try:
            while True:
                await asyncio.sleep(60)
        except KeyboardInterrupt:
            print("\\nShutting down AI Trading Swarm...")
            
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
'''
            with open(main_py, 'w') as f:
                f.write(main_content)
            self.print_status("Created main.py")
    
    def create_startup_script(self):
        """Create startup script"""
        self.print_header("Creating Startup Script")
        
        if platform.system() == "Windows":
            # Windows batch file
            startup_script = self.project_root / "start_trading_swarm.bat"
            content = '''@echo off
echo Starting AI Trading Swarm...
call trading_env\\Scripts\\activate
start python main.py
ping -n 5 127.0.0.1 > nul
start python dashboard\\app.py
echo AI Trading Swarm started. Dashboard available at http://localhost:8080
pause
'''
        else:
            # Unix shell script
            startup_script = self.project_root / "start_trading_swarm.sh"
            content = '''#!/bin/bash
echo "Starting AI Trading Swarm..."
source trading_env/bin/activate
python main.py &
sleep 5
python dashboard/app.py &
echo "AI Trading Swarm started. Dashboard available at http://localhost:8080"
'''
        
        with open(startup_script, 'w') as f:
            f.write(content)
        
        if platform.system() != "Windows":
            os.chmod(startup_script, 0o755)
        
        self.print_status(f"Created startup script: {startup_script}")
    
    def run(self):
        """Run the setup process"""
        self.print_header("AI Trading Swarm Setup")
        
        # Check requirements
        if not self.check_system_requirements():
            return False
        
        # Create directories
        self.create_directories()
        
        # Create virtual environment
        if not self.create_virtual_environment():
            return False
        
        # Install dependencies
        if not self.install_dependencies():
            return False
        
        # Install Ollama
        if not self.install_ollama():
            self.print_warning("Ollama installation failed. Please install manually.")
        
        # Download models
        self.download_models()
        
        # Create config files
        self.create_config_files()
        
        # Create startup script
        self.create_startup_script()
        
        # Final instructions
        self.print_header("Setup Complete!")
        print("\nTo start the AI Trading Swarm:")
        print("1. Activate virtual environment:")
        if platform.system() == "Windows":
            print("   trading_env\\Scripts\\activate")
            print("2. Run: python main.py")
        else:
            print("   source trading_env/bin/activate")
            print("2. Run: python main.py")
            print("   OR: ./start_trading_swarm.sh")
        print("3. Dashboard will be available at: http://localhost:8080")
        print("\nImportant:")
        print("- Add your exchange API keys to config/system_config.yaml")
        print("- Review and adjust trading parameters")
        print("- Start with paper trading mode")
        print("- Ensure Ollama service is running")
        
        return True

if __name__ == "__main__":
    setup = TradingSwarmSetup()
    success = setup.run()
    
    if success:
        print("\n✅ AI Trading Swarm setup completed successfully!")
    else:
        print("\n❌ AI Trading Swarm setup failed!")
        sys.exit(1)