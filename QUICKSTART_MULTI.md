# Quick Start Guide - Multi-Playlist YouTube Streamer

## 🚀 Getting Started in 5 Minutes

### Step 1: Install the System
```bash
python enhanced_installer_multi.py --interactive
```

### Step 2: Configure Your Playlists

Edit `enhanced_multi_config.json`:

```json
{
  "youtube": {
    "stream_key": "YOUR_YOUTUBE_STREAM_KEY",
    "playlist_configs": [
      {
        "name": "My Main Videos",
        "playlist_id": "PLxxxxxxxxxxxxxxxx",
        "content_type": "regular",
        "priority": 5,
        "weight": 3.0,
        "enabled": true
      },
      {
        "name": "Advertisements",
        "playlist_id": "",
        "content_type": "advertisement",
        "priority": 8,
        "weight": 0.5,
        "enabled": true
      }
    ]
  }
}
```

### Step 3: Add Multiple Playlists

Use the web dashboard or bot commands to add more playlists:

**Via Web Dashboard (http://localhost:8080):**
1. Go to Playlists tab
2. Click "Add Playlist"
3. Configure your settings

**Via Telegram Bot (if configured):**
```
/add_playlist PLxxxxxxxx My Channel Content regular 5 3.0
/add_playlist PLyyyyyyyy Ads Playlist advertisement 8 0.5
/add_playlist PLzzzzzzzz Promos promo 6 0.3
```

### Step 4: Start Streaming

```bash
./start_streamer.sh
```

### Step 5: Monitor and Control

- **Web Dashboard**: http://localhost:8080
- **Telegram Bot**: Use `/status`, `/start`, `/stop`, `/ad`
- **Interactive CLI**: Choose option 1 to start streaming

## 🎯 Content Type Examples

### 1. Regular Content Playlist
```json
{
  "name": "My Main Videos",
  "playlist_id": "PLnAweRQQBs3zcLjIfFUfWSc-_uslTbeBL",
  "content_type": "regular",
  "priority": 5,
  "weight": 3.0,
  "min_interval_minutes": 0,
  "max_consecutive": 5
}
```

### 2. Advertisement Playlist
```json
{
  "name": "Custom Ads",
  "playlist_id": "PLcustom_ads_playlist_id",
  "content_type": "advertisement",
  "priority": 8,
  "weight": 0.5,
  "min_interval_minutes": 15,
  "max_consecutive": 1
}
```

### 3. Auto-Generated Ads
```json
{
  "name": "Auto Ads",
  "playlist_id": "",  // Empty = auto-generate
  "content_type": "advertisement",
  "priority": 8,
  "weight": 0.5,
  "min_interval_minutes": 10,
  "max_consecutive": 1
}
```

### 4. Promotional Content
```json
{
  "name": "Channel Promos",
  "playlist_id": "PLpromo_videos_id",
  "content_type": "promo",
  "priority": 6,
  "weight": 0.3,
  "min_interval_minutes": 45,
  "max_consecutive": 1
}
```

## 📊 Understanding the Scheduling

### Priority System (1-10)
- **10**: Highest priority (channel intros, emergency content)
- **8-9**: High priority (advertisements, important promos)
- **5-7**: Medium priority (regular content, intermissions)
- **1-4**: Low priority (filler content, background)

### Weight System (0.1-10.0)
- **3.0+**: Frequent playback (main content)
- **1.0-2.9**: Normal frequency
- **0.5-0.9**: Less frequent (ads, promos)
- **0.1-0.4**: Rare playback (intros, special content)

### Timing Constraints
- **min_interval_minutes**: Minimum time between same content type
- **max_consecutive**: Maximum videos of same type in a row

## 🎮 Control Commands

### Web Dashboard
- **Start Stream**: Begin streaming with optional duration
- **Stop Stream**: End current streaming session
- **Skip Video**: Jump to next video in queue
- **Insert Ad**: Force advertisement insertion

### Telegram Bot
- `/start 120` - Stream for 2 hours
- `/stop` - Stop streaming
- `/status` - Check current status
- `/playlists` - List all configured playlists
- `/ad` - Insert advertisement now
- `/next` - Skip to next video
- `/health` - System health check

### Interactive CLI
```
1. Start streaming
2. Stop streaming  
3. Show status
4. Add playlist
5. Show playlists
6. Show statistics
7. Health check
8. Add advertisement
```

## 🔧 Advanced Configuration

### Advertisement Settings
```json
"scheduler": {
  "pre_roll_ad": true,
  "mid_roll_frequency": 4,    // Every 4 videos
  "post_roll_ad": true,
  "min_gap_between_ads_minutes": 10
}
```

### Peak Hours Optimization
```json
"scheduler": {
  "peak_hours_multiplier": 1.5,    // Boost content during peak
  "off_peak_hours_multiplier": 0.8  // Reduce content off-peak
}
```

### Performance Tuning
```json
"performance": {
  "parallel_downloads": 3,
  "download_timeout_seconds": 300,
  "optimize_for_bandwidth": true
}
```

## 📈 Monitoring Your Stream

### Key Metrics to Watch
- **Streaming Status**: Live, Stopped, Error
- **Current Video**: What's playing now
- **Content Distribution**: Balance of different content types
- **System Health**: CPU, Memory, Disk usage
- **Queue Status**: Upcoming content

### Common Issues & Solutions

**Issue**: No videos playing
- Check playlist IDs are correct
- Verify YouTube API key is valid
- Ensure playlists are public or accessible

**Issue**: Stream not starting
- Verify YouTube stream key
- Check FFmpeg installation
- Review system resources

**Issue**: Wrong content order
- Adjust priority and weight values
- Check min_interval_minutes settings
- Review max_consecutive limits

**Issue**: Too many/few ads
- Adjust advertisement weight and frequency
- Modify min_interval_minutes for ads
- Check ad playlist configuration

## 🎯 Pro Tips

### Content Scheduling
1. **High-priority content** (8-10) plays more frequently
2. **High-weight content** (2.0+) appears more often in rotation
3. **Min interval** prevents content fatigue
4. **Max consecutive** avoids viewer annoyance

### Advertisement Strategy
1. **Pre-roll ads** capture attention at stream start
2. **Mid-roll ads** maintain engagement without disruption
3. **Post-roll ads** encourage subscriptions and return visits
4. **Auto-generated ads** ensure consistent messaging

### Performance Optimization
1. Use **parallel downloads** for faster content loading
2. Enable **Redis caching** for better performance
3. Monitor **system resources** during peak usage
4. Configure **auto-restart** for reliability

### Multi-Playlist Best Practices
1. **Start with 2-3 playlists** (main content + ads + promos)
2. **Test scheduling** with short sessions first
3. **Monitor content balance** in dashboard analytics
4. **Adjust weights** based on viewer engagement
5. **Use different content types** strategically

## 🔄 Adding More Playlists

### Via Dashboard
1. Navigate to "Playlists" tab
2. Click "Add Playlist"
3. Enter playlist details
4. Configure scheduling parameters
5. Save and reload

### Via Bot Command
```
/add_playlist PLnew_playlist_id "New Content Series" regular 6 2.5
/add_playlist PLanother_id "Seasonal Promos" promo 7 0.8
```

### Via Configuration File
Add new entries to `enhanced_multi_config.json`:
```json
{
  "name": "Seasonal Content",
  "playlist_id": "PLseasonal_123",
  "content_type": "promo",
  "priority": 7,
  "weight": 0.8,
  "enabled": true
}
```

## 📱 Mobile Access

The web dashboard is fully responsive and works on mobile devices:
- Monitor streaming status on-the-go
- Control stream with mobile interface
- View analytics and performance metrics
- Manage playlists from phone/tablet

## 🎉 You're Ready!

Your enhanced multi-playlist YouTube streamer is now configured and ready to provide 24/7 automated streaming with intelligent content scheduling and advertisement management!

For detailed documentation, see `README.md` and `PROJECT_OVERVIEW_MULTI.md`.