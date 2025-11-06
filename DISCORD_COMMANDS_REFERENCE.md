# Discord Bot Commands Quick Reference

## Link Submission Commands

### For Everyone 👥
| Command | Usage | Description |
|---------|-------|-------------|
| `!submit <url>` | `!submit https://youtube.com/watch?v=...` | Submit YouTube link for approval |
| `!submit <search>` | `!submit relaxing music` | Search and submit video |
| `!requests` | `!requests` | View your pending submissions |
| `!cancel <id>` | `!cancel 1733486400123` | Cancel your submission |

### For Moderators 🛡️
| Command | Usage | Description |
|---------|-------|-------------|
| `!submissions` | `!submissions` | View all pending submissions |
| `!approve <id>` | `!approve 1733486400123` | Approve submission |
| `!approve <id> <playlist>` | `!approve 1733486400123 music` | Approve for specific playlist |
| `!reject <id> <reason>` | `!reject 1733486400123 Duplicate` | Reject with reason |

### General Bot Commands 🎮
| Command | Aliases | Description |
|---------|---------|-------------|
| `!join [channel]` | `!j` | Join voice channel |
| `!leave` | `!l` | Leave voice channel |
| `!play <search/url>` | `!p` | Play specific video |
| `!stop` | `!s` | Stop streaming |
| `!pause` | `!pa` | Pause stream |
| `!resume` | `!r` | Resume stream |
| `!volume <0-100>` | `!v` | Set volume |
| `!status` | `!st` | Show bot status |
| `!nowplaying` | `!np` | Show current video |
| `!playlists` | `!pl` | List configured playlists |
| `!help` | `!h` | Show help |

## Status Indicators

### Submission Status
- 🟡 **Pending** - Waiting for moderator approval
- ✅ **Approved** - Added to playlist
- ❌ **Rejected** - Rejected with reason
- 🗑️ **Cancelled** - Cancelled by submitter

### Bot Status
- 🟢 **Streaming** - Connected and playing
- 🔴 **Disconnected** - Not in voice channel
- ⚫ **Not Connected** - Never joined voice channel

## Common Flows

### User Submits Link
1. User: `!submit https://youtube.com/watch?v=example`
2. Bot: `✅ Link submitted! ID: 1733486400123`
3. Moderator: `!submissions` (to see pending)
4. Moderator: `!approve 1733486400123`
5. User gets notification (if DMs enabled)

### Finding IDs
**Submission ID:** Shown when submitting (e.g., `1733486400123`)
**Voice Channel ID:** 
- Right-click voice channel → Copy ID (Developer Mode enabled)
- Or ask bot with commands and check responses

## Quick Tips

- ⏱️ **Cooldown**: 5 minutes between submissions (configurable)
- 📝 **Limit**: Maximum 3 pending submissions per user
- 🎵 **Auto-approve**: Can be enabled for instant approvals
- 📱 **Search**: Supports both direct URLs and search terms
- 🔄 **Cancel**: Users can cancel their own pending submissions
- 📊 **Status**: Use `!status` to see bot state and configured playlists

## Configuration Snippets

### Enable Submissions
```json
"submissions": {
    "enabled": true,
    "cooldown_minutes": 5,
    "max_pending_per_user": 3,
    "auto_approve": false
}
```

### Set Auto-Join Voice Channel
```json
"playlist_configs": [{
    "name": "Main Content",
    "voice_channel_id": "YOUR_VOICE_CHANNEL_ID",
    "auto_join": true
}]
```

### Enable Search Submissions
```json
"submissions": {
    "allow_search_submission": true
}
```

## Need Help?
- Check the full setup guide: `DISCORD_LINK_SUBMISSION_SETUP.md`
- Use `!help` command in Discord
- Check bot logs for errors
- Ensure proper bot permissions in Discord server