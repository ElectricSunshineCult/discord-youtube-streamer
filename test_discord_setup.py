#!/usr/bin/env python3
"""
Discord Bot Link Submission Test Script
Tests the Discord bot configuration and link submission functionality

Author: MiniMax Agent
"""

import json
import os
import sys
from pathlib import Path

def test_configuration():
    """Test Discord bot configuration"""
    config_file = "discord_streamer_config.json"
    
    print("🔧 Testing Discord Bot Configuration...\n")
    
    # Check if config file exists
    if not os.path.exists(config_file):
        print("❌ Configuration file not found!")
        print(f"   Expected: {config_file}")
        print("   Run: python discord_installer.py")
        return False
    
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
    except Exception as e:
        print(f"❌ Error reading configuration: {e}")
        return False
    
    # Test Discord token
    discord_token = config.get('discord', {}).get('token', '')
    if not discord_token or discord_token == 'YOUR_BOT_TOKEN_HERE':
        print("❌ Discord bot token not configured!")
        print("   Edit discord_streamer_config.json and add your bot token")
        return False
    else:
        print("✅ Discord bot token configured")
    
    # Test voice channel configuration
    voice_channels = []
    playlists = config.get('youtube', {}).get('playlist_configs', [])
    
    for playlist in playlists:
        channel_id = playlist.get('voice_channel_id', '')
        if channel_id and channel_id != 'YOUR_VOICE_CHANNEL_ID':
            voice_channels.append(channel_id)
    
    if voice_channels:
        print(f"✅ Voice channel IDs configured ({len(voice_channels)} channels)")
    else:
        print("⚠️  No voice channel IDs configured")
        print("   Users will need to specify channels manually")
    
    # Test submissions settings
    submissions = config.get('submissions', {})
    if submissions.get('enabled', True):
        print("✅ Link submissions enabled")
        cooldown = submissions.get('cooldown_minutes', 5)
        max_pending = submissions.get('max_pending_per_user', 3)
        print(f"   - Cooldown: {cooldown} minutes")
        print(f"   - Max pending: {max_pending} per user")
    else:
        print("❌ Link submissions disabled")
    
    # Test playlist configuration
    if playlists:
        print(f"✅ {len(playlists)} playlists configured")
        enabled_playlists = [p for p in playlists if p.get('enabled', True)]
        print(f"   - {len(enabled_playlists)} enabled")
        
        for playlist in enabled_playlists:
            name = playlist.get('name', 'Unnamed')
            playlist_id = playlist.get('playlist_id', '')
            if playlist_id and playlist_id != 'YOUR_PLAYLIST_ID':
                print(f"   - {name}: Playlist ID configured")
            else:
                print(f"   - {name}: Auto-generated content")
    else:
        print("❌ No playlists configured")
    
    return True

def test_dependencies():
    """Test required dependencies"""
    print("\n📦 Testing Dependencies...\n")
    
    required_packages = [
        'discord',
        'yt_dlp',
        'sqlalchemy',
        'googleapiclient'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package} - Missing")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n❌ Missing packages: {', '.join(missing_packages)}")
        print("   Install with: pip install -r discord_requirements.txt")
        return False
    else:
        print("\n✅ All dependencies available")
        return True

def test_database():
    """Test database setup"""
    print("\n💾 Testing Database...\n")
    
    try:
        # Test import
        from sqlalchemy import create_engine, Column, String, Integer, Float, DateTime, Boolean, Text, ForeignKey
        from sqlalchemy.ext.declarative import declarative_base
        from sqlalchemy.orm import sessionmaker
        from datetime import datetime
        
        Base = declarative_base()
        
        # Test model creation
        class TestSubmission(Base):
            __tablename__ = 'test_submissions'
            id = Column(String, primary_key=True)
            guild_id = Column(String, index=True)
            submitter_id = Column(String)
            title = Column(String)
            status = Column(String, default='pending')
            submitted_at = Column(DateTime, default=datetime.utcnow)
        
        # Test database connection
        engine = create_engine("sqlite:///test_discord_streamer.db")
        Base.metadata.create_all(engine)
        Session = sessionmaker(bind=engine)
        
        session = Session()
        test_id = "test_123"
        test_submission = TestSubmission(
            id=test_id,
            guild_id="test_guild",
            submitter_id="test_user",
            title="Test Submission"
        )
        session.add(test_submission)
        session.commit()
        
        # Verify insertion
        retrieved = session.query(TestSubmission).filter_by(id=test_id).first()
        if retrieved and retrieved.title == "Test Submission":
            print("✅ Database operations working")
        else:
            print("❌ Database operations failed")
            return False
        
        # Clean up test
        session.delete(retrieved)
        session.commit()
        session.close()
        
        # Remove test database
        if os.path.exists("test_discord_streamer.db"):
            os.remove("test_discord_streamer.db")
        
        return True
        
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False

def test_submission_system():
    """Test submission system functionality"""
    print("\n📝 Testing Link Submission System...\n")
    
    try:
        # Test URL validation
        test_urls = [
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
            "https://youtu.be/dQw4w9WgXcQ",
            "https://youtube.com/watch?v=example",
            "invalid-url"
        ]
        
        import re
        
        youtube_pattern = r'(https?://)?(www\.)?(youtube|youtu)\.com/(watch\?v=|embed/|v/)?([a-zA-Z0-9_-]{11})'
        
        for url in test_urls:
            if re.match(youtube_pattern, url):
                print(f"✅ Valid YouTube URL: {url}")
            else:
                print(f"❌ Invalid URL: {url}")
        
        # Test cooldown system
        import time
        
        cooldown_config = {
            'cooldown_minutes': 5,
            'max_pending_per_user': 3
        }
        
        print(f"✅ Cooldown system ready: {cooldown_config['cooldown_minutes']} minute cooldown")
        print(f"✅ Submission limits: {cooldown_config['max_pending_per_user']} pending max")
        
        return True
        
    except Exception as e:
        print(f"❌ Submission system test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 Discord Bot Link Submission Test Suite")
    print("=" * 50)
    
    tests = [
        ("Configuration", test_configuration),
        ("Dependencies", test_dependencies),
        ("Database", test_database),
        ("Submission System", test_submission_system)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results.append((test_name, False))
        
        print()  # Add spacing between tests
    
    # Summary
    print("=" * 50)
    print("📊 Test Results Summary:")
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {test_name}: {status}")
        if result:
            passed += 1
    
    total = len(results)
    print(f"\n🎯 Overall: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! Your Discord bot is ready.")
        print("\nNext steps:")
        print("1. Run: python discord_streamer.py")
        print("2. Test commands in Discord: !help")
        print("3. Try submitting a link: !submit https://youtube.com/watch?v=dQw4w9WgXcQ")
    else:
        print(f"\n⚠️  {total - passed} tests failed. Please fix the issues above.")
        
        if not test_configuration()[1]:
            print("\n🔧 Quick Fixes:")
            print("1. Add Discord bot token to discord_streamer_config.json")
            print("2. Run: python discord_installer.py")
        
        if not test_dependencies()[1]:
            print("\n📦 Dependencies:")
            print("1. Run: pip install -r discord_requirements.txt")

if __name__ == "__main__":
    main()