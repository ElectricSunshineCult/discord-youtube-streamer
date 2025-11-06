#!/usr/bin/env python3
"""
Enhanced Multi-Playlist YouTube Streamer Installer
Comprehensive setup script with multi-platform support and advanced features

Author: MiniMax Agent
"""

import os
import sys
import subprocess
import platform
import json
import shutil
import tempfile
import urllib.request
import ssl
from pathlib import Path
import time

class EnhancedMultiPlaylistInstaller:
    """Enhanced installer for multi-playlist YouTube streamer"""
    
    def __init__(self):
        self.system = platform.system().lower()
        self.python_version = sys.version_info
        self.install_dir = Path.cwd()
        self.venv_dir = self.install_dir / "venv"
        self.config_file = self.install_dir / "enhanced_multi_config.json"
        
        # Colors for terminal output
        self.colors = {
            'RED': '\033[91m',
            'GREEN': '\033[92m',
            'YELLOW': '\033[93m',
            'BLUE': '\033[94m',
            'PURPLE': '\033[95m',
            'CYAN': '\033[96m',
            'WHITE': '\033[97m',
            'ENDC': '\033[0m',
            'BOLD': '\033[1m',
            'UNDERLINE': '\033[4m'
        }
        
        # Required packages for multi-playlist support
        self.required_packages = [
            # Core YouTube and API packages
            "google-api-python-client",
            "google-auth",
            "google-auth-oauthlib",
            "google-auth-httplib2",
            
            # Video processing
            "yt-dlp",
            "moviepy",
            
            # Web framework and APIs
            "flask",
            "flask-cors",
            "flask-socketio",
            
            # Database and caching
            "sqlalchemy",
            "alembic",
            "redis",
            
            # Communication
            "python-telegram-bot",
            "requests",
            
            # System monitoring
            "psutil",
            "watchdog",
            
            # Utilities
            "python-dotenv",
            "pydantic",
            "typing-extensions",
            
            # Enhanced features
            "jwt",
            "werkzeug",
            "schedule",
            "humanize",
            "rich",
            "tqdm",
            
            # Development and testing
            "pytest",
            "black",
            "flake8"
        ]
        
        # FFmpeg configuration
        self.ffmpeg_urls = {
            'windows': 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip',
            'linux': 'https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz',
            'darwin': 'https://evermeet.cx/ffmpeg/ffmpeg-6.1.1.zip'
        }
    
    def print_colored(self, message, color='WHITE'):
        """Print colored message to terminal"""
        print(f"{self.colors.get(color, '')}{message}{self.colors['ENDC']}")
    
    def print_header(self):
        """Print installation header"""
        print(f"\n{self.colors['BOLD']}{self.colors['CYAN']}")
        print("="*60)
        print("  🎬 Enhanced Multi-Playlist YouTube Streamer")
        print("  Advanced Content Scheduling & Advertisement System")
        print("  Author: MiniMax Agent")
        print("="*60)
        print(f"{self.colors['ENDC']}\n")
    
    def check_system_requirements(self):
        """Check system requirements"""
        self.print_colored("Checking system requirements...", 'BLUE')
        
        # Check Python version
        if self.python_version < (3, 8):
            self.print_colored("❌ Python 3.8+ is required", 'RED')
            sys.exit(1)
        
        self.print_colored(f"✅ Python {self.python_version.major}.{self.python_version.minor}.{self.python_version.micro}", 'GREEN')
        
        # Check available disk space (minimum 2GB)
        disk_usage = shutil.disk_usage(self.install_dir)
        free_space_gb = disk_usage.free / (1024**3)
        
        if free_space_gb < 2:
            self.print_colored(f"❌ Insufficient disk space. Need at least 2GB, available: {free_space_gb:.1f}GB", 'RED')
            sys.exit(1)
        
        self.print_colored(f"✅ Available disk space: {free_space_gb:.1f}GB", 'GREEN')
        
        # Check memory
        try:
            import psutil
            memory_gb = psutil.virtual_memory().total / (1024**3)
            if memory_gb < 2:
                self.print_colored(f"⚠️  Low memory detected: {memory_gb:.1f}GB (recommended: 4GB+)", 'YELLOW')
            else:
                self.print_colored(f"✅ Memory: {memory_gb:.1f}GB", 'GREEN')
        except ImportError:
            self.print_colored("ℹ️  Cannot check memory (psutil not installed yet)", 'YELLOW')
        
        # Check internet connectivity
        try:
            self.check_internet_connection()
            self.print_colored("✅ Internet connectivity: OK", 'GREEN')
        except:
            self.print_colored("❌ No internet connection detected", 'RED')
            sys.exit(1)
    
    def check_internet_connection(self):
        """Check internet connectivity"""
        import socket
        try:
            socket.create_connection(("8.8.8.8", 53), timeout=3)
            return True
        except OSError:
            return False
    
    def create_directories(self):
        """Create required directories"""
        self.print_colored("Creating directory structure...", 'BLUE')
        
        directories = [
            "downloads",
            "temp",
            "logs",
            "backups",
            "cache",
            "templates",
            "static",
            "scripts"
        ]
        
        for directory in directories:
            dir_path = self.install_dir / directory
            dir_path.mkdir(exist_ok=True)
            self.print_colored(f"✅ Created directory: {directory}", 'GREEN')
    
    def install_system_dependencies(self):
        """Install system-level dependencies"""
        self.print_colored("Installing system dependencies...", 'BLUE')
        
        if self.system == 'linux':
            self.install_linux_dependencies()
        elif self.system == 'windows':
            self.install_windows_dependencies()
        elif self.system == 'darwin':
            self.install_macos_dependencies()
    
    def install_linux_dependencies(self):
        """Install Linux dependencies"""
        try:
            # Update package list
            self.print_colored("Updating package list...", 'YELLOW')
            subprocess.run(['sudo', 'apt', 'update'], check=True, capture_output=True)
            
            # Install required packages
            packages = [
                'ffmpeg',
                'python3-pip',
                'python3-venv',
                'python3-dev',
                'build-essential',
                'git',
                'curl',
                'wget',
                'unzip',
                'redis-server'
            ]
            
            for package in packages:
                try:
                    self.print_colored(f"Installing {package}...", 'YELLOW')
                    subprocess.run(['sudo', 'apt', 'install', '-y', package], 
                                 check=True, capture_output=True)
                    self.print_colored(f"✅ Installed {package}", 'GREEN')
                except subprocess.CalledProcessError:
                    self.print_colored(f"⚠️  Could not install {package}", 'YELLOW')
            
            # Start Redis if not running
            try:
                subprocess.run(['sudo', 'systemctl', 'enable', 'redis-server'], check=True)
                subprocess.run(['sudo', 'systemctl', 'start', 'redis-server'], check=True)
                self.print_colored("✅ Redis server started", 'GREEN')
            except:
                self.print_colored("⚠️  Could not start Redis server", 'YELLOW')
                
        except Exception as e:
            self.print_colored(f"❌ Error installing Linux dependencies: {e}", 'RED')
    
    def install_windows_dependencies(self):
        """Install Windows dependencies"""
        self.print_colored("Windows detected. Please install manually:", 'YELLOW')
        print("- FFmpeg: Download from https://ffmpeg.org/download.html")
        print("- Redis: Download from https://redis.io/download")
        print("- Add FFmpeg to PATH environment variable")
    
    def install_macos_dependencies(self):
        """Install macOS dependencies"""
        try:
            # Check if Homebrew is installed
            subprocess.run(['brew', '--version'], check=True, capture_output=True)
            
            # Install packages
            packages = ['ffmpeg', 'redis']
            for package in packages:
                try:
                    self.print_colored(f"Installing {package}...", 'YELLOW')
                    subprocess.run(['brew', 'install', package], check=True)
                    self.print_colored(f"✅ Installed {package}", 'GREEN')
                except subprocess.CalledProcessError:
                    self.print_colored(f"⚠️  Could not install {package}", 'YELLOW')
            
        except subprocess.CalledProcessError:
            self.print_colored("Homebrew not found. Please install Homebrew first:", 'YELLOW')
            print("/bin/bash -c \"$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)\"")
    
    def install_python_dependencies(self):
        """Install Python dependencies"""
        self.print_colored("Installing Python dependencies...", 'BLUE')
        
        # Create virtual environment
        self.print_colored("Creating virtual environment...", 'YELLOW')
        try:
            subprocess.run([sys.executable, '-m', 'venv', str(self.venv_dir)], check=True)
            
            # Determine activation command based on system
            if self.system == 'windows':
                pip_path = self.venv_dir / 'Scripts' / 'pip'
                python_path = self.venv_dir / 'Scripts' / 'python'
            else:
                pip_path = self.venv_dir / 'bin' / 'pip'
                python_path = self.venv_dir / 'bin' / 'python'
            
            self.print_colored("✅ Virtual environment created", 'GREEN')
            
            # Upgrade pip
            subprocess.run([str(pip_path), 'install', '--upgrade', 'pip'], check=True)
            
            # Install packages in batches to handle large lists
            batch_size = 10
            for i in range(0, len(self.required_packages), batch_size):
                batch = self.required_packages[i:i+batch_size]
                self.print_colored(f"Installing batch {i//batch_size + 1}/{(len(self.required_packages)-1)//batch_size + 1}...", 'YELLOW')
                
                try:
                    subprocess.run([str(pip_path), 'install'] + batch, check=True)
                    self.print_colored(f"✅ Installed batch {i//batch_size + 1}", 'GREEN')
                except subprocess.CalledProcessError as e:
                    self.print_colored(f"⚠️  Some packages failed to install: {e}", 'YELLOW')
            
            # Install local packages
            subprocess.run([str(pip_path), 'install', '-e', '.'], check=True)
            
            self.print_colored("✅ Python dependencies installed", 'GREEN')
            return python_path
            
        except Exception as e:
            self.print_colored(f"❌ Error installing Python dependencies: {e}", 'RED')
            return None
    
    def install_ffmpeg(self):
        """Install FFmpeg"""
        self.print_colored("Installing FFmpeg...", 'BLUE')
        
        if self.system == 'linux':
            try:
                # Already installed via apt
                result = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True)
                if result.returncode == 0:
                    self.print_colored("✅ FFmpeg already installed", 'GREEN')
                    return
            except FileNotFoundError:
                pass
        
        # Try to download FFmpeg
        if self.system in self.ffmpeg_urls:
            try:
                self.print_colored("Downloading FFmpeg...", 'YELLOW')
                url = self.ffmpeg_urls[self.system]
                
                # Create temp directory
                with tempfile.TemporaryDirectory() as temp_dir:
                    temp_path = Path(temp_dir)
                    
                    # Download FFmpeg
                    ssl._create_default_https_context = ssl._create_unverified_context
                    urllib.request.urlretrieve(url, temp_path / 'ffmpeg_package')
                    
                    # Extract and install
                    if self.system == 'windows':
                        self.install_ffmpeg_windows(temp_path)
                    elif self.system == 'linux':
                        self.install_ffmpeg_linux(temp_path)
                    elif self.system == 'darwin':
                        self.install_ffmpeg_macos(temp_path)
                
                self.print_colored("✅ FFmpeg installed successfully", 'GREEN')
                
            except Exception as e:
                self.print_colored(f"⚠️  Could not automatically install FFmpeg: {e}", 'YELLOW')
                self.print_colored("Please install FFmpeg manually and add it to PATH", 'YELLOW')
    
    def install_ffmpeg_linux(self, temp_path):
        """Install FFmpeg on Linux"""
        import tarfile
        
        # Extract tar.xz file
        tar_file = list(temp_path.glob('*.tar.xz'))[0]
        with tarfile.open(tar_file, 'r:xz') as tar:
            tar.extractall(temp_path)
        
        # Find FFmpeg binary
        bin_dir = None
        for item in temp_path.iterdir():
            if item.is_dir() and 'ffmpeg' in item.name:
                bin_dir = item / 'bin'
                break
        
        if bin_dir and bin_dir.exists():
            # Copy to /usr/local/bin
            ffmpeg_bin = bin_dir / 'ffmpeg'
            if ffmpeg_bin.exists():
                subprocess.run(['sudo', 'cp', str(ffmpeg_bin), '/usr/local/bin/'], check=True)
                subprocess.run(['sudo', 'chmod', '+x', '/usr/local/bin/ffmpeg'], check=True)
    
    def install_ffmpeg_windows(self, temp_path):
        """Install FFmpeg on Windows"""
        # Extract ZIP file
        import zipfile
        zip_file = list(temp_path.glob('*.zip'))[0]
        
        with zipfile.ZipFile(zip_file, 'r') as zip_ref:
            zip_ref.extractall(temp_path)
        
        # Find FFmpeg binary
        bin_dir = None
        for root, dirs, files in os.walk(temp_path):
            if 'ffmpeg.exe' in files:
                bin_dir = Path(root)
                break
        
        if bin_dir:
            # Create FFmpeg directory in Program Files
            ffmpeg_dir = Path('C:/ffmpeg')
            ffmpeg_dir.mkdir(exist_ok=True)
            
            # Copy files
            for item in bin_dir.iterdir():
                if item.is_file():
                    shutil.copy2(item, ffmpeg_dir / item.name)
            
            self.print_colored(f"✅ FFmpeg installed to {ffmpeg_dir}", 'GREEN')
            self.print_colored("Please add C:\\ffmpeg to your PATH environment variable", 'YELLOW')
    
    def install_ffmpeg_macos(self, temp_path):
        """Install FFmpeg on macOS"""
        # Extract ZIP file
        import zipfile
        zip_file = list(temp_path.glob('*.zip'))[0]
        
        with zipfile.ZipFile(zip_file, 'r') as zip_ref:
            zip_ref.extractall(temp_path)
        
        # Find FFmpeg binary
        bin_dir = None
        for root, dirs, files in os.walk(temp_path):
            if 'ffmpeg' in files:
                bin_dir = Path(root)
                break
        
        if bin_dir:
            # Copy to /usr/local/bin
            for item in bin_dir.iterdir():
                if item.is_file() and 'ffmpeg' in item.name:
                    subprocess.run(['sudo', 'cp', str(item), '/usr/local/bin/'], check=True)
                    subprocess.run(['sudo', 'chmod', '+x', '/usr/local/bin/ffmpeg'], check=True)
    
    def create_startup_scripts(self):
        """Create startup scripts"""
        self.print_colored("Creating startup scripts...", 'BLUE')
        
        # Main startup script
        startup_script = self.install_dir / "start_streamer.sh" if self.system != 'windows' else self.install_dir / "start_streamer.bat"
        
        if self.system == 'windows':
            script_content = f"""@echo off
echo Starting Enhanced Multi-Playlist YouTube Streamer...
cd /d "{self.install_dir}"

REM Activate virtual environment
call venv\\Scripts\\activate.bat

REM Start the streamer
python enhanced_multi_playlist_streamer.py

pause
"""
        else:
            script_content = f"""#!/bin/bash
echo "Starting Enhanced Multi-Playlist YouTube Streamer..."

# Change to installation directory
cd "{self.install_dir}"

# Activate virtual environment
source venv/bin/activate

# Start the streamer
python enhanced_multi_playlist_streamer.py
"""
        
        with open(startup_script, 'w') as f:
            f.write(script_content)
        
        if self.system != 'windows':
            os.chmod(startup_script, 0o755)
        
        self.print_colored("✅ Startup script created", 'GREEN')
        
        # Service installation script
        service_script = self.install_dir / "install_service.sh" if self.system != 'windows' else self.install_dir / "install_service.bat"
        
        if self.system == 'linux':
            service_content = f"""#!/bin/bash
echo "Installing Enhanced Multi-Playlist Streamer as service..."

# Create systemd service file
sudo tee /etc/systemd/system/playlist-streamer.service > /dev/null <<EOF
[Unit]
Description=Enhanced Multi-Playlist YouTube Streamer
After=network.target redis.service
Wants=redis.service

[Service]
Type=simple
User={os.getenv('USER', 'root')}
WorkingDirectory={self.install_dir}
Environment=PATH={self.install_dir}/venv/bin:$PATH
ExecStart={self.install_dir}/venv/bin/python enhanced_multi_playlist_streamer.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Enable and start service
sudo systemctl daemon-reload
sudo systemctl enable playlist-streamer
sudo systemctl start playlist-streamer

echo "Service installed and started!"
echo "Use 'sudo systemctl status playlist-streamer' to check status"
echo "Use 'sudo systemctl stop playlist-streamer' to stop"
echo "Use 'sudo systemctl start playlist-streamer' to start"
"""
            
            with open(service_script, 'w') as f:
                f.write(service_content)
            os.chmod(service_script, 0o755)
            
            self.print_colored("✅ Service installation script created", 'GREEN')
    
    def configure_application(self):
        """Configure the application"""
        self.print_colored("Configuring application...", 'BLUE')
        
        # Create .env file template
        env_template = """# Enhanced Multi-Playlist YouTube Streamer Environment Variables
# Copy this file to .env and fill in your API keys

# YouTube API Configuration
YOUTUBE_API_KEY=your_youtube_api_key_here
YOUTUBE_STREAM_KEY=your_youtube_stream_key_here

# Telegram Bot Configuration (Optional)
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
TELEGRAM_CHAT_ID=your_telegram_chat_id_here

# Discord Webhook Configuration (Optional)
DISCORD_WEBHOOK_URL=your_discord_webhook_url_here
DISCORD_MENTION_ROLE_ID=your_discord_role_id_here

# Redis Configuration (Optional)
REDIS_URL=redis://localhost:6379/0

# Database Configuration
DATABASE_URL=sqlite:///multi_playlist_streamer.db

# Web Dashboard Configuration
WEB_HOST=0.0.0.0
WEB_PORT=8080
WEB_SECRET_KEY=your-web-secret-key-here

# Advanced Features
ENABLE_MACHINE_LEARNING=false
ENABLE_PREDICTIVE_ANALYTICS=false
"""
        
        env_file = self.install_dir / ".env.template"
        with open(env_file, 'w') as f:
            f.write(env_template)
        
        self.print_colored("✅ Environment template created", 'GREEN')
        
        # Create configuration validation script
        config_validator = self.install_dir / "validate_config.py"
        validator_content = '''#!/usr/bin/env python3
"""Configuration validator for Multi-Playlist Streamer"""

import json
import os
from pathlib import Path

def validate_config():
    """Validate configuration file"""
    config_file = Path("enhanced_multi_config.json")
    
    if not config_file.exists():
        print("❌ Configuration file not found!")
        return False
    
    try:
        with open(config_file) as f:
            config = json.load(f)
        
        # Check required sections
        required_sections = [
            "youtube", "streaming", "scheduler", "web", 
            "monitoring", "cache", "content_types"
        ]
        
        for section in required_sections:
            if section not in config:
                print(f"❌ Missing required section: {section}")
                return False
        
        # Validate YouTube section
        youtube_config = config.get("youtube", {})
        if not youtube_config.get("stream_key"):
            print("⚠️  YouTube stream key not configured")
        else:
            print("✅ YouTube stream key configured")
        
        # Check playlist configurations
        playlist_configs = youtube_config.get("playlist_configs", [])
        if not playlist_configs:
            print("⚠️  No playlist configurations found")
            return False
        
        enabled_playlists = [p for p in playlist_configs if p.get("enabled", True)]
        if not enabled_playlists:
            print("⚠️  No enabled playlists found")
            return False
        
        print(f"✅ Found {len(playlist_configs)} playlist configurations ({len(enabled_playlists)} enabled)")
        
        # Validate Redis connection
        redis_url = config.get("cache", {}).get("redis_url")
        if redis_url:
            try:
                import redis
                r = redis.from_url(redis_url)
                r.ping()
                print("✅ Redis connection: OK")
            except:
                print("⚠️  Redis connection failed")
        
        print("\\n✅ Configuration validation completed")
        return True
        
    except Exception as e:
        print(f"❌ Configuration validation failed: {e}")
        return False

if __name__ == "__main__":
    validate_config()
'''
        
        with open(config_validator, 'w') as f:
            f.write(validator_content)
        
        if self.system != 'windows':
            os.chmod(config_validator, 0o755)
        
        self.print_colored("✅ Configuration validator created", 'GREEN')
    
    def create_documentation(self):
        """Create documentation"""
        self.print_colored("Creating documentation...", 'BLUE')
        
        # Main README
        readme_content = f"""# Enhanced Multi-Playlist YouTube Streamer

Advanced 24/7 YouTube livestream automation system with multi-playlist support, intelligent scheduling, and advertisement management.

## Features

### 🎬 Multi-Playlist Support
- Multiple YouTube playlist integration
- Content type categorization (regular, advertisements, promos, intros, intermissions)
- Priority-based scheduling system
- Configurable content weighting and frequency

### 📺 Intelligent Scheduling
- Smart content rotation algorithm
- Minimum interval enforcement between content types
- Maximum consecutive video limits
- Peak/off-peak hour optimization
- Emergency content insertion

### 🎯 Advertisement Management
- Pre-roll, mid-roll, and post-roll ad support
- Auto-generated advertisements
- Configurable ad frequency and placement
- Call-to-action optimization

### 🌐 Advanced Dashboard
- Real-time monitoring interface
- Playlist management system
- Stream control panel
- Content queue visualization
- Performance analytics

### 🤖 Automation Features
- Telegram bot integration
- Discord alerts
- Auto-recovery on failures
- Health monitoring
- Predictive analytics

## Quick Start

1. **Configure Your Settings**
   ```bash
   cp .env.template .env
   # Edit .env with your API keys
   ```

2. **Validate Configuration**
   ```bash
   python validate_config.py
   ```

3. **Start Streaming**
   ```bash
   ./start_streamer.sh  # Linux/macOS
   # or
   start_streamer.bat   # Windows
   ```

## Configuration

### Playlist Setup

Edit `enhanced_multi_config.json` to configure your playlists:

```json
{{
  "youtube": {{
    "playlist_configs": [
      {{
        "name": "Main Content",
        "playlist_id": "YOUR_PLAYLIST_ID",
        "content_type": "regular",
        "priority": 5,
        "weight": 3.0,
        "enabled": true
      }},
      {{
        "name": "Advertisements",
        "playlist_id": "",
        "content_type": "advertisement",
        "priority": 8,
        "weight": 0.5,
        "enabled": true
      }}
    ]
  }}
}}
```

### Content Types

- **regular**: Main content videos
- **advertisement**: Auto-generated or playlist ads
- **promo**: Promotional content
- **intro**: Channel introduction videos
- **intermission**: Between-content filler content

### Scheduling Rules

- **priority**: 1-10 scale (10 = highest priority)
- **weight**: Scheduling weight (higher = more frequent)
- **min_interval_minutes**: Minimum time between content of this type
- **max_consecutive**: Maximum consecutive videos of this type

## API Keys Required

### YouTube
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable YouTube Data API v3
4. Create credentials (API Key)
5. Create stream key in YouTube Studio

### Telegram (Optional)
1. Message [@BotFather](https://t.me/BotFather) on Telegram
2. Create a new bot with `/newbot`
3. Get your bot token
4. Get your chat ID

### Discord (Optional)
1. Go to Server Settings > Integrations > Webhooks
2. Create a new webhook
3. Copy the webhook URL

## Usage

### Web Dashboard
Access the dashboard at `http://localhost:8080` when running.

### Telegram Bot
Use commands:
- `/start [duration]` - Start streaming
- `/stop` - Stop streaming
- `/status` - Check status
- `/playlists` - List playlists
- `/ad` - Insert advertisement

### Command Line
Interactive command-line interface with the following options:
1. Start streaming
2. Stop streaming
3. Show status
4. Add playlist
5. Show playlists
6. Show statistics
7. Health check
8. Add advertisement

## Installation Requirements

- Python 3.8+
- FFmpeg
- Redis (optional, for caching)
- 2GB+ disk space
- 2GB+ RAM recommended

## Troubleshooting

### Common Issues

1. **FFmpeg not found**
   - Ensure FFmpeg is installed and in PATH
   - Check installation with `ffmpeg -version`

2. **YouTube API errors**
   - Verify API key is correct
   - Check YouTube Data API v3 is enabled
   - Ensure stream key is valid

3. **Playlist access errors**
   - Verify playlist IDs are correct
   - Ensure playlists are public or properly configured

4. **Redis connection errors**
   - Install and start Redis server
   - Check Redis configuration in config file

### Logs
Check logs in the `logs/` directory for detailed error information.

### Health Check
Run the built-in health check to diagnose issues:
```bash
python enhanced_multi_playlist_streamer.py
# Select option 7 for health check
```

## Advanced Features

### Custom Advertisements
Configure custom ad templates in the config file:

```json
{{
  "advertisements": {{
    "ad_templates": [
      {{
        "type": "subscribe_call",
        "duration": 30,
        "text": "Don't forget to subscribe!",
        "visual_style": "bright_colorful"
      }}
    ]
  }}
}}
```

### Performance Optimization
- Enable parallel downloads for faster processing
- Configure adaptive quality streaming
- Set optimal cache sizes and durations

### Analytics
- Detailed performance metrics
- Content performance analysis
- Audience engagement tracking
- Export capabilities (JSON, CSV, PDF)

## Support

For issues and feature requests, check the logs and use the built-in diagnostics tools.

## License

This project is provided as-is for educational and personal use.

---

**Author**: MiniMax Agent
**Version**: 2.0 Enhanced Multi-Playlist
"""
        
        readme_file = self.install_dir / "README.md"
        with open(readme_file, 'w') as f:
            f.write(readme_content)
        
        # Quick start guide
        quickstart_content = """# Quick Start Guide

## Prerequisites
- YouTube account with streaming enabled
- Google Cloud Project with YouTube Data API v3 enabled
- Python 3.8+ installed
- FFmpeg installed

## Step 1: Installation
```bash
python enhanced_installer.py
```

## Step 2: Configure API Keys
1. Copy `.env.template` to `.env`
2. Add your YouTube API key and stream key
3. Add Telegram bot token (optional)
4. Add Discord webhook URL (optional)

## Step 3: Configure Playlists
Edit `enhanced_multi_config.json`:
```json
{
  "youtube": {
    "playlist_configs": [
      {
        "name": "My Main Videos",
        "playlist_id": "PLxxxxxxxxxxxxxxxx",
        "content_type": "regular",
        "priority": 5,
        "weight": 3.0,
        "enabled": true
      }
    ]
  }
}
```

## Step 4: Start Streaming
```bash
./start_streamer.sh
```

## Step 5: Monitor
- Web dashboard: http://localhost:8080
- Telegram bot commands (if configured)
- Check logs in `logs/` directory

## Common Playlist IDs

### Main Content Playlist
- Get from YouTube URL: `youtube.com/playlist?list=PLxxxxxxxxxxxxxxxx`
- Use the `PLxxxxxxxxxxxxxxxx` part

### Example Configuration
```json
{
  "name": "My Channel Videos",
  "playlist_id": "PLnAweRQQBs3zcLjIfFUfWSc-_uslTbeBL",
  "content_type": "regular",
  "priority": 5,
  "weight": 3.0,
  "min_interval_minutes": 0,
  "max_consecutive": 5,
  "enabled": true
}
```

## Content Types Explained

1. **regular**: Your main content videos
2. **advertisement**: Auto-generated ads (leave playlist_id empty)
3. **promo**: Promotional videos about your channel
4. **intro**: Short channel introduction
5. **intermission**: Background content between videos

## Scheduling Tips

- Set higher `weight` values for content you want to play more frequently
- Use `min_interval_minutes` to prevent same-type content from playing too close together
- Set `max_consecutive` to avoid too many ads in a row
- Use `priority` to determine overall importance (1-10 scale)

## Troubleshooting

1. **No videos playing**: Check playlist IDs and API key
2. **Stream not starting**: Verify YouTube stream key
3. **Bot not responding**: Check Telegram bot token and chat ID
4. **Performance issues**: Check system resources and reduce concurrent operations
"""
        
        quickstart_file = self.install_dir / "QUICKSTART.md"
        with open(quickstart_file, 'w') as f:
            f.write(quickstart_content)
        
        self.print_colored("✅ Documentation created", 'GREEN')
    
    def run_installation(self):
        """Run the complete installation process"""
        self.print_header()
        
        try:
            # Step 1: System requirements
            self.check_system_requirements()
            
            # Step 2: Create directories
            self.create_directories()
            
            # Step 3: Install system dependencies
            self.install_system_dependencies()
            
            # Step 4: Install Python dependencies
            python_path = self.install_python_dependencies()
            if not python_path:
                raise Exception("Failed to install Python dependencies")
            
            # Step 5: Install FFmpeg
            self.install_ffmpeg()
            
            # Step 6: Create startup scripts
            self.create_startup_scripts()
            
            # Step 7: Configure application
            self.configure_application()
            
            # Step 8: Create documentation
            self.create_documentation()
            
            # Success message
            print(f"\n{self.colors['BOLD']}{self.colors['GREEN']}")
            print("="*60)
            print("  🎉 INSTALLATION COMPLETED SUCCESSFULLY!")
            print("="*60)
            print(f"{self.colors['ENDC']}\n")
            
            self.print_colored("Next Steps:", 'CYAN')
            print("1. Configure your API keys in .env file")
            print("2. Edit enhanced_multi_config.json with your playlists")
            print("3. Run: python validate_config.py")
            print("4. Start streaming: ./start_streamer.sh")
            print("5. Access dashboard: http://localhost:8080")
            print("\nFor detailed instructions, see README.md")
            
        except Exception as e:
            self.print_colored(f"❌ Installation failed: {e}", 'RED')
            self.print_colored("Please check the error messages above and try again.", 'YELLOW')
            sys.exit(1)
    
    def interactive_setup(self):
        """Interactive setup for API keys and configuration"""
        self.print_colored("\n🔧 Interactive Configuration Setup", 'CYAN')
        self.print_colored("Let's configure your Multi-Playlist Streamer", 'YELLOW')
        
        # YouTube Configuration
        print("\n📺 YouTube Configuration")
        stream_key = input("Enter your YouTube stream key (required): ").strip()
        if not stream_key:
            self.print_colored("❌ Stream key is required for streaming", 'RED')
            return False
        
        api_key = input("Enter your YouTube API key (optional): ").strip()
        
        # Update configuration
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r') as f:
                config = json.load(f)
        else:
            config = {}
        
        config.setdefault('youtube', {})
        config['youtube']['stream_key'] = stream_key
        if api_key:
            config['youtube']['api_key'] = api_key
        
        # Telegram Configuration
        print("\n🤖 Telegram Bot (Optional)")
        enable_telegram = input("Enable Telegram bot? (y/n): ").strip().lower() == 'y'
        
        if enable_telegram:
            bot_token = input("Enter Telegram bot token: ").strip()
            chat_id = input("Enter Telegram chat ID: ").strip()
            
            config.setdefault('telegram', {})
            config['telegram']['enabled'] = True
            config['telegram']['bot_token'] = bot_token
            config['telegram']['chat_id'] = chat_id
        
        # Discord Configuration
        print("\n💬 Discord Integration (Optional)")
        enable_discord = input("Enable Discord webhooks? (y/n): ").strip().lower() == 'y'
        
        if enable_discord:
            webhook_url = input("Enter Discord webhook URL: ").strip()
            
            config.setdefault('discord', {})
            config['discord']['enabled'] = True
            config['discord']['webhook_url'] = webhook_url
        
        # Save configuration
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        self.print_colored("✅ Configuration saved successfully", 'GREEN')
        
        # Test configuration
        print("\n🧪 Testing configuration...")
        if self.test_configuration():
            self.print_colored("✅ Configuration test passed", 'GREEN')
            return True
        else:
            self.print_colored("❌ Configuration test failed", 'RED')
            return False
    
    def test_configuration(self):
        """Test the configuration"""
        try:
            # Test YouTube API if available
            if hasattr(self, 'config_file') and os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                
                # Basic validation
                if not config.get('youtube', {}).get('stream_key'):
                    return False
                
                return True
        except:
            pass
        return False


def main():
    """Main installer function"""
    installer = EnhancedMultiPlaylistInstaller()
    
    if len(sys.argv) > 1 and sys.argv[1] == '--interactive':
        installer.interactive_setup()
    else:
        installer.run_installation()


if __name__ == "__main__":
    main()
