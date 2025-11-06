# Discord Bot Link Submission Setup Guide 🚀

This comprehensive guide will help you set up the Discord bot with **advanced link submission functionality**, allowing users to submit YouTube links for approval and addition to the streaming playlist with **enhanced error handling**, **rate limiting**, and **moderation tools**.

## 🎯 Quick Start Checklist
- [ ] Create Discord Application and Bot
- [ ] Add Bot to Your Server  
- [ ] Configure Voice Channel IDs
- [ ] Set Up YouTube Playlists
- [ ] Install Dependencies
- [ ] Test Configuration
- [ ] Start Bot and Verify

## Table of Contents
1. [Getting a Discord Bot Token](#getting-a-discord-bot-token) ⭐
2. [Finding Voice Channel IDs](#finding-voice-channel-ids) 📢
3. [Configuring YouTube Playlists](#configuring-youtube-playlists) 🎬
4. [Setting Up Link Submission](#setting-up-link-submission) 📝
5. [Running the Discord Bot](#running-the-discord-bot) 🏃‍♂️
6. [Link Submission Commands](#link-submission-commands) 🎮
7. [Advanced Configuration](#advanced-configuration) ⚙️
8. [Troubleshooting](#troubleshooting) 🔧

## Getting a Discord Bot Token

### Step 1: Create a Discord Application
1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Click "New Application"
3. Enter a name for your bot and click "Create"

### Step 2: Create a Bot
1. Go to the "Bot" tab in your application
2. Click "Add Bot"
3. Confirm by clicking "Yes, do it!"
4. **Important**: Save the bot token (you'll see it under "Token")

### Step 3: Add Bot to Your Server
1. Go to the "OAuth2" → "URL Generator" tab
2. In "Scopes", select:
   - ✅ `bot`
   - ✅ `applications.commands`
3. In "Bot Permissions", select:
   - ✅ `View Channels`
   - ✅ `Connect` (Join voice channels)
   - ✅ `Speak` (Play audio in voice channels)
   - ✅ `Send Messages`
   - ✅ `Manage Messages`
4. Copy the generated URL and open it in your browser
5. Select your Discord server and authorize the bot

### Step 4: Update Configuration
1. Open `discord_streamer_config.json`
2. Find the `"discord"` section
3. Replace `"token": ""` with your actual bot token:
   ```json
   "discord": {
       "token": "YOUR_BOT_TOKEN_HERE",
       "application_id": "YOUR_APPLICATION_ID",
       ...
   }
   ```

## Finding Voice Channel IDs

### Method 1: Using Discord Settings
1. Open your Discord server
2. Right-click on the voice channel you want the bot to use
3. Click "Copy ID" (you may need to enable Developer Mode first)

### Method 2: Enabling Developer Mode
1. Go to Discord Settings → Advanced → Developer Mode
2. Enable "Developer Mode"
3. Right-click on any channel/user/message to see their ID

### Method 3: Bot Discovery
1. Once the bot is in your server, use this command in Discord:
   ```
   /help
   ```
2. The bot will show available channels (Voice Channel IDs will be visible in some responses)

### Update Configuration
In `discord_streamer_config.json`, update your playlist configurations:
```json
{
    "youtube": {
        "playlist_configs": [
            {
                "name": "Main Content",
                "playlist_id": "PLnAweRQQBs3zcLjIfFUfWSc-_uslTbeBL",
                "voice_channel_id": "YOUR_VOICE_CHANNEL_ID_HERE",
                "auto_join": true,
                ...
            }
        ]
    }
}
```

## Configuring YouTube Playlists

### Step 1: Find Your YouTube Playlist ID
1. Go to YouTube and open your playlist
2. Look at the URL: `https://www.youtube.com/playlist?list=PLnAweRQQBs3zcLjIfFUfWSc-_uslTbeBL`
3. The playlist ID is everything after `list=`: `PLnAweRQQBs3zcLjIfFUfWSc-_uslTbeBL`

### Step 2: Update Configuration
In `discord_streamer_config.json`, add or update your playlists:
```json
{
    "youtube": {
        "playlist_configs": [
            {
                "name": "Main Content",
                "playlist_id": "YOUR_MAIN_PLAYLIST_ID",
                "content_type": "regular",
                "priority": 5,
                "weight": 3.0,
                "enabled": true,
                "voice_channel_id": "YOUR_VOICE_CHANNEL_ID",
                "auto_join": true
            },
            {
                "name": "User Submissions",
                "playlist_id": "",
                "content_type": "user_submission",
                "priority": 6,
                "weight": 2.0,
                "enabled": true,
                "voice_channel_id": "YOUR_VOICE_CHANNEL_ID",
                "auto_join": false
            }
        ]
    }
}
```

## Setting Up Link Submission

### Step 1: Enable Link Submissions
In `discord_streamer_config.json`, make sure submissions are enabled:
```json
{
    "submissions": {
        "enabled": true,
        "cooldown_minutes": 5,
        "max_pending_per_user": 3,
        "auto_approve": false,
        "required_roles_for_approval": [],
        "allow_url_submission": true,
        "allow_search_submission": true,
        "max_title_length": 100
    }
}
```

### Step 2: Set Permissions
**For regular users to submit links:**
- Users need `Connect` permission to voice channels (to see the bot)
- No special roles required for basic submission

**For moderators to approve submissions:**
- Users need `Manage Guild` permission
- Or add specific roles to `required_roles_for_approval` array

### Step 3: Optional - Auto-Approval
To automatically approve all submissions:
```json
{
    "submissions": {
        "auto_approve": true
    }
}
```

## Running the Discord Bot

### Step 1: Install Dependencies
```bash
pip install -r discord_requirements.txt
```

### Step 2: Run the Installer (Optional)
```bash
python discord_installer.py
```

### Step 3: Start the Bot
```bash
python discord_streamer.py
```

### Step 4: Verify Bot is Online
Check your Discord server - you should see the bot appear online with the status "🎬 Streaming YouTube Content"

## Link Submission Commands

### For Regular Users

#### Submit a Link
```
!submit <YouTube_URL>
```
**Examples:**
```
!submit https://www.youtube.com/watch?v=dQw4w9WgXcQ
!submit https://youtu.be/dQw4w9WgXcQ
```

#### Submit a Search (if enabled)
```
!submit <search_terms>
```
**Examples:**
```
!submit Never Gonna Give You Up
!submit relaxing music 2024
```

#### View Your Submissions
```
!requests
```

#### Cancel Your Submission
```
!cancel <submission_id>
```
**Example:**
```
!cancel 1733486400123
```

### For Moderators

#### View All Pending Submissions
```
!submissions
```

#### Approve a Submission
```
!approve <submission_id> [playlist_name]
```
**Examples:**
```
!approve 1733486400123
!approve 1733486400123 user_submissions
```

#### Reject a Submission
```
!reject <submission_id> <reason>
```
**Examples:**
```
!reject 1733486400123 Inappropriate content
!reject 1733486400123 Duplicate video
```

## Configuration Examples

### Basic Setup
```json
{
    "discord": {
        "token": "YOUR_BOT_TOKEN",
        "voice_settings": {
            "auto_join": true,
            "auto_leave": true
        }
    },
    "youtube": {
        "playlist_configs": [
            {
                "name": "Main Stream",
                "playlist_id": "YOUR_PLAYLIST_ID",
                "voice_channel_id": "YOUR_VOICE_CHANNEL_ID",
                "auto_join": true,
                "enabled": true
            }
        ]
    },
    "submissions": {
        "enabled": true,
        "cooldown_minutes": 5,
        "max_pending_per_user": 3,
        "auto_approve": false
    }
}
```

### Advanced Setup with Multiple Channels
```json
{
    "discord": {
        "token": "YOUR_BOT_TOKEN",
        "voice_settings": {
            "auto_join": false,
            "auto_leave": true
        }
    },
    "youtube": {
        "playlist_configs": [
            {
                "name": "Main Music",
                "playlist_id": "MUSIC_PLAYLIST_ID",
                "content_type": "regular",
                "priority": 5,
                "voice_channel_id": "MUSIC_CHANNEL_ID",
                "auto_join": false,
                "enabled": true
            },
            {
                "name": "Community Requests",
                "playlist_id": "",
                "content_type": "user_submission",
                "priority": 6,
                "voice_channel_id": "REQUEST_CHANNEL_ID",
                "auto_join": false,
                "enabled": true
            }
        ]
    },
    "submissions": {
        "enabled": true,
        "cooldown_minutes": 3,
        "max_pending_per_user": 5,
        "auto_approve": false,
        "allow_search_submission": true,
        "required_roles_for_approval": ["Moderator", "Admin"]
    }
}
```

## Troubleshooting

### Bot Won't Connect
1. **Check Bot Token**: Ensure the token in config.json is correct
2. **Check Permissions**: Bot needs "Connect" and "Speak" permissions
3. **Check Voice Channel**: Make sure the voice channel exists and isn't full

### Submissions Not Working
1. **Check if Enabled**: Verify `"enabled": true` in submissions config
2. **Check Permissions**: Users need basic permissions to use bot commands
3. **Check Rate Limiting**: Cooldown prevents spam submissions

### Approval System Issues
1. **Moderator Permissions**: Ensure approvers have "Manage Guild" permission
2. **Database Issues**: Check `discord_streamer.db` file permissions
3. **Moderator Roles**: Add specific roles to `required_roles_for_approval` if needed

### Common Error Messages
- **"Token not configured!"**: Add your Discord bot token to config
- **"Missing permissions!"**: Check bot permissions in Discord server settings
- **"Voice channel not found!"**: Verify voice_channel_id is correct
- **"Submission not found!"**: Check the submission ID is correct and hasn't been processed

## Security Considerations

1. **Bot Token Security**: Never share your bot token publicly
2. **Rate Limiting**: Submission cooldown prevents spam
3. **Permission System**: Only trusted users should approve submissions
4. **Content Moderation**: Review submissions before approval
5. **Database Backup**: Regularly backup the SQLite database file

## Next Steps

After setting up the bot with link submission functionality:

1. **Test the System**: Submit test links and verify the approval process
2. **Train Moderators**: Explain the approval workflow to your team
3. **Monitor Usage**: Watch for abuse or spam submissions
4. **Customize Prompts**: Modify auto-generated content if using advertisement playlists
5. **Regular Maintenance**: Clean up old submissions periodically

For additional support or questions, refer to the main documentation or create an issue in the project repository.