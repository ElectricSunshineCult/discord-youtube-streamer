# 🎮 Discord YouTube Streamer Bot

[![Discord](https://img.shields.io/badge/Discord-Streamer-green)](https://discord.com)
[![Python](https://img.shields.io/badge/Python-3.9+-blue)](https://python.org)
[![YouTube](https://img.shields.io/badge/YouTube-API-red)](https://youtube.com)
[![Telegram](https://img.shields.io/badge/Telegram-Control-blue)](https://telegram.org)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

A powerful, enterprise-grade Discord bot for 24/7 YouTube livestreaming with multiple playlist management, real-time monitoring, and mobile control via Telegram.

## ✨ Features

### 🎬 **Multi-Playlist Streaming System**
- **Multiple Playlists**: Manage Main Content, Advertisements, Promotional Content, Intros, and Intermissions
- **Weighted Scheduling**: Smart playlist rotation based on priority and weights
- **Content Types**: Support for regular videos, ads, promos, intros, and intermissions
- **Auto-Ad Insertion**: Intelligent pre-roll, mid-roll, and post-roll advertisement placement

### 🎯 **Discord Integration**
- **Voice Channel Streaming**: Stream YouTube audio directly to Discord voice channels
- **Interactive Commands**: Rich embed responses with buttons, modals, and dropdowns
- **Community Voting**: Users can vote on submitted content
- **Link Submission System**: Community members can submit YouTube links for approval
- **Auto-join Functionality**: Automatically join configured voice channels

### 📱 **Telegram Remote Control**
- **Mobile Management**: Control streams from your phone via Telegram
- **Real-time Monitoring**: System health, streaming statistics, and alerts
- **Remote Commands**: Start/stop streams, skip videos, insert ads, check status
- **24/7 Access**: Monitor and control your streaming system from anywhere

### 🖥️ **Web Dashboard**
- **Real-time Monitoring**: Live streaming statistics and system health
- **Web Interface**: Access at `http://localhost:8080` for dashboard
- **API Endpoints**: RESTful API for integration with external tools
- **Performance Metrics**: CPU, memory, disk usage tracking

### 🤖 **AI-Powered Features**
- **Content Quality Scoring**: Automatic scoring based on engagement metrics
- **Smart Categorization**: Intelligent content classification
- **Enhanced Search**: Advanced video discovery with multiple fallback methods
- **Predictive Caching**: Preload content based on viewing patterns

### 🔧 **Enterprise Features**
- **Comprehensive Logging**: Detailed logging with file rotation and multiple levels
- **Database Optimization**: SQLite with WAL mode for better concurrency
- **Automated Maintenance**: Scheduled backups, health checks, and optimization
- **Rate Limiting**: Advanced rate limiting for API calls and user commands
- **Error Recovery**: Automatic retry mechanisms and graceful degradation

## 🚀 **Quick Start**

### Prerequisites
- **Python 3.9+**
- **Discord Bot Token**
- **YouTube API Key** (optional, for enhanced features)
- **FFmpeg** (for audio streaming)

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/discord-youtube-streamer.git
cd discord-youtube-streamer
```

### 2. Install Dependencies
```bash
# Install Python dependencies
pip install -r enhanced_requirements.txt

# Or use the enhanced installer
python enhanced_multi_installer.py
```

### 3. Configure Your Bot
1. **Discord Bot Setup**:
   - Go to [Discord Developer Portal](https://discord.com/developers/applications)
   - Create a new application and bot
   - Copy the bot token

2. **Configuration**:
   - Edit `enhanced_multi_config.json`
   - Add your Discord bot token
   - Configure YouTube playlist IDs
   - Set voice channel IDs (optional)

3. **YouTube API Setup** (optional):
   - Enable YouTube Data API v3 in Google Cloud Console
   - Add API key to configuration

### 4. Run the Bot
```bash
# Main streaming system
python enhanced_multi_playlist_streamer.py

# Or use the quick start script
python quick_start.py
```

## 📋 **Discord Commands**

### User Commands
| Command | Description | Example |
|---------|-------------|---------|
| `!submit <url>` | Submit YouTube URL for approval | `!submit https://youtube.com/watch?v=abc123` |
| `!submit <search>` | Search and submit videos | `!submit chill music` |
| `!requests` | View pending submissions | `!requests` |
| `!cancel <id>` | Cancel your submissions | `!cancel 5` |

### Moderator Commands
| Command | Description | Example |
|---------|-------------|---------|
| `!approve <id> [playlist]` | Approve submissions | `!approve 5 Main Content` |
| `!reject <id> <reason>` | Reject submissions | `!reject 5 Not appropriate` |
| `!submissions` | View all pending submissions | `!submissions` |
| `!vote <id> <up/down>` | Vote on submissions | `!vote 5 up` |

### Admin Commands
| Command | Description | Example |
|---------|-------------|---------|
| `!health` | System health check | `!health` |
| `!stats` | Detailed statistics | `!stats` |
| `!backup` | Create database backup | `!backup` |

## 📱 **Telegram Commands**

| Command | Description | Example |
|---------|-------------|---------|
| `/start` | Show help | `/start` |
| `/start 30` | Start streaming for 30 minutes | `/start 60` |
| `/status` | Current streaming status | `/status` |
| `/health` | System health check | `/health` |
| `/stats` | Streaming statistics | `/stats` |
| `/next` | Skip to next video | `/next` |
| `/ad` | Insert advertisement | `/ad` |
| `/stop` | Stop streaming | `/stop` |

## 🏗️ **Project Structure**

```
discord-youtube-streamer/
├── 📄 README.md                    # This file
├── 📄 LICENSE                      # MIT License
├── 📄 .gitignore                   # Git ignore rules
├── 📄 requirements.txt             # Basic dependencies
├── 📄 enhanced_requirements.txt    # Enhanced system dependencies
│
├── 🎮 Core Files
├── 📄 discord_streamer.py          # Main Discord bot (link submission)
├── 📄 enhanced_multi_playlist_streamer.py  # Main streaming system
├── 📄 enhanced_youtube_streamer.py # Enhanced version
│
├── ⚙️ Configuration
├── 📄 config.json                  # Basic configuration
├── 📄 enhanced_config.json         # Enhanced configuration
├── 📄 enhanced_multi_config.json   # Multi-playlist configuration
├── 📄 discord_streamer_config.json # Discord-specific config
│
├── 🔧 Setup & Installation
├── 📄 setup.sh                     # Shell setup script
├── 📄 enhanced_installer.py        # Enhanced installer
├── 📄 enhanced_multi_installer.py  # Multi-playlist installer
├── 📄 quick_start.py               # Quick start wizard
│
├── 🧪 Testing & Monitoring
├── 📄 enhanced_test_suite.py       # Comprehensive test suite
├── 📄 enhanced_health_monitor.py   # Real-time monitoring system
├── 📄 enhanced_maintenance.py      # Automated maintenance
├── 📄 test_discord_setup.py        # Discord setup tester
├── 📄 validate_discord_config.py   # Configuration validator
├── 📄 test_telegram_bot.py         # Telegram bot tester
│
├── 📚 Documentation
├── 📄 TELEGRAM_INTEGRATION_GUIDE.md # Telegram setup guide
├── 📄 DISCORD_LINK_SUBMISSION_SETUP.md # Discord setup
├── 📄 DISCORD_COMMANDS_REFERENCE.md # Command reference
├── 📄 ENHANCEMENT_SUMMARY.md       # Feature summary
├── 📄 FILE_STRUCTURE.md            # File documentation
│
└── 📊 Legacy Files
    ├── 📄 youtube_stream_bot.py     # Original bot
    ├── 📄 enhanced_multi_config.json # Legacy config
    └── 📄 deployment_manager.py     # Deployment utilities
```

## 🛠️ **Configuration Guide**

### Discord Bot Configuration
```json
{
  "discord": {
    "token": "YOUR_DISCORD_BOT_TOKEN",
    "application_id": "YOUR_APP_ID",
    "status": "online",
    "activity": "🎬 Streaming YouTube Content"
  },
  "voice_channels": {
    "default_channel_id": "YOUR_VOICE_CHANNEL_ID",
    "auto_join": true
  }
}
```

### Multi-Playlist Configuration
```json
{
  "youtube": {
    "playlist_configs": [
      {
        "name": "Main Content",
        "playlist_id": "PLnAweRQQBs3zcLjIfFUfWSc-_uslTbeBL",
        "content_type": "regular",
        "priority": 5,
        "weight": 3.0,
        "enabled": true
      }
    ]
  }
}
```

### Telegram Configuration
```json
{
  "telegram": {
    "enabled": true,
    "bot_token": "YOUR_BOT_TOKEN",
    "chat_id": "YOUR_CHAT_ID",
    "notification_settings": {
      "stream_start": true,
      "stream_stop": true,
      "errors": true,
      "daily_summary": true
    }
  }
}
```

## 🔧 **Advanced Features**

### **Intelligent Content Scheduling**
- **Priority-based Rotation**: Higher priority playlists play more frequently
- **Weight-based Selection**: Content selection based on configurable weights
- **Minimum Interval Enforcement**: Prevent content type repetition
- **Maximum Consecutive Limits**: Avoid content flooding

### **Auto-Advertisement System**
- **Pre-roll Ads**: Before streaming starts
- **Mid-roll Ads**: Every N videos (configurable)
- **Post-roll Ads**: After streaming ends
- **Smart Placement**: Avoid ads during long content

### **Performance Optimization**
- **Intelligent Caching**: TTL-based caching for API responses
- **Database Optimization**: WAL mode with proper indexing
- **Resource Monitoring**: CPU, memory, and disk usage tracking
- **Parallel Processing**: Concurrent video downloads and processing

### **Security Features**
- **Rate Limiting**: Comprehensive rate limiting for all operations
- **Input Validation**: Sanitization of all user inputs
- **Permission System**: Role-based access control
- **Token Encryption**: Optional encryption for sensitive tokens

## 🧪 **Testing & Quality Assurance**

### **Comprehensive Test Suite**
```bash
# Run full test suite
python enhanced_test_suite.py

# Test Discord setup
python test_discord_setup.py

# Test Telegram integration
python test_telegram_bot.py

# Validate configuration
python validate_discord_config.py
```

### **System Monitoring**
- **Real-time Health Checks**: Automated system monitoring
- **Performance Metrics**: Detailed performance tracking
- **Error Recovery**: Automatic error detection and recovery
- **Log Analysis**: Comprehensive logging with rotation

## 🚀 **Deployment Options**

### **Local Deployment**
1. Clone repository
2. Install dependencies
3. Configure settings
4. Run the bot

### **Docker Deployment**
```bash
# Build container
docker build -t discord-streamer .

# Run container
docker run -d --name discord-streamer discord-streamer
```

### **Cloud Deployment**
- **VPS**: Deploy on DigitalOcean, Linode, or AWS
- **Heroku**: Easy deployment with Heroku app
- **Railway**: Simple cloud deployment
- **Docker**: Container deployment anywhere

## 📊 **System Requirements**

### **Minimum Requirements**
- **CPU**: 1 core, 1.5GHz
- **RAM**: 1GB
- **Storage**: 2GB
- **Network**: 10 Mbps

### **Recommended Requirements**
- **CPU**: 2+ cores, 2.5GHz+
- **RAM**: 2GB+
- **Storage**: 5GB+ SSD
- **Network**: 25 Mbps+

### **Dependencies**
- **Python 3.9+**
- **FFmpeg** (for audio processing)
- **Discord.py** (Discord integration)
- **yt-dlp** (YouTube video extraction)
- **Flask** (web dashboard)
- **SQLAlchemy** (database)
- **Telebot** (Telegram integration)

## 🤝 **Contributing**

1. **Fork the repository**
2. **Create feature branch**: `git checkout -b feature/amazing-feature`
3. **Commit changes**: `git commit -m 'Add amazing feature'`
4. **Push to branch**: `git push origin feature/amazing-feature`
5. **Open Pull Request**

### **Development Setup**
```bash
# Clone your fork
git clone https://github.com/yourusername/discord-youtube-streamer.git

# Install development dependencies
pip install -e .[dev]

# Run tests
pytest tests/

# Check code quality
flake8 .
black .
```

## 📝 **Changelog**

### **v2.0.0** - Enterprise Release
- ✅ Multi-playlist streaming system
- ✅ Interactive Discord UI (buttons, modals, dropdowns)
- ✅ Telegram remote control integration
- ✅ Real-time web dashboard
- ✅ AI-powered content scoring
- ✅ Automated maintenance system
- ✅ Comprehensive error handling
- ✅ Performance optimizations

### **v1.0.0** - Initial Release
- ✅ Basic Discord bot functionality
- ✅ YouTube streaming
- ✅ Link submission system
- ✅ Basic Discord commands

## 🐛 **Troubleshooting**

### **Common Issues**

**Bot doesn't respond to commands:**
- Verify bot token is correct in configuration
- Ensure bot has necessary permissions in Discord
- Check that the bot is running and connected

**No audio in voice channel:**
- Install FFmpeg on your system
- Check that voice channel has bot permissions
- Verify Discord bot has "Speak" permission

**Telegram bot not working:**
- Verify bot token is valid
- Check chat ID is correct
- Ensure Telegram integration is enabled

**Performance issues:**
- Monitor system resources with health checks
- Adjust cache settings in configuration
- Consider upgrading hardware

### **Debug Commands**
```bash
# Check system health
python -c "from enhanced_health_monitor import HealthMonitor; HealthMonitor().check_all()"

# Validate configuration
python validate_discord_config.py

# Test database connection
python -c "from enhanced_multi_playlist_streamer import MultiPlaylistStreamer; s = MultiPlaylistStreamer()"
```

## 📄 **License**

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 **Acknowledgments**

- **Discord.py** - Python Discord API wrapper
- **yt-dlp** - YouTube video downloader
- **FFmpeg** - Multimedia framework
- **Flask** - Web framework
- **SQLAlchemy** - Python SQL toolkit

## 📞 **Support**

- **Issues**: [GitHub Issues](https://github.com/yourusername/discord-youtube-streamer/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/discord-youtube-streamer/discussions)
- **Documentation**: [Wiki](https://github.com/yourusername/discord-youtube-streamer/wiki)

---

<div align="center">

**[🚀 Get Started](#-quick-start)** • **[📖 Documentation](#-documentation)** • **[🤝 Contribute](#-contributing)** • **[🐛 Report Bug](https://github.com/yourusername/discord-youtube-streamer/issues)** • **[💬 Support](https://github.com/yourusername/discord-youtube-streamer/discussions)**

Made with ❤️ by MiniMax Agent

</div>