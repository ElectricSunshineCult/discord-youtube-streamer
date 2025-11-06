# 📱 Telegram Integration Guide

The Telegram integration in your Discord bot system provides a **remote control interface** for managing your YouTube streaming from anywhere using Telegram.

## 🎯 **What It Does**

- **Remote Control**: Start/stop streams, skip videos, insert ads
- **Real-time Monitoring**: Check system health, streaming status, statistics
- **Notifications**: Automatic alerts for stream starts/stops and errors
- **Mobile Access**: Control everything from your phone via Telegram

## 🔧 **Setup Instructions**

### **Step 1: Create Your Telegram Bot**

1. **Contact @BotFather on Telegram**
   ```
   Message: /newbot
   Bot Name: Your Discord Streamer Bot
   Username: your_streamer_bot (must end with "bot")
   ```

2. **Save Your Bot Token**
   - @BotFather will provide a token like: `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`
   - Keep this token secure!

3. **Get Your Chat ID**
   - Start a chat with your bot (send `/start`)
   - Visit: `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates`
   - Find `"chat":{"id":123456789}` in the response
   - The number `123456789` is your Chat ID

### **Step 2: Configure the Bot**

Edit `enhanced_multi_config.json`:
```json
{
  "telegram": {
    "enabled": true,
    "bot_token": "123456789:ABCdefGHIjklMNOpqrsTUVwxyz",
    "chat_id": "123456789",
    "admin_users": ["123456789"],
    "notification_settings": {
      "stream_start": true,
      "stream_stop": true,
      "errors": true,
      "daily_summary": true
    }
  }
}
```

### **Step 3: Test Your Setup**

```bash
python test_telegram_bot.py
```

## 📋 **Available Commands**

| Command | Description | Example |
|---------|-------------|---------|
| `/start` | Show help and available commands | `/start` |
| `/start 30` | Start streaming for 30 minutes | `/start 60` |
| `/stop` | Stop current streaming session | `/stop` |
| `/status` | Show current streaming status | `/status` |
| `/playlists` | List all configured playlists | `/playlists` |
| `/next` | Skip to next video | `/next` |
| `/ad` | Insert advertisement immediately | `/ad` |
| `/config` | Show current configuration | `/config` |
| `/health` | System health check | `/health` |
| `/stats` | Streaming statistics | `/stats` |

## 📊 **Status Messages**

When you request status, you'll see something like:

```
🎬 Multi-Playlist YouTube Streamer
Status: 🟢 LIVE STREAMING

📺 Current Video:
• Title: Your Amazing Video
• Duration: 3:45 / 8:30
• Source: Main Content Playlist

📊 Live Statistics:
• Stream Uptime: 2h 15m
• Total Videos Played: 45
• Peak Viewers: 127
• Queue Length: 12

🔧 System Health:
• CPU: 15%
• Memory: 68%
• Disk: 45%
• Network: 950 kbps

🔗 Connected Systems:
• Discord Bot: ✅ Connected
• Web Dashboard: ✅ Active (port 8080)
• YouTube API: ✅ Working
• Video Processing: ✅ Normal
```

## 🚨 **Automatic Notifications**

The bot sends automatic notifications for:

- **Stream Start**: When you start streaming
- **Stream Stop**: When streaming ends
- **Errors**: System errors and issues
- **Daily Summary**: Optional daily statistics (if enabled)

## 🔄 **How It Works**

### **Architecture**
```
Telegram App ←→ Telegram Bot ←→ Discord Bot ←→ YouTube Stream
     ↓                ↓              ↓             ↓
  User Commands   Message Handler  Discord.py    YouTube API
     ↓                ↓              ↓             ↓
  Remote Control  Python Thread   Voice Stream   FFmpeg
```

### **Threading Model**
- Telegram bot runs in a separate thread
- Non-blocking - doesn't interfere with Discord operations
- Handles multiple commands simultaneously
- Graceful error handling and recovery

### **Security Features**
- Bot token encryption (if enabled in security settings)
- Rate limiting to prevent spam
- Admin-only commands for sensitive operations
- Input validation and sanitization

## 🛠️ **Advanced Configuration**

### **Notification Settings**
```json
"notification_settings": {
  "stream_start": true,      // Notify when stream starts
  "stream_stop": true,       // Notify when stream stops
  "errors": true,            // Notify on system errors
  "daily_summary": false     // Send daily statistics
}
```

### **Admin Users**
```json
"admin_users": ["123456789", "987654321"]
```
Add specific Telegram user IDs who can access admin commands.

### **Security Settings**
```json
"authentication": {
  "telegram_bot": true,      // Require bot authentication
  "admin_commands": true     // Require admin role for sensitive commands
}
```

## 🐛 **Troubleshooting**

### **Common Issues**

**Bot doesn't respond:**
- Check bot token is correct
- Ensure Telegram bot is enabled in config
- Verify chat ID is correct

**Permission denied errors:**
- Make sure the bot is started as your Telegram username
- Check admin_users list if configured

**Commands not working:**
- Verify bot token has necessary permissions
- Check system is running (bot won't respond if Discord bot is offline)

**No notifications:**
- Check notification_settings in config
- Ensure bot has permission to send messages to your chat

### **Debug Commands**

Test your setup:
```bash
# Test configuration
python test_telegram_bot.py

# Test bot connectivity
curl "https://api.telegram.org/bot<YOUR_TOKEN>/getMe"

# Test message sending
curl -X GET "https://api.telegram.org/bot<YOUR_TOKEN>/sendMessage?chat_id=<CHAT_ID>&text=Test"
```

## 🔗 **Integration with Discord**

The Telegram bot complements Discord functionality:

- **Discord**: Voice streaming, community features, interactive controls
- **Telegram**: Remote monitoring, mobile access, system administration

Both can run simultaneously without conflicts!

## 📱 **Mobile Usage Tips**

1. **Use /status frequently** to monitor your stream
2. **Start long streams** with `/start 120` (2 hours) for mobile use
3. **Monitor with /health** to catch issues early
4. **Use /stats** to see streaming performance

## 🚀 **Next Steps**

1. Configure your bot token and chat ID
2. Test with `python test_telegram_bot.py`
3. Start your Discord bot system
4. Use `/status` in Telegram to verify everything works
5. Try streaming commands like `/start 10`

Enjoy your mobile-controlled YouTube streaming system! 🎮✨