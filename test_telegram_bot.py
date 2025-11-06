#!/usr/bin/env python3
"""
Test script for Telegram Bot Integration
This script tests the Telegram bot functionality with your configuration
"""

import json
import telebot
import time
import sys
from pathlib import Path

def load_config():
    """Load the multi-playlist configuration"""
    config_path = Path("enhanced_multi_config.json")
    if not config_path.exists():
        print("❌ Configuration file not found!")
        return None
    
    try:
        with open(config_path, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"❌ Error loading configuration: {e}")
        return None

def test_bot_token(token):
    """Test if bot token is valid"""
    try:
        bot = telebot.TeleBot(token)
        bot_info = bot.get_me()
        print(f"✅ Bot Token Valid!")
        print(f"   Bot Name: {bot_info.first_name}")
        print(f"   Username: @{bot_info.username}")
        print(f"   ID: {bot_info.id}")
        return True
    except Exception as e:
        print(f"❌ Bot Token Invalid: {e}")
        return False

def test_chat_id(token, chat_id):
    """Test if chat ID is valid and accessible"""
    try:
        bot = telebot.TeleBot(token)
        # Try to get chat info
        chat = bot.get_chat(chat_id)
        print(f"✅ Chat ID Valid!")
        print(f"   Chat Type: {chat.type}")
        print(f"   Chat Title: {chat.title or 'Private Chat'}")
        return True
    except Exception as e:
        print(f"❌ Chat ID Invalid or inaccessible: {e}")
        return False

def test_message_sending(token, chat_id):
    """Test sending a message to the chat"""
    try:
        bot = telebot.TeleBot(token)
        message = bot.send_message(
            chat_id, 
            "🎉 Telegram Bot Test Successful!\n\nYour Discord bot Telegram integration is working correctly.\n\nAvailable commands:\n/start - Show help\n/status - Get streaming status\n/health - System health check"
        )
        print(f"✅ Test message sent successfully!")
        print(f"   Message ID: {message.message_id}")
        return True
    except Exception as e:
        print(f"❌ Failed to send test message: {e}")
        return False

def show_setup_guide():
    """Show step-by-step setup guide"""
    guide = """
📱 TELEGRAM BOT SETUP GUIDE
============================

Step 1: Create Bot Token
• Message @BotFather on Telegram
• Send: /newbot
• Choose name and username
• Copy the bot token

Step 2: Get Chat ID
• Start conversation with your bot (/start)
• Visit: https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates
• Find "chat":{"id":123456789} in response
• Copy the ID number

Step 3: Configure
• Update enhanced_multi_config.json with:
  - "enabled": true
  - "bot_token": "your_token_here"
  - "chat_id": "your_chat_id_here"

Step 4: Test
• Run this script again to verify
• Send /start command to your bot
• Try other commands like /status, /health
"""
    print(guide)

def main():
    print("🤖 Telegram Bot Configuration Tester")
    print("===================================")
    
    # Load configuration
    config = load_config()
    if not config:
        return
    
    # Check Telegram settings
    telegram_config = config.get('telegram', {})
    
    if not telegram_config.get('enabled', False):
        print("⚠️  Telegram integration is disabled in configuration")
        print("   Enable it by setting 'enabled': true in enhanced_multi_config.json")
        return
    
    bot_token = telegram_config.get('bot_token', '').strip()
    chat_id = telegram_config.get('chat_id', '').strip()
    
    if not bot_token:
        print("❌ No bot token configured")
        print("   Please add your bot token to the configuration file")
        show_setup_guide()
        return
    
    print(f"🔧 Testing Bot Token: {bot_token[:10]}...")
    if not test_bot_token(bot_token):
        show_setup_guide()
        return
    
    if not chat_id:
        print("❌ No chat ID configured")
        print("   Please add your chat ID to the configuration file")
        show_setup_guide()
        return
    
    print(f"🆔 Testing Chat ID: {chat_id}")
    if not test_chat_id(bot_token, chat_id):
        show_setup_guide()
        return
    
    print(f"📤 Sending test message...")
    if test_message_sending(bot_token, chat_id):
        print("\n🎉 All tests passed! Your Telegram bot is ready!")
        print("\nNext steps:")
        print("1. Start the Discord bot: python enhanced_multi_playlist_streamer.py")
        print("2. Use /status in Telegram to check system status")
        print("3. Use /health for system health monitoring")
        print("4. Use /start 30 to start streaming for 30 minutes")
    else:
        print("\n❌ Some tests failed. Please check your configuration.")

if __name__ == "__main__":
    main()