# YouTube 24-Hour Livestream Automation System

**Author**: MiniMax Agent  
**Created**: 2025-11-05

A comprehensive, production-ready system for creating autonomous 24-hour YouTube livestreams using videos from any YouTube channel or playlist. This system includes real-time overlays, bot controls, health monitoring, and automatic recovery features.

## 🌟 Features

### Core Functionality
- ✅ **Automated Playlist Streaming**: Fetch and stream all videos from YouTube playlists
- ✅ **24/7 Continuous Operation**: Loop videos indefinitely for continuous streaming
- ✅ **Real-time Overlays**: Dynamic logos, timestamps, and "Now Playing" information
- ✅ **High Quality Encoding**: 1080p60 streaming with optimized FFmpeg settings
- ✅ **Bot Controls**: Telegram bot for remote stream management

### Advanced Features
- 🔄 **Auto-Recovery**: Automatically restart on failures or network issues
- 📊 **Health Monitoring**: Disk space, memory, and process monitoring
- 🚨 **Alert System**: Discord notifications for system issues
- 🔍 **New Content Detection**: Automatically detect and add new playlist videos
- 🎯 **Quality Control**: Smart video selection and caching
- ⚡ **Performance Optimization**: Efficient resource usage and buffering

### Bot Commands
- `/start [hours]` - Start streaming for specified duration (default: 24 hours)
- `/stop` - Stop the current stream
- `/status` - View current streaming status and statistics
- `/health` - Check system health and resource usage
- `/queue` - View video queue and playlist information

## 🚀 Quick Start

### Prerequisites
- Linux server/VPS with at least 2GB RAM
- YouTube account with streaming enabled
- Telegram account (optional, for bot controls)

### 1. Installation

```bash
# Clone or download the system files
git clone <repository-url>
cd youtube-livestream-system

# Run the setup script
chmod +x setup.sh
./setup.sh

# Verify installation
./verify_setup.sh
```

### 2. Configuration

Edit `config.json` with your settings:

```json
{
  "youtube": {
    "stream_key": "YOUR_YOUTUBE_STREAM_KEY_HERE"
  },
  "bot": {
    "token": "YOUR_TELEGRAM_BOT_TOKEN_HERE",
    "chat_id": "YOUR_CHAT_ID_HERE"
  },
  "playlist": {
    "url": "YOUR_PLAYLIST_URL_HERE"
  }
}
```

### 3. Get YouTube Stream Key

