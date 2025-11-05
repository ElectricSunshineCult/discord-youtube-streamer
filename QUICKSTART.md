# YouTube 24-Hour Livestream System - Quick Start Guide

**Target Playlist**: https://www.youtube.com/watch?v=1kxx29S8tGM&list=PLnAweRQQBs3zcLjIfFUfWSc-_uslTbeBL&pp=gAQB0gcJCbAEOCosWNin

## 🚀 5-Minute Setup

### Step 1: Installation
```bash
# Make scripts executable
chmod +x setup.sh auto_restart.sh *.py

# Run setup
./setup.sh
```

### Step 2: Configuration
Edit `config.json` and add your settings:

```json
{
  "youtube": {
    "stream_key": "YOUR-YOUTUBE-STREAM-KEY-HERE"
  },
  "bot": {
    "token": "YOUR-TELEGRAM-BOT-TOKEN",
    "chat_id": "YOUR-CHAT-ID"
  }
}
```

### Step 3: Get YouTube Stream Key
1. Go to [YouTube Studio](https://studio.youtube.com)
2. Click "Go Live" → "Create Live Stream"
3. Copy the Stream Key from "Stream Settings"
4. Update `config.json` with the stream key

### Step 4: Start Streaming
```bash
# Start with auto-restart monitoring
./auto_restart.sh start

# OR start directly
python3 youtube_stream_bot.py
```

## 🎮 Bot Commands (Optional)

If you set up the Telegram bot:

- `/start 24` - Stream for 24 hours
- `/start 2` - Stream for 2 hours  
- `/stop` - Stop streaming
- `/status` - Check stream status
- `/health` - System health check
- `/queue` - View video queue

## 📊 Monitoring

### System Health
```bash
# Check system status
./auto_restart.sh status

# Run health check
python3 system_monitor.py --once

# Monitor real-time
python3 system_monitor.py --daemon
```

### System Maintenance
```bash
# Quick cleanup
python3 maintenance.py --quick

# Full maintenance
python3 maintenance.py --full

# Just clean logs
python3 maintenance.py --cleanup-logs
```

## 🎬 Streaming Modes

### Test Stream (Built-in)
```bash
# Test without real videos
python3 ffmpeg_builder.py --mode test --stream-key YOUR_KEY
```

### Basic Streaming
```bash
# Stream single video
python3 ffmpeg_builder.py --mode basic --input video.mp4 --stream-key YOUR_KEY
```

### Streaming with Overlays
```bash
# Add logo and text overlays
python3 ffmpeg_builder.py --mode overlay --input video.mp4 --logo overlays/logo.png --text "Your Stream Title" --stream-key YOUR_KEY
```

## 🔧 Troubleshooting

### Stream Not Starting
```bash
# Check system setup
./verify_setup.sh

# Test stream key
python3 ffmpeg_builder.py --mode test --stream-key YOUR_KEY

# Check logs
tail -f logs/streamer_*.log
```

### High Resource Usage
```bash
# Monitor system resources
./auto_restart.sh status

# Clean up disk space
python3 maintenance.py --cleanup-logs
python3 maintenance.py --cleanup-temp
```

### Bot Not Responding
```bash
# Test bot token
curl -X GET "https://api.telegram.org/botYOUR_BOT_TOKEN/getMe"

# Check bot configuration
grep -A 5 "bot" config.json
```

## 📈 Production Deployment

### System Service (Recommended)
```bash
# Install as system service
sudo cp youtube-streamer.service /etc/systemd/system/
sudo systemctl enable youtube-streamer
sudo systemctl start youtube-streamer

# Check status
sudo systemctl status youtube-streamer
```

### Auto-Restart Monitoring
```bash
# Start with auto-restart (recommended for production)
./auto_restart.sh start

# Monitor manually
./auto_restart.sh monitor

# Check status anytime
./auto_restart.sh status
```

## 🎯 Advanced Features

### Custom Overlays
1. Add your logo to `overlays/logo.png`
2. Edit `config.json` to configure overlay position and text
3. Restart the streamer

### Discord Notifications
1. Create Discord webhook in your server
2. Add webhook URL to `config.json` under `monitoring.discord_webhook`
3. System will send alerts for health issues

### New Content Detection
- System automatically checks for new playlist videos every hour
- New videos are added to the queue automatically
- No manual intervention required

## 🛡️ Security Tips

1. **Never share your stream key**
2. **Use environment variables for sensitive data**
3. **Set up user restrictions in bot config**
4. **Regular backups with `maintenance.py --backup`**
5. **Monitor disk space regularly**

## 📋 System Components

| Component | Purpose | File |
|-----------|---------|------|
| Main Streamer | Core automation | `youtube_stream_bot.py` |
| FFmpeg Builder | Streaming utilities | `ffmpeg_builder.py` |
| System Monitor | Health monitoring | `system_monitor.py` |
| Maintenance | Cleanup & optimization | `maintenance.py` |
| Auto-Restart | Service management | `auto_restart.sh` |
| Setup | Installation | `setup.sh` |

## 📞 Support

If you encounter issues:

1. Check logs: `tail -f logs/streamer_*.log`
2. Run diagnostics: `python3 maintenance.py --diagnostics`
3. Check system health: `./auto_restart.sh status`
4. Verify configuration: `python3 ffmpeg_builder.py --mode test`

---

**Ready to stream 24/7! 🎬🚀**

For detailed documentation, see `README.md`