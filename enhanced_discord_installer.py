#!/usr/bin/env python3
"""
Enhanced Discord Bot Installation and Setup Tool
Comprehensive setup with validation, health checks, and optimization

Author: MiniMax Agent
Version: 2.0 Enhanced
"""

import os
import sys
import json
import sqlite3
import asyncio
import subprocess
import platform
import requests
import shutil
from pathlib import Path
from datetime import datetime
import psutil

class EnhancedDiscordInstaller:
    def __init__(self):
        self.config_file = "discord_streamer_config.json"
        self.log_file = "discord_installer.log"
        self.installation_timestamp = datetime.now().isoformat()
        
        print("🚀 Enhanced Discord Bot Installer v2.0")
        print("=" * 50)
        self.log("Enhanced Discord Bot Installer started")
    
    def log(self, message, level="INFO"):
        """Log installation progress"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {level}: {message}"
        
        # Print to console
        print(f"[{level}] {message}")
        
        # Write to log file
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(log_entry + "\n")
    
    def check_python_version(self):
        """Check if Python version is compatible"""
        self.log("Checking Python version...")
        
        version = sys.version_info
        if version.major < 3 or (version.major == 3 and version.minor < 8):
            self.log(f"Python {version.major}.{version.minor} is not supported. Requires Python 3.8+", "ERROR")
            return False
        
        self.log(f"Python {version.major}.{version.minor}.{version.micro} - Compatible ✅")
        return True
    
    def check_system_resources(self):
        """Check system resources"""
        self.log("Checking system resources...")
        
        # Check memory
        memory = psutil.virtual_memory()
        if memory.total < 2 * 1024**3:  # 2GB
            self.log("Warning: Less than 2GB RAM detected. Performance may be affected.", "WARNING")
        else:
            self.log(f"Memory: {memory.total // 1024**3}GB - Good ✅")
        
        # Check disk space
        disk = psutil.disk_usage('.')
        free_gb = disk.free / 1024**3
        if free_gb < 1:
            self.log("Warning: Less than 1GB disk space available.", "WARNING")
        else:
            self.log(f"Disk space: {free_gb:.1f}GB free - Good ✅")
        
        return True
    
    def check_internet_connection(self):
        """Check internet connectivity"""
        self.log("Checking internet connection...")
        
        try:
            response = requests.get("https://discord.com", timeout=5)
            if response.status_code == 200:
                self.log("Internet connection: Active ✅")
                return True
        except:
            pass
        
        self.log("Warning: No internet connection detected. Some features may not work.", "WARNING")
        return False
    
    def install_dependencies(self):
        """Install required packages"""
        self.log("Installing dependencies...")
        
        requirements_file = "discord_requirements.txt"
        
        if not os.path.exists(requirements_file):
            self.log("Requirements file not found, creating default requirements...", "WARNING")
            self.create_default_requirements()
        
        try:
            # Upgrade pip first
            subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"], 
                         check=True, capture_output=True)
            
            # Install requirements
            result = subprocess.run([sys.executable, "-m", "pip", "install", "-r", requirements_file], 
                                  capture_output=True, text=True)
            
            if result.returncode == 0:
                self.log("Dependencies installed successfully ✅")
                return True
            else:
                self.log(f"Failed to install dependencies: {result.stderr}", "ERROR")
                return False
                
        except Exception as e:
            self.log(f"Error installing dependencies: {e}", "ERROR")
            return False
    
    def create_default_requirements(self):
        """Create default requirements.txt"""
        requirements = [
            "discord.py>=2.3.2",
            "yt-dlp>=2023.7.6",
            "SQLAlchemy>=2.0.0",
            "google-api-python-client>=2.95.0",
            "aiohttp>=3.8.0",
            "psutil>=5.9.0",
            "python-dotenv>=1.0.0",
            "redis>=4.5.0",
            "pandas>=2.0.0",
            "numpy>=1.24.0"
        ]
        
        with open("discord_requirements.txt", "w") as f:
            f.write("\n".join(requirements))
        
        self.log("Created default requirements.txt")
    
    def setup_directory_structure(self):
        """Create necessary directories"""
        self.log("Setting up directory structure...")
        
        directories = [
            "temp",
            "logs", 
            "backups",
            "cache",
            "config",
            "data"
        ]
        
        for directory in directories:
            Path(directory).mkdir(exist_ok=True)
            self.log(f"Created directory: {directory}")
        
        return True
    
    def create_enhanced_config(self):
        """Create enhanced configuration file"""
        self.log("Creating enhanced configuration...")
        
        enhanced_config = {
            "_version": "2.0",
            "_created": self.installation_timestamp,
            "_enhanced_features": {
                "interactive_ui": True,
                "voting_system": True,
                "quality_scoring": True,
                "health_monitoring": True,
                "advanced_caching": True,
                "rate_limiting": True,
                "backup_system": True
            },
            "discord": {
                "token": "",
                "application_id": "",
                "status": "online",
                "activity": "🎬 Streaming YouTube Content",
                "voice_settings": {
                    "auto_join": True,
                    "auto_leave": True,
                    "quality": "high",
                    "deafen": True,
                    "mute": False,
                    "region": "auto"
                },
                "advanced_features": {
                    "interactive_modals": True,
                    "button_responses": True,
                    "dropdown_menus": True,
                    "rich_embeds": True,
                    "notification_pings": True
                }
            },
            "youtube": {
                "api_key": "",
                "stream_key": "",
                "playlist_configs": [
                    {
                        "name": "Main Content",
                        "playlist_id": "PLnAweRQQBs3zcLjIfFUfWSc-_uslTbeBL",
                        "content_type": "regular",
                        "priority": 5,
                        "min_interval_minutes": 0,
                        "max_consecutive": 5,
                        "weight": 3.0,
                        "enabled": True,
                        "voice_channel_id": "",
                        "auto_join": False
                    },
                    {
                        "name": "Community Submissions",
                        "playlist_id": "",
                        "content_type": "user_submission",
                        "priority": 6,
                        "min_interval_minutes": 0,
                        "max_consecutive": 3,
                        "weight": 2.5,
                        "enabled": True,
                        "voice_channel_id": "",
                        "auto_join": False
                    },
                    {
                        "name": "High Quality Content",
                        "playlist_id": "",
                        "content_type": "premium",
                        "priority": 8,
                        "min_interval_minutes": 30,
                        "max_consecutive": 2,
                        "weight": 1.0,
                        "enabled": True,
                        "voice_channel_id": "",
                        "auto_join": False
                    }
                ],
                "enhancement_options": {
                    "enable_quality_scoring": True,
                    "enable_ai_categorization": True,
                    "enable_smart_search": True,
                    "auto_playlist_selection": True,
                    "quality_threshold": 0.7
                }
            },
            "streaming": {
                "ffmpeg_path": "ffmpeg",
                "audio_format": "pcm",
                "audio_bitrate": "128k",
                "sample_rate": 48000,
                "channels": 2,
                "frame_duration": 20,
                "enhanced_audio": {
                    "noise_reduction": True,
                    "volume_normalization": True,
                    "fade_in_out": True,
                    "crossfade": True
                }
            },
            "scheduler": {
                "auto_start": False,
                "pre_roll_ad": True,
                "mid_roll_frequency": 4,
                "post_roll_ad": True,
                "min_gap_between_ads_minutes": 10,
                "adaptive_scheduling": True,
                "smart_rotation": True,
                "quality_based_selection": True
            },
            "submissions": {
                "enabled": True,
                "cooldown_minutes": 5,
                "max_pending_per_user": 3,
                "auto_approve": False,
                "auto_approve_threshold": 0.8,
                "required_roles_for_approval": [],
                "allow_url_submission": True,
                "allow_search_submission": True,
                "max_title_length": 100,
                "require_title_for_url": True,
                "enhancement_features": {
                    "interactive_ui": True,
                    "community_voting": True,
                    "quality_scoring": True,
                    "smart_categorization": True,
                    "moderation_queue": True,
                    "notification_system": True,
                    "backup_system": True
                }
            },
            "features": {
                "rich_presence": True,
                "now_playing": True,
                "queue_display": True,
                "member_notifications": True,
                "auto_retry": True,
                "quality_selection": True,
                "advanced_ui": {
                    "buttons_and_modals": True,
                    "interactive_embeds": True,
                    "dynamic_content": True,
                    "real_time_updates": True
                }
            },
            "moderation": {
                "required_roles": [],
                "whitelist_users": [],
                "blacklist_users": [],
                "rate_limit": 10,
                "require_in_voice": True,
                "enhanced_features": {
                    "bulk_approval": True,
                    "category_filtering": True,
                    "quality_threshold": 0.5,
                    "spam_detection": True,
                    "duplicate_prevention": True
                }
            },
            "performance": {
                "caching": {
                    "enabled": True,
                    "ttl_seconds": 3600,
                    "max_size": 1000
                },
                "database": {
                    "connection_pool_size": 10,
                    "query_timeout": 30,
                    "backup_interval_hours": 24
                },
                "rate_limiting": {
                    "enabled": True,
                    "requests_per_minute": 10,
                    "burst_limit": 20
                },
                "monitoring": {
                    "health_checks": True,
                    "performance_metrics": True,
                    "error_tracking": True,
                    "resource_monitoring": True
                }
            },
            "advanced": {
                "ai_features": {
                    "content_quality_assessment": True,
                    "smart_categorization": True,
                    "spam_detection": True,
                    "duplicate_detection": True
                },
                "integration": {
                    "webhook_support": True,
                    "api_endpoints": True,
                    "export_import": True
                },
                "automation": {
                    "auto_cleanup": True,
                    "auto_backup": True,
                    "auto_moderation": False,
                    "smart_scheduling": True
                }
            }
        }
        
        try:
            with open(self.config_file, 'w') as f:
                json.dump(enhanced_config, f, indent=2)
            
            self.log(f"Enhanced configuration created: {self.config_file} ✅")
            return True
            
        except Exception as e:
            self.log(f"Error creating configuration: {e}", "ERROR")
            return False
    
    def validate_ffmpeg(self):
        """Validate FFmpeg installation"""
        self.log("Validating FFmpeg installation...")
        
        try:
            result = subprocess.run(["ffmpeg", "-version"], 
                                  capture_output=True, text=True)
            
            if result.returncode == 0:
                # Extract version info
                version_line = result.stdout.split('\n')[0]
                self.log(f"FFmpeg found: {version_line} ✅")
                return True
            else:
                self.log("FFmpeg not found or not working properly", "WARNING")
                return False
                
        except FileNotFoundError:
            self.log("FFmpeg not found in PATH", "WARNING")
            return False
    
    def create_startup_scripts(self):
        """Create startup scripts for different platforms"""
        self.log("Creating startup scripts...")
        
        # Windows batch file
        windows_script = """@echo off
