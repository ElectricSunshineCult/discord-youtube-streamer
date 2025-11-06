#!/usr/bin/env python3
"""
Discord Bot Configuration Validator
Validates configuration and provides setup recommendations

Author: MiniMax Agent
"""

import json
import os
import sys
from datetime import datetime

def validate_discord_token(config):
    """Validate Discord bot token configuration"""
    discord_config = config.get('discord', {})
    token = discord_config.get('token', '')
    
    if not token:
        return False, "Discord bot token is missing"
    
    if token == 'YOUR_BOT_TOKEN_HERE' or token == '':
        return False, "Discord bot token not configured (still placeholder)"
    
    if len(token) < 50:  # Discord tokens are typically longer
        return False, "Discord token appears to be too short"
    
    return True, "Discord bot token configured"

def validate_voice_channels(config):
    """Validate voice channel configurations"""
    playlists = config.get('youtube', {}).get('playlist_configs', [])
    
    if not playlists:
        return False, "No playlists configured"
    
    configured_channels = 0
    auto_join_enabled = 0
    
    for playlist in playlists:
        channel_id = playlist.get('voice_channel_id', '')
        if channel_id and channel_id != 'YOUR_VOICE_CHANNEL_ID' and channel_id.isdigit():
            configured_channels += 1
        
        if playlist.get('auto_join', False):
            auto_join_enabled += 1
    
    if configured_channels == 0:
        return False, f"No valid voice channels configured ({len(playlists)} playlists without voice channels)"
    
    message = f"{configured_channels}/{len(playlists)} playlists have voice channels"
    if auto_join_enabled > 0:
        message += f" ({auto_join_enabled} with auto-join enabled)"
    
    return True, message

def validate_youtube_playlists(config):
    """Validate YouTube playlist configurations"""
    playlists = config.get('youtube', {}).get('playlist_configs', [])
    
    if not playlists:
        return False, "No YouTube playlists configured"
    
    configured_playlists = 0
    auto_content = 0
    
    for playlist in playlists:
        playlist_id = playlist.get('playlist_id', '')
        if playlist_id and playlist_id != 'YOUR_PLAYLIST_ID':
            configured_playlists += 1
        else:
            auto_content += 1
    
    message = f"{configured_playlists} configured playlists"
    if auto_content > 0:
        message += f", {auto_content} auto-generated content types"
    
    return True, message

def validate_submissions(config):
    """Validate submission configuration"""
    submissions = config.get('submissions', {})
    
    if not submissions.get('enabled', True):
        return False, "Link submissions are disabled"
    
    cooldown = submissions.get('cooldown_minutes', 5)
    max_pending = submissions.get('max_pending_per_user', 3)
    
    if cooldown < 1 or cooldown > 60:
        return False, f"Cooldown {cooldown} minutes is outside reasonable range (1-60)"
    
    if max_pending < 1 or max_pending > 10:
        return False, f"Max pending {max_pending} is outside reasonable range (1-10)"
    
    message = f"Enabled - {cooldown}min cooldown, {max_pending} max pending"
    
    if submissions.get('auto_approve', False):
        message += ", AUTO-APPROVE ENABLED"
    
    return True, message

def validate_dependencies():
    """Check if required packages are available"""
    required_packages = [
        'discord',
        'yt_dlp', 
        'sqlalchemy',
        'googleapiclient'
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)
    
    if missing:
        return False, f"Missing packages: {', '.join(missing)}"
    
    return True, "All required packages available"

def main():
    """Validate Discord bot configuration"""
    config_file = "discord_streamer_config.json"
    
    print("🔍 Discord Bot Configuration Validator")
    print("=" * 45)
    
    # Check config file
    if not os.path.exists(config_file):
        print(f"❌ Configuration file not found: {config_file}")
        print("\n💡 Run the installer first:")
        print("   python discord_installer.py")
        return False
    
    # Load configuration
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
    except Exception as e:
        print(f"❌ Error loading configuration: {e}")
        return False
    
    # Validation tests
    validations = [
        ("Discord Bot Token", validate_discord_token, config),
        ("Voice Channels", validate_voice_channels, config),
        ("YouTube Playlists", validate_youtube_playlists, config),
        ("Link Submissions", validate_submissions, config),
        ("Python Dependencies", validate_dependencies, None)
    ]
    
    all_passed = True
    issues = []
    
    print("\n🔍 Running Validations:")
    print()
    
    for name, validator, param in validations:
        try:
            if param is None:
                success, message = validator()
            else:
                success, message = validator(param)
            
            status = "✅" if success else "❌"
            print(f"{status} {name}: {message}")
            
            if not success:
                all_passed = False
                issues.append(f"{name}: {message}")
                
        except Exception as e:
            print(f"❌ {name}: Validation error - {e}")
            all_passed = False
            issues.append(f"{name}: Validation error")
    
    print("\n" + "=" * 45)
    
    if all_passed:
        print("🎉 All validations passed!")
        print("\n✅ Your Discord bot is ready to run!")
        print("\n📋 Next steps:")
        print("1. Run: python discord_streamer.py")
        print("2. Test in Discord with: !help")
        print("3. Submit a test link: !submit https://youtube.com/watch?v=dQw4w9WgXcQ")
        
        # Check for auto-approve warning
        submissions = config.get('submissions', {})
        if submissions.get('auto_approve', False):
            print("\n⚠️  WARNING: Auto-approve is enabled!")
            print("   All submissions will be automatically added to playlists.")
            print("   Consider disabling this in production.")
        
        # Check for auto-join warning
        auto_join_count = sum(1 for p in config.get('youtube', {}).get('playlist_configs', []) 
                             if p.get('auto_join', False))
        if auto_join_count > 0:
            print(f"\n🤖 Auto-join enabled for {auto_join_count} playlist(s)")
            print("   Bot will automatically join when users enter voice channels.")
        
    else:
        print("❌ Configuration issues found:")
        for issue in issues:
            print(f"   • {issue}")
        
        print("\n🔧 To fix these issues:")
        
        if any("Discord Bot Token" in issue for issue in issues):
            print("\n1. Discord Bot Token:")
            print("   • Get token from: https://discord.com/developers/applications")
            print("   • Add bot to your server")
            print(f"   • Edit {config_file}")
        
        if any("Voice Channels" in issue for issue in issues):
            print("\n2. Voice Channel IDs:")
            print("   • Enable Developer Mode in Discord")
            print("   • Right-click voice channels → Copy ID")
            print("   • Add IDs to playlist configurations")
        
        if any("YouTube Playlists" in issue for issue in issues):
            print("\n3. YouTube Playlists:")
            print("   • Get playlist IDs from YouTube URLs")
            print("   • Add IDs to playlist configurations")
        
        if any("Link Submissions" in issue for issue in issues):
            print("\n4. Link Submissions:")
            print("   • Verify submissions.enabled = true")
            print("   • Adjust cooldown and limits as needed")
        
        if any("Python Dependencies" in issue for issue in issues):
            print("\n5. Dependencies:")
            print("   • Run: pip install -r discord_requirements.txt")
            print("   • Or run: python discord_installer.py")
    
    return all_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)