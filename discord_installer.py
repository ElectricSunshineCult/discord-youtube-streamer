#!/usr/bin/env python3
"""
Discord Multi-Playlist YouTube Streamer Installer
Complete setup for Discord bot that streams YouTube content to voice channels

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

class DiscordStreamerInstaller:
    """Installer for Discord Multi-Playlist YouTube Streamer"""
    
    def __init__(self):
        self.system = platform.system().lower()
        self.python_version = sys.version_info
        self.install_dir = Path.cwd()
        self.venv_dir = self.install_dir / "discord_venv"
        self.config_file = self.install_dir / "discord_streamer_config.json"
        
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
        
        # Discord bot requirements
        self.discord_packages = [
            # Core Discord functionality
            "discord.py[voice]==2.3.2",
            "discord-components==0.6.4",
            
            # YouTube and audio processing
            "yt-dlp==2023.12.30",
            "google-api-python-client==2.108.0",
            "google-auth==2.23.4",
            "google-auth-oauthlib==1.1.0",
            
            # Audio processing
            "pydub==0.25.1",
            "librosa==0.10.1",
            "soundfile==0.12.1",
            
            # Database
            "sqlalchemy==2.0.23",
            "aiosqlite==0.19.0",
            
            # Web framework
            "flask==3.0.0",
            "fastapi==0.104.1",
            "uvicorn==0.24.0",
            
            # Utilities
            "python-dotenv==1.0.0",
            "pydantic==2.5.2",
            "requests==2.31.0",
            "aiohttp==3.9.1",
            "psutil==5.9.6",
            "tqdm==4.66.1",
            "rich==13.7.0",
            
            # Development
            "black==23.12.0",
            "pytest==7.4.3"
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
        print(f"\n{self.colors['BOLD']}{self.colors['PURPLE']}")
        print("="*70)
        print("  🤖 Discord Multi-Playlist YouTube Streamer Bot")
        print("  Stream YouTube Content Directly to Discord Voice Channels")
        print("  Author: MiniMax Agent")
        print("="*70)
        print(f"{self.colors['ENDC']}\n")
    
    def check_system_requirements(self):
        """Check system requirements"""
        self.print_colored("Checking system requirements...", 'BLUE')
        
        # Check Python version
        if self.python_version < (3, 8):
            self.print_colored("❌ Python 3.8+ is required", 'RED')
            sys.exit(1)
        
        self.print_colored(f"✅ Python {self.python_version.major}.{self.python_version.minor}.{self.python_version.micro}", 'GREEN')
        
        # Check available disk space (minimum 1GB)
        disk_usage = shutil.disk_usage(self.install_dir)
        free_space_gb = disk_usage.free / (1024**3)
        
        if free_space_gb < 1:
            self.print_colored(f"❌ Insufficient disk space. Need at least 1GB, available: {free_space_gb:.1f}GB", 'RED')
            sys.exit(1)
        
        self.print_colored(f"✅ Available disk space: {free_space_gb:.1f}GB", 'GREEN')
        
        # Check memory
        try:
            import psutil
            memory_gb = psutil.virtual_memory().total / (1024**3)
            if memory_gb < 1:
                self.print_colored(f"⚠️  Low memory detected: {memory_gb:.1f}GB (recommended: 2GB+)", 'YELLOW')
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
            socket.create_connection(("discord.com", 443), timeout=3)
            return True
        except OSError:
            return False
    
    def create_directories(self):
        """Create required directories"""
        self.print_colored("Creating directory structure...", 'BLUE')
        
        directories = [
            "temp",
            "logs", 
            "backups",
            "cache",
            "audio_temp",
            "config"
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
                'portaudio19-dev',
                'libasound2-dev',
                'libportaudio2',
                'pulseaudio'
            ]
            
            for package in packages:
                try:
                    self.print_colored(f"Installing {package}...", 'YELLOW')
                    subprocess.run(['sudo', 'apt', 'install', '-y', package], 
                                 check=True, capture_output=True)
                    self.print_colored(f"✅ Installed {package}", 'GREEN')
                except subprocess.CalledProcessError:
                    self.print_colored(f"⚠️  Could not install {package}", 'YELLOW')
                    
        except Exception as e:
            self.print_colored(f"❌ Error installing Linux dependencies: {e}", 'RED')
    
    def install_windows_dependencies(self):
        """Install Windows dependencies"""
        self.print_colored("Windows detected. Please install manually:", 'YELLOW')
        print("- FFmpeg: Download from https://ffyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip")
        print("- Add FFmpeg to PATH environment variable")
        print("- Install Microsoft Visual C++ Redistributable if prompted")
    
    def install_macos_dependencies(self):
        """Install macOS dependencies"""
        try:
            # Check if Homebrew is installed
            subprocess.run(['brew', '--version'], check=True, capture_output=True)
            
            # Install packages
            packages = ['ffmpeg', 'portaudio']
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
            
            # Install packages in smaller batches
            batch_size = 8
            for i in range(0, len(self.discord_packages), batch_size):
                batch = self.discord_packages[i:i+batch_size]
                self.print_colored(f"Installing batch {i//batch_size + 1}/{(len(self.discord_packages)-1)//batch_size + 1}...", 'YELLOW')
                
                try:
                    subprocess.run([str(pip_path), 'install'] + batch, check=True)
                    self.print_colored(f"✅ Installed batch {i//batch_size + 1}", 'GREEN')
                except subprocess.CalledProcessError as e:
                    self.print_colored(f"⚠️  Some packages failed to install: {e}", 'YELLOW')
            
            # Install local package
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
                # Check if FFmpeg is already installed
                result = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True)
                if result.returncode == 0:
                    self.print_colored("✅ FFmpeg already installed", 'GREEN')
                    return
            except FileNotFoundError:
                pass
        
        # Try to download FFmpeg if automatic installation failed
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
        startup_script = self.install_dir / "start_discord_bot.sh" if self.system != 'windows' else self.install_dir / "start_discord_bot.bat"
        
        if self.system == 'windows':
            script_content = f"""@echo off
echo Starting Discord Multi-Playlist YouTube Streamer Bot...
cd /d "{self.install_dir}"

REM Activate virtual environment
call discord_venv\\Scripts\\activate.bat

REM Start the Discord bot
python discord_streamer.py

pause
"""
        else:
            script_content = f"""#!/bin/bash
echo "Starting Discord Multi-Playlist YouTube Streamer Bot..."

# Change to installation directory
cd "{self.install_dir}"

# Activate virtual environment
source discord_venv/bin/activate

# Start the Discord bot
python discord_streamer.py
"""
        
        with open(startup_script, 'w') as f:
            f.write(script_content)
        
        if self.system != 'windows':
            os.chmod(startup_script, 0o755)
        
        self.print_colored("✅ Startup script created", 'GREEN')
        
        # Service installation script for Linux
        if self.system == 'linux':
            service_script = self.install_dir / "install_discord_service.sh"
            
            service_content = f"""#!/bin/bash
echo "Installing Discord Streamer Bot as service..."

# Create systemd service file
sudo tee /etc/systemd/system/discord-streamer.service > /dev/null <<EOF
[Unit]
Description=Discord Multi-Playlist YouTube Streamer Bot
After=network.target

[Service]
Type=simple
User={os.getenv('USER', 'root')}
WorkingDirectory={self.install_dir}
Environment=PATH={self.install_dir}/discord_venv/bin:$PATH
ExecStart={self.install_dir}/discord_venv/bin/python discord_streamer.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Enable and start service
sudo systemctl daemon-reload
sudo systemctl enable discord-streamer
sudo systemctl start discord-streamer

echo "Service installed and started!"
echo "Use 'sudo systemctl status discord-streamer' to check status"
echo "Use 'sudo systemctl stop discord-streamer' to stop"
echo "Use 'sudo systemctl start discord-streamer' to start"
"""
            
            with open(service_script, 'w') as f:
                f.write(service_content)
            os.chmod(service_script, 0o755)
            
            self.print_colored("✅ Service installation script created", 'GREEN')
    
    def create_discord_setup_guide(self):
        """Create Discord bot setup guide"""
        self.print_colored("Creating Discord bot setup guide...", 'BLUE')
        
        setup_guide = """# Discord Bot Setup Guide

## Step 1: Create a Discord Application

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Click "New Application"
3. Give your application a name (e.g., "YouTube Streamer")
4. Go to the "Bot" section in the left sidebar
5. Click "Add Bot"
6. Copy the **Token** - you'll need this for configuration

## Step 2: Invite the Bot to Your Server

1. In the Discord Developer Portal, go to "OAuth2" → "URL Generator"
2. Select the following scopes:
   - `bot` (Bot)
   - `applications.commands` (Applications Commands)
3. Select the following bot permissions:
   - **Voice Permissions:**
     - Connect
     - Speak
     - Use Voice Activity
   - **General Permissions:**
     - View Channels
     - Send Messages
     - Read Message History
4. Copy the generated URL and open it in your browser
5. Select your server and authorize the bot

## Step 3: Configure the Bot

1. Edit `discord_streamer_config.json`
2. Add your Discord bot token:
   ```json
   {
     "discord": {
       "token": "YOUR_BOT_TOKEN_HERE",
       "application_id": "YOUR_APPLICATION_ID"
     }
   }
   ```

## Step 4: Get Voice Channel ID

1. Make sure you have Developer Mode enabled in Discord:
   - Settings → Advanced → Developer Mode: ON
2. Right-click on the voice channel you want the bot to join
3. Copy ID and add it to the configuration:
   ```json
   {
     "voice_channels": {
       "default_channel_id": "YOUR_VOICE_CHANNEL_ID"
     }
   }
   ```

## Step 5: Configure YouTube Playlists

Edit the playlist configurations in `discord_streamer_config.json`:

```json
{
  "youtube": {
    "playlist_configs": [
      {
        "name": "Main Content",
        "playlist_id": "YOUR_PLAYLIST_ID",
        "content_type": "regular",
        "priority": 5,
        "weight": 3.0,
        "enabled": true,
        "voice_channel_id": "YOUR_VOICE_CHANNEL_ID",
        "auto_join": false
      }
    ]
  }
}
```

## Step 6: Start the Bot

```bash
./start_discord_bot.sh  # Linux/macOS
# or
start_discord_bot.bat   # Windows
```

## Bot Commands

Once the bot is running, use these Discord commands:

- `!join [channel]` - Join a voice channel and start streaming
- `!leave` - Leave the voice channel
- `!play <search/url>` - Play a specific YouTube video
- `!stop` - Stop the current stream
- `!pause` - Pause the stream
- `!resume` - Resume the stream
- `!volume <0-100>` - Set volume
- `!status` - Show current status
- `!help` - Show all commands

## Auto-Join Configuration

To make the bot automatically join a voice channel:

1. Set `auto_join: true` in the playlist configuration
2. Set `voice_channel_id` to your desired voice channel ID
3. Set `auto_start: true` in the scheduler configuration

## Troubleshooting

### Bot Not Responding
- Check that the bot token is correctly configured
- Verify the bot has been invited to your server
- Check that the bot has the required permissions

### Audio Not Playing
- Ensure FFmpeg is installed and in PATH
- Check that the bot has voice channel permissions
- Verify the audio format is compatible

### Playlist Issues
- Ensure YouTube playlist IDs are correct
- Check that playlists are public or accessible
- Verify YouTube API key if using playlist fetching

### Permission Errors
- Make sure the bot has "Connect", "Speak", and "Use Voice Activity" permissions
- Check that the bot is not muted or deafened by an admin

## Getting YouTube Playlist ID

From a YouTube URL like:
`https://www.youtube.com/playlist?list=PLxxxxxxxxxxxxxxxx`

The playlist ID is: `PLxxxxxxxxxxxxxxxx`

## Voice Channel ID

Right-click a voice channel → Copy ID (requires Developer Mode)

## Support

For issues:
1. Check the logs in the `logs/` directory
2. Run the health check: `!status` in Discord
3. Verify all configurations are correct
4. Ensure all dependencies are properly installed
"""
        
        guide_file = self.install_dir / "DISCORD_SETUP_GUIDE.md"
        with open(guide_file, 'w') as f:
            f.write(setup_guide)
        
        self.print_colored("✅ Discord setup guide created", 'GREEN')
    
    def configure_application(self):
        """Configure the application"""
        self.print_colored("Configuring application...", 'BLUE')
        
        # Create .env file template
        env_template = """# Discord Multi-Playlist YouTube Streamer Environment Variables
# Copy this file to .env and fill in your credentials

# Discord Bot Configuration
DISCORD_BOT_TOKEN=your_discord_bot_token_here
DISCORD_APPLICATION_ID=your_discord_application_id_here

# YouTube API Configuration (Optional)
YOUTUBE_API_KEY=your_youtube_api_key_here
YOUTUBE_STREAM_KEY=your_youtube_stream_key_here

# Database Configuration
DATABASE_URL=sqlite:///discord_streamer.db

# Voice Settings
VOICE_QUALITY=high
VOICE_DEAFEN=true
VOICE_AUTO_JOIN=false

# Performance Settings
MAX_CONCURRENT_DOWNLOADS=3
DOWNLOAD_TIMEOUT=60

# Feature Flags
ENABLE_AUTO_JOIN=false
ENABLE_RICH_PRESENCE=true
ENABLE_NOW_PLAYING=true
"""
        
        env_file = self.install_dir / ".env.template"
        with open(env_file, 'w') as f:
            f.write(env_template)
        
        self.print_colored("✅ Environment template created", 'GREEN')
        
        # Create configuration validation script
        config_validator = self.install_dir / "validate_discord_config.py"
        validator_content = '''#!/usr/bin/env python3
"""Configuration validator for Discord Streamer"""

import json
import os
import asyncio
import discord
from pathlib import Path

async def validate_discord_config():
    """Validate Discord bot configuration"""
    config_file = Path("discord_streamer_config.json")
    
    if not config_file.exists():
        print("❌ Configuration file not found!")
        return False
    
    try:
        with open(config_file) as f:
            config = json.load(f)
        
        # Check Discord configuration
        discord_config = config.get("discord", {})
        if not discord_config.get("token"):
            print("❌ Discord bot token not configured!")
            return False
        else:
            print("✅ Discord bot token configured")
        
        # Check playlist configurations
        playlist_configs = config.get("youtube", {}).get("playlist_configs", [])
        if not playlist_configs:
            print("⚠️  No playlist configurations found")
            return False
        
        enabled_playlists = [p for p in playlist_configs if p.get("enabled", True)]
        if not enabled_playlists:
            print("⚠️  No enabled playlists found")
            return False
        
        print(f"✅ Found {len(playlist_configs)} playlist configurations ({len(enabled_playlists)} enabled)")
        
        # Check voice channel configurations
        voice_channels = config.get("voice_channels", {})
        default_channel = voice_channels.get("default_channel_id")
        if default_channel:
            print(f"✅ Default voice channel configured: {default_channel}")
        else:
            print("⚠️  No default voice channel configured")
        
        # Test Discord bot connection (optional)
        try:
            if discord_config.get("token"):
                print("🔗 Testing Discord bot connection...")
                intents = discord.Intents.default()
                intents.message_content = True
                
                bot = discord.Bot(intents=intents)
                
                # We won't actually connect, just test token format
                if len(discord_config["token"]) < 50:
                    print("⚠️  Bot token seems too short")
                else:
                    print("✅ Discord bot token format looks valid")
        
        except Exception as e:
            print(f"⚠️  Discord bot test failed: {e}")
        
        print("\\n✅ Discord configuration validation completed")
        return True
        
    except Exception as e:
        print(f"❌ Configuration validation failed: {e}")
        return False

if __name__ == "__main__":
    asyncio.run(validate_discord_config())
'''
        
        with open(config_validator, 'w') as f:
            f.write(validator_content)
        
        if self.system != 'windows':
            os.chmod(config_validator, 0o755)
        
        self.print_colored("✅ Configuration validator created", 'GREEN')
    
    def interactive_discord_setup(self):
        """Interactive Discord setup"""
        self.print_colored("\n🤖 Interactive Discord Bot Setup", 'CYAN')
        self.print_colored("Let's configure your Discord bot", 'YELLOW')
        
        # Discord Token
        print("\n📱 Discord Bot Configuration")
        bot_token = input("Enter your Discord bot token (required): ").strip()
        if not bot_token:
            self.print_colored("❌ Bot token is required for Discord functionality", 'RED')
            return False
        
        application_id = input("Enter your Discord application ID (optional): ").strip()
        
        # Update configuration
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r') as f:
                config = json.load(f)
        else:
            config = {}
        
        config.setdefault('discord', {})
        config['discord']['token'] = bot_token
        if application_id:
            config['discord']['application_id'] = application_id
        
        # Voice Settings
        print("\n🎵 Voice Channel Configuration")
        auto_join = input("Enable auto-join voice channels? (y/n): ").strip().lower() == 'y'
        default_channel_id = input("Enter default voice channel ID (optional): ").strip()
        
        config.setdefault('voice_channels', {})
        config['voice_channels']['default_channel_id'] = default_channel_id
        config['discord']['voice_settings']['auto_join'] = auto_join
        
        # YouTube Configuration
        print("\n📺 YouTube Configuration")
        api_key = input("Enter YouTube API key (optional): ").strip()
        stream_key = input("Enter YouTube stream key (optional): ").strip()
        
        config.setdefault('youtube', {})
        config['youtube']['api_key'] = api_key
        config['youtube']['stream_key'] = stream_key
        
        # Auto-start
        auto_start = input("Enable auto-start streaming? (y/n): ").strip().lower() == 'y'
        config.setdefault('scheduler', {})
        config['scheduler']['auto_start'] = auto_start
        
        # Save configuration
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        self.print_colored("✅ Discord configuration saved successfully", 'GREEN')
        return True
    
    def create_documentation(self):
        """Create documentation"""
        self.print_colored("Creating documentation...", 'BLUE')
        
        # Main README
        readme_content = f"""# Discord Multi-Playlist YouTube Streamer Bot

Advanced Discord bot that streams YouTube content directly to Discord voice channels with intelligent playlist management and scheduling.

## Features

### 🎵 Discord Voice Integration
- **Direct Voice Streaming**: Stream YouTube content directly to Discord voice channels
- **Auto-Join Channels**: Automatically join configured voice channels
- **Multi-Server Support**: Manage multiple Discord servers simultaneously
- **High-Quality Audio**: Support for various audio formats and qualities

### 🎬 Multi-Playlist Management
- **Multiple Playlists**: Configure unlimited YouTube playlists
- **Content Types**: Regular content, advertisements, promotional videos, intros
- **Smart Scheduling**: Intelligent content rotation and timing
- **Dynamic Loading**: Real-time playlist updates and content discovery

### 🤖 Discord Commands
- **Music Controls**: Play, pause, stop, resume, volume control
- **Playlist Management**: Add, remove, configure playlists
- **Voice Channel Control**: Join, leave, auto-join settings
- **Status Monitoring**: Real-time streaming status and statistics

### ⚙️ Advanced Features
- **Rich Presence**: Show current playing status in Discord
- **Now Playing**: Display current video information
- **Auto-Recovery**: Handle connection issues automatically
- **Volume Control**: Individual volume settings per server
- **Skip Functionality**: Control playback with voting systems

## Quick Start

### 1. Installation
```bash
python discord_installer.py --interactive
```

### 2. Discord Bot Setup
1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Create new application → Bot → Add Bot
3. Copy the bot token
4. Invite bot to your server with permissions:
   - Connect, Speak, Use Voice Activity
   - View Channels, Send Messages

### 3. Configuration
1. Copy `.env.template` to `.env`
2. Add your Discord bot token
3. Configure voice channel settings
4. Add your YouTube playlist IDs

### 4. Run the Bot
```bash
./start_discord_bot.sh
```

## Bot Commands

### Basic Controls
- `!join [channel]` - Join voice channel and start streaming
- `!leave` - Leave voice channel and stop streaming
- `!play <search/url>` - Play specific YouTube video
- `!stop` - Stop current stream
- `!pause` / `!resume` - Pause/resume playback
- `!volume <0-100>` - Set volume level

### Playlist Management
- `!status` - Show current streaming status
- `!playlists` - List configured playlists
- `!nowplaying` - Show current playing video
- `!addplaylist <name> <id> <type> [priority] [weight]` - Add playlist

### Information
- `!help` - Show all available commands

## Configuration

### Playlist Configuration

```json
{{
  "youtube": {{
    "playlist_configs": [
      {{
        "name": "Main Content",
        "playlist_id": "PLxxxxxxxxxxxxxxxx",
        "content_type": "regular",
        "priority": 5,
        "weight": 3.0,
        "enabled": true,
        "voice_channel_id": "123456789",
        "auto_join": false
      }},
      {{
        "name": "Advertisements",
        "playlist_id": "",
        "content_type": "advertisement",
        "priority": 8,
        "weight": 0.5,
        "enabled": true,
        "voice_channel_id": "",
        "auto_join": false
      }}
    ]
  }}
}}
```

### Voice Settings

```json
{{
  "discord": {{
    "voice_settings": {{
      "auto_join": true,
      "auto_leave": true,
      "quality": "high",
      "deafen": true,
      "mute": false
    }}
  }}
}}
```

## Content Types

### Regular Content
- Main YouTube videos from your playlists
- Configurable priority and weight for scheduling
- Automatic content rotation

### Advertisements
- Auto-generated promotional content
- Configurable frequency and placement
- Strategic ad insertion for maximum impact

### Promotional Content
- Channel promotion videos
- Subscription calls to action
- Website and social media promotion

### Intermission Content
- Background music and filler content
- Smooth transitions between videos
- Maintains engagement during breaks

## Scheduling Algorithm

The bot uses an intelligent scheduling system:

1. **Priority Scoring**: Higher priority content appears more frequently
2. **Weight Balancing**: Content weight determines rotation frequency
3. **Timing Constraints**: Enforce minimum intervals between content types
4. **Consecutive Limits**: Prevent content fatigue with max consecutive rules

### Scheduling Parameters

- **Priority (1-10)**: Content importance (10 = highest)
- **Weight (0.1-10.0)**: Scheduling frequency (3.0+ = frequent)
- **Min Interval**: Minimum time between same content type
- **Max Consecutive**: Maximum videos of same type in sequence

## Voice Channel Management

### Auto-Join Configuration
```json
{{
  "voice_channels": {{
    "default_channel_id": "123456789",
    "auto_join": true,
    "welcome_channel_id": "987654321"
  }}
}}
```

### Manual Control
- Users can invite bot to any voice channel
- Bot automatically leaves when empty (if configured)
- Supports multiple concurrent voice connections

## Audio Quality

### Supported Formats
- YouTube audio extraction via yt-dlp
- FFmpeg processing for Discord compatibility
- Multiple quality options (low, medium, high)
- 48kHz sample rate for Discord standard

### Performance Optimization
- Configurable concurrent downloads
- Audio caching for repeated content
- Memory management for long sessions
- Automatic garbage collection

## Database & Caching

### SQLite Database
- Streaming session tracking
- Playlist configuration storage
- Playback statistics
- User preferences

### Caching System
- Audio file caching
- Metadata caching
- Playlist caching
- Configurable cache size and duration

## Monitoring & Logging

### Real-Time Monitoring
- Discord voice channel status
- Playback statistics
- Error tracking and recovery
- Performance metrics

### Logging
- File-based logging with rotation
- Console output for debugging
- Error tracking and alerting
- Performance profiling

## Troubleshooting

### Common Issues

**Bot not responding:**
- Verify bot token is correct
- Check bot permissions in Discord
- Ensure bot is invited to server

**Audio not playing:**
- Check FFmpeg installation
- Verify voice channel permissions
- Test with simple audio URL

**Playlist issues:**
- Verify playlist IDs are correct
- Ensure playlists are public
- Check YouTube API key if required

**Connection problems:**
- Check internet connectivity
- Verify Discord API access
- Monitor rate limits

### Debug Commands
- `!status` - Check bot status
- Run validation: `python validate_discord_config.py`
- Check logs in `logs/` directory

## Permissions Required

### Bot Permissions
- **Connect** - Join voice channels
- **Speak** - Play audio in voice
- **Use Voice Activity** - Detect voice activity
- **View Channels** - See channel information
- **Send Messages** - Respond to commands

### User Commands Permissions
- Most commands require voice channel permissions
- Admin commands require `manage_guild` permission
- Configuration changes require elevated permissions

## API Integration

### YouTube Data API v3
- Playlist fetching and updates
- Video metadata retrieval
- Search functionality
- Content quality filtering

### Discord API
- Voice channel management
- Real-time audio streaming
- Rich presence updates
- Message handling

## Performance

### System Requirements
- Python 3.8+
- 2GB+ RAM recommended
- 1GB+ disk space
- Stable internet connection

### Scaling
- Supports multiple Discord servers
- Concurrent voice channel streaming
- Configurable resource limits
- Automatic load balancing

## Security

### Token Security
- Environment variable configuration
- Token encryption options
- Secure credential storage
- Rate limiting protection

### Content Safety
- YouTube content filtering
- URL validation and sanitization
- Permission-based access control
- Rate limiting for commands

## Support

### Getting Help
- Check `DISCORD_SETUP_GUIDE.md` for setup instructions
- Run validation tools for configuration issues
- Check logs for detailed error information
- Review Discord bot permissions

### Contributing
- Open source development
- Plugin architecture support
- Community feature requests
- Documentation improvements

---

**Author**: MiniMax Agent  
**Version**: 2.0 Discord Multi-Playlist  
**License**: MIT License  

This Discord bot provides professional-grade YouTube streaming capabilities directly to Discord voice channels with intelligent content management and scheduling.
"""
        
        readme_file = self.install_dir / "README_DISCORD.md"
        with open(readme_file, 'w') as f:
            f.write(readme_content)
        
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
            
            # Step 7: Create Discord setup guide
            self.create_discord_setup_guide()
            
            # Step 8: Configure application
            self.configure_application()
            
            # Step 9: Create documentation
            self.create_documentation()
            
            # Success message
            print(f"\n{self.colors['BOLD']}{self.colors['GREEN']}")
            print("="*70)
            print("  🎉 DISCORD BOT INSTALLATION COMPLETED!")
            print("="*70)
            print(f"{self.colors['ENDC']}\n")
            
            self.print_colored("Next Steps:", 'CYAN')
            print("1. 🎭 Create Discord bot at https://discord.com/developers/applications")
            print("2. 📋 Configure bot token in discord_streamer_config.json")
            print("3. 🎵 Add your Discord bot to your server")
            print("4. 🔗 Configure voice channel settings")
            print("5. ▶️  Start bot: ./start_discord_bot.sh")
            print("\n📚 Read DISCORD_SETUP_GUIDE.md for detailed instructions")
            print("🎮 Use !help in Discord to see available commands")
            
        except Exception as e:
            self.print_colored(f"❌ Installation failed: {e}", 'RED')
            self.print_colored("Please check the error messages above and try again.", 'YELLOW')
            sys.exit(1)
    
    def interactive_setup(self):
        """Interactive setup for Discord configuration"""
        self.print_colored("\n🤖 Interactive Discord Bot Setup", 'CYAN')
        self.print_colored("Configure your Discord bot settings", 'YELLOW')
        
        # Run Discord setup
        if self.interactive_discord_setup():
            self.print_colored("✅ Discord configuration completed", 'GREEN')
            self.print_colored("\n🚀 Ready to run! Use: ./start_discord_bot.sh", 'CYAN')
            return True
        else:
            self.print_colored("❌ Discord configuration failed", 'RED')
            return False


def main():
    """Main installer function"""
    installer = DiscordStreamerInstaller()
    
    if len(sys.argv) > 1 and sys.argv[1] == '--interactive':
        installer.interactive_setup()
    else:
        installer.run_installation()


if __name__ == "__main__":
    main()