echo Starting Enhanced Discord Bot...
echo.
python discord_streamer.py
echo.
echo Bot stopped. Press any key to exit.
pause >nul
"""
        
        with open("start_discord_bot.bat", "w") as f:
            f.write(windows_script)
        
        # Linux/Mac shell script
        unix_script = """#!/bin/bash
echo "Starting Enhanced Discord Bot..."
echo
python3 discord_streamer.py
echo
echo "Bot stopped."
"""
        
        with open("start_discord_bot.sh", "w") as f:
            f.write(unix_script)
        
        # Make Unix script executable
        if platform.system() != "Windows":
            os.chmod("start_discord_bot.sh", 0o755)
        
        self.log("Startup scripts created ✅")
        return True
    
    def run_validation_tests(self):
        """Run comprehensive validation tests"""
        self.log("Running validation tests...")
        
        tests = [
            ("Python Version", self.check_python_version),
            ("Dependencies", self.check_dependencies),
            ("Configuration", self.validate_config),
            ("Database", self.test_database),
            ("FFmpeg", self.validate_ffmpeg),
            ("Network", self.test_network_features)
        ]
        
        passed = 0
        total = len(tests)
        
        for test_name, test_func in tests:
            self.log(f"Running {test_name} test...")
            try:
                if test_func():
                    passed += 1
                    self.log(f"{test_name} test: PASSED ✅")
                else:
                    self.log(f"{test_name} test: FAILED ❌", "WARNING")
            except Exception as e:
                self.log(f"{test_name} test: ERROR - {e}", "ERROR")
        
        self.log(f"Validation Results: {passed}/{total} tests passed")
        return passed == total
    
    def check_dependencies(self):
        """Check if all dependencies are installed"""
        try:
            import discord
            import yt_dlp
            import sqlalchemy
            import psutil
            self.log("Core dependencies available ✅")
            return True
        except ImportError as e:
            self.log(f"Missing dependency: {e}", "ERROR")
            return False
    
    def validate_config(self):
        """Validate configuration file"""
        try:
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            required_sections = ['discord', 'youtube', 'submissions', 'streaming']
            for section in required_sections:
                if section not in config:
                    self.log(f"Missing config section: {section}", "WARNING")
                    return False
            
            self.log("Configuration validation: PASSED ✅")
            return True
            
        except Exception as e:
            self.log(f"Configuration validation failed: {e}", "ERROR")
            return False
    
    def test_database(self):
        """Test database functionality"""
        try:
            # Test basic database operations
            conn = sqlite3.connect("test_db.db")
            conn.execute("CREATE TABLE IF NOT EXISTS test (id INTEGER)")
            conn.execute("INSERT INTO test VALUES (1)")
            result = conn.execute("SELECT * FROM test").fetchone()
            conn.close()
            
            # Clean up
            os.remove("test_db.db")
            
            self.log("Database test: PASSED ✅")
            return True
            
        except Exception as e:
            self.log(f"Database test failed: {e}", "ERROR")
            return False
    
    def test_network_features(self):
        """Test network-dependent features"""
        try:
            import aiohttp
            self.log("Network features: AVAILABLE ✅")
            return True
        except ImportError:
            self.log("Network features: NOT AVAILABLE", "WARNING")
            return False
    
    def create_documentation(self):
        """Create enhanced documentation"""
        self.log("Creating enhanced documentation...")
        
        doc_content = """# Enhanced Discord Bot - Quick Start Guide

## 🚀 What's New in v2.0

### ✨ Enhanced Features
- **Interactive UI**: Buttons, modals, and dropdown menus
- **Community Voting**: Users can vote on submissions
- **Quality Scoring**: AI-powered content quality assessment
- **Smart Categorization**: Automatic content categorization
- **Health Monitoring**: Real-time bot health tracking
- **Advanced Caching**: Improved performance with intelligent caching
- **Backup System**: Automatic data backup and restore

### 🎮 New Commands
- `!submit` - Interactive submission with modal UI
- `!vote <id> <up/down>` - Vote on submissions
- `!health` - Bot health and statistics
- `!backup` - Backup bot data (mod only)
- `!stats` - Detailed analytics

### 🛠️ Setup Instructions

1. **Configure Bot Token**
   Edit `discord_streamer_config.json` and add your Discord bot token

2. **Set Voice Channel IDs**
   Add Discord voice channel IDs to playlist configurations

3. **Run the Bot**
   ```bash
   # Windows
   start_discord_bot.bat
   
   # Linux/Mac
   ./start_discord_bot.sh
   
   # Manual
   python discord_streamer.py
   ```

### 📝 Configuration Tips

- Enable `interactive_modals` for better user experience
- Set `community_voting` to true for community-driven content
- Configure `quality_threshold` to control automatic approvals
- Use `auto_approve_threshold` for smart content approval

### 🔧 Troubleshooting

- Check `discord_installer.log` for detailed error information
- Run validation tests with installer
- Verify all dependencies are installed
- Ensure Discord bot has proper permissions

### 📊 Monitoring

Use `!health` command to monitor:
- Bot performance metrics
- Submission statistics  
- System resource usage
- Connection status

---
Enhanced Discord Bot v2.0 - Built with ❤️ by MiniMax Agent
"""
        
        with open("ENHANCED_QUICKSTART.md", "w") as f:
            f.write(doc_content)
        
        self.log("Enhanced documentation created ✅")
        return True
    
    def run_installation(self):
        """Run the complete installation process"""
        self.log("Starting enhanced installation process...")
        
        # Pre-installation checks
        if not self.check_python_version():
            return False
        
        self.check_system_resources()
        self.check_internet_connection()
        
        # Installation steps
        steps = [
            ("Setting up directories", self.setup_directory_structure),
            ("Installing dependencies", self.install_dependencies),
            ("Creating configuration", self.create_enhanced_config),
            ("Creating startup scripts", self.create_startup_scripts),
            ("Creating documentation", self.create_documentation)
        ]
        
        for step_name, step_func in steps:
            self.log(f"📦 {step_name}...")
            if not step_func():
                self.log(f"Failed at step: {step_name}", "ERROR")
                return False
        
        # Validation
        self.log("🔍 Running validation tests...")
        if not self.run_validation_tests():
            self.log("Some validation tests failed, but installation completed", "WARNING")
        
        self.log("🎉 Enhanced installation completed successfully!")
        self.show_next_steps()
        
        return True
    
    def show_next_steps(self):
        """Show next steps for the user"""
        print("\n" + "=" * 50)
        print("🎉 ENHANCED INSTALLATION COMPLETE!")
        print("=" * 50)
        
        print("\n📋 NEXT STEPS:")
        print("1. Edit discord_streamer_config.json:")
        print("   - Add your Discord bot token")
        print("   - Configure voice channel IDs")
        print("   - Set up YouTube playlist IDs")
        
        print("\n2. Test the installation:")
        print("   python discord_streamer.py")
        
        print("\n3. Use the bot in Discord:")
        print("   !help - Show all commands")
        print("   !submit - Interactive submission")
        print("   !health - Check bot status")
        
        print("\n📚 DOCUMENTATION:")
        print("- ENHANCED_QUICKSTART.md - Quick start guide")
        print("- DISCORD_LINK_SUBMISSION_SETUP.md - Detailed setup")
        print("- DISCORD_COMMANDS_REFERENCE.md - Command reference")
        
        print("\n🛠️ UTILITIES:")
        print("- validate_discord_config.py - Validate configuration")
        print("- test_discord_setup.py - Run integration tests")
        
        print("\n📝 LOGS:")
        print(f"- Installation log: {self.log_file}")
        print("- Bot logs: discord_streamer.log")
        
        print("\n🚀 ENHANCED FEATURES TO EXPLORE:")
        print("• Interactive submission modals")
        print("• Community voting system")
        print("• Quality scoring and categorization")
        print("• Health monitoring dashboard")
        print("• Advanced caching and performance")
        print("• Backup and restore functionality")
        
        print("\n" + "=" * 50)

def main():
    installer = EnhancedDiscordInstaller()
    
    try:
        success = installer.run_installation()
        return 0 if success else 1
    except KeyboardInterrupt:
        installer.log("Installation cancelled by user", "INFO")
        return 1
    except Exception as e:
        installer.log(f"Installation failed with error: {e}", "ERROR")
        return 1

if __name__ == "__main__":
    sys.exit(main())