1. Go to [YouTube Studio](https://studio.youtube.com)
2. Click "Go Live" 
3. Create a new stream
4. Copy the "Stream key" from Stream Settings
5. Update `config.json` with your stream key

### 4. Set Up Telegram Bot (Optional)

1. Create a new bot with [@BotFather](https://t.me/BotFather)
2. Get your bot token and chat ID
3. Update `config.json` with the bot settings

### 5. Start Streaming

```bash
./start_streamer.sh
```

## 📋 Configuration Options

### YouTube Settings
```json
{
  "youtube": {
    "stream_key": "your-stream-key",
    "rtmp_url": "rtmp://a.rtmp.youtube.com/live2/",
    "stream_quality": "1080p60",
    "video_codec": "libx264",
    "audio_codec": "aac",
    "max_bitrate": "6000k",
    "buffer_size": "12000k"
  }
}
```

### Bot Configuration
```json
{
  "bot": {
    "token": "your-bot-token",
    "chat_id": "your-chat-id",
    "allowed_users": ["user_id_1", "user_id_2"],
    "webhook_url": ""
  }
}
```

### Stream Settings
```json
{
  "stream": {
    "target_duration_hours": 24,
    "overlay_enabled": true,
    "logo_position": "bottom-right",
    "timestamp_enabled": true,
    "now_playing_enabled": true,
    "loop_videos": true
  }
}
```

### Monitoring Configuration
```json
{
  "monitoring": {
    "discord_webhook": "https://discord.com/api/webhooks/...",
    "disk_space_threshold": 10,
    "health_check_interval": 60,
    "auto_restart": true,
    "error_threshold": 10
  }
}
```

## 🎨 Customization

### Adding Custom Overlays

1. **Logo Overlay**: Add your logo to `overlays/logo.png`
2. **Custom Fonts**: Place font files in the system fonts directory
3. **Text Overlays**: Modify the overlay filters in `youtube_stream_bot.py`

### Overlay Positions
- `top-left` - Top left corner
- `top-right` - Top right corner  
- `bottom-left` - Bottom left corner
- `bottom-right` - Bottom right corner (default)

### Creating Custom Overlays

Use ImageMagick or any graphics software to create overlays:

```bash
# Create a simple logo overlay
convert -size 200x100 xc:transparent \
    -pointsize 30 \
    -fill white \
    -gravity center \
    -annotate +0+0 "YOUR LOGO" \
    overlays/logo.png

# Create a transparent overlay with rounded corners
convert -size 400x100 xc:blue \
    -alpha set \
    -channel RGBA \
    -fill white \
    -draw "roundrectangle 0,0 400,100 10,10" \
    overlays/notification.png
```

## 🔧 Advanced Usage

### Command Line Options

The FFmpeg builder provides various streaming modes:

```bash
# Basic streaming
python ffmpeg_builder.py --mode basic --input video.mp4 --stream-key YOUR_KEY

# Streaming with overlays
python ffmpeg_builder.py --mode overlay \
    --input video.mp4 \
    --logo overlays/logo.png \
    --text "Now Playing: Video Title" \
    --stream-key YOUR_KEY

# Test stream (built-in test pattern)
python ffmpeg_builder.py --mode test --stream-key YOUR_KEY

# Transcode video for optimal streaming
python ffmpeg_builder.py --mode transcode --input video.mp4 --output optimized.mp4
```

### System Service Installation

For production deployment, install as a system service:

```bash
# Copy service file
sudo cp youtube-streamer.service /etc/systemd/system/

# Edit service file with your paths
sudo nano /etc/systemd/system/youtube-streamer.service

# Enable and start service
sudo systemctl enable youtube-streamer
sudo systemctl start youtube-streamer

# Check status
sudo systemctl status youtube-streamer
```

### Health Monitoring

The system includes comprehensive health monitoring:

```python
# Check system health
health = streamer.health_check()
print(f"System status: {health['status']}")
print(f"Disk space: {health['checks']['disk_space']['free_gb']} GB")
print(f"Memory: {health['checks']['memory']['used_percent']}%")
print(f"FFmpeg: {'Running' if health['checks']['ffmpeg']['running'] else 'Stopped'}")
```

### Discord Integration

Set up Discord notifications:

1. Create a Discord webhook in your server
2. Add the webhook URL to `config.json`
3. Enable Discord notifications in monitoring settings

## 📊 Monitoring and Logs

### Log Locations
- Main logs: `./logs/streamer_YYYYMMDD_HHMMSS.log`
- System logs: Check with `journalctl -u youtube-streamer`

### Health Check Endpoints
- `/health` - System health status
- `/status` - Streaming status
- `/metrics` - Performance metrics (if enabled)

### Log Analysis

```bash
# Monitor real-time logs
tail -f logs/streamer_*.log

# Check for errors
grep "ERROR" logs/streamer_*.log

# View streaming statistics
grep "Streaming video" logs/streamer_*.log
```

## 🚨 Troubleshooting

### Common Issues

#### Stream Not Starting
```bash
# Check YouTube stream key
# Verify FFmpeg installation
ffmpeg -version

# Test stream key
python ffmpeg_builder.py --mode test --stream-key YOUR_KEY
```

#### Bot Not Responding
```bash
# Verify bot token
curl -X GET "https://api.telegram.org/botYOUR_BOT_TOKEN/getMe"

# Check bot permissions
# Ensure bot is added to your chat
```

#### High Resource Usage
```bash
# Monitor system resources
htop
df -h  # Disk usage
free -h  # Memory usage

# Check for memory leaks
ps aux | grep youtube_stream_bot
```

#### FFmpeg Errors
```bash
# Check FFmpeg logs
journalctl -u youtube-streamer -f

# Test individual components
ffmpeg -f lavfi -i testsrc2=duration=5:size=1920x1080:rate=30 -c:v libx264 -f flv rtmp://test
```

### Performance Optimization

#### Memory Management
```json
{
  "performance": {
    "memory_limit_mb": 2048,
    "cpu_limit_percent": 80,
    "max_concurrent_streams": 1,
    "cache_cleanup_interval": 3600
  }
}
```

#### Disk Space Management
- Set appropriate disk space thresholds
- Enable automatic cache cleanup
- Monitor video download sizes

#### Network Optimization
- Use wired internet connection for stability
- Ensure sufficient upload bandwidth (5+ Mbps for 1080p)
- Configure QoS if multiple streams

## 🔒 Security Considerations

### Stream Key Protection
- Never share your YouTube stream key
- Use environment variables for sensitive data
- Consider stream key rotation

### Bot Security
```json
{
  "security": {
    "allowed_users": ["user_id_1", "user_id_2"],
    "max_commands_per_minute": 10,
    "require_auth_for_commands": true
  }
}
```

### File Permissions
```bash
# Set appropriate permissions
chmod 600 config.json
chmod +x *.sh
chmod +x youtube_stream_bot.py
```

## 📈 Scaling and Production

### Load Balancing
For multiple streams, consider:
- Separate processes for each stream
- Resource allocation per stream
- Queue management systems

### Database Integration
For playlist management:
- Store video metadata in database
- Implement caching layer
- Add search and filtering

### CDN and Edge Computing
- Use CDN for video delivery
- Implement edge caching
- Optimize for global audiences

## 🛠 Development and Contribution

### Code Structure
```
youtube-livestream-system/
├── youtube_stream_bot.py      # Main application
├── ffmpeg_builder.py          # FFmpeg utilities
├── config.json               # Configuration
├── requirements.txt          # Dependencies
├── setup.sh                 # Installation script
├── overlays/                # Overlay assets
├── logs/                    # Log files
├── cached_videos/           # Downloaded videos
└── scripts/                 # Utility scripts
```

### Adding New Features
1. Fork the repository
2. Create feature branch
3. Add tests for new functionality
4. Update documentation
5. Submit pull request

### Testing
```bash
# Run tests
python -m pytest tests/

# Test with dry run
python youtube_stream_bot.py --dry-run

# Test FFmpeg commands
python ffmpeg_builder.py --mode test --dry-run
```

## 📚 API Reference

### YouTubeStreamer Class

```python
# Initialize streamer
streamer = YouTubeStreamer("config.json")

# Start streaming
streamer.start_streaming(target_duration=24*3600)  # 24 hours

# Stop streaming
streamer.stop_streaming()

# Get status
status = streamer.get_status()
print(f"Streaming: {status['is_streaming']}")
print(f"Uptime: {status['uptime_formatted']}")

# Health check
health = streamer.health_check()
print(f"Status: {health['status']}")
```

### FFmpegBuilder Class

```python
# Initialize builder
builder = FFmpegStreamBuilder("config.json")

# Build streaming command
cmd = builder.build_overlay_stream_cmd(
    "video.mp4", 
    "stream_key", 
    "logo.png", 
    "Now Playing: Video Title"
)

# Execute command
success = builder.execute_command(cmd, dry_run=False)
```

## 📞 Support

For support and questions:
1. Check this README for common solutions
2. Review log files for error messages
3. Test individual components
4. Open an issue with detailed error logs

## 📄 License

This project is created by MiniMax Agent. Use according to your needs and requirements.

---

**Happy Streaming! 🎬🚀**

For updates and additional features, check the repository regularly or create custom modifications based on your specific requirements.