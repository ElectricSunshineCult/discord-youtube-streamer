#!/usr/bin/env python3
"""
Enhanced Multi-Playlist YouTube Livestream Automation System
Supports multiple playlists, advertisements, content scheduling, and queue management

Author: MiniMax Agent
"""

import asyncio
import aiohttp
import json
import logging
import os
import random
import time
import psutil
import sqlite3
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple, Union
from dataclasses import dataclass, asdict
from concurrent.futures import ThreadPoolExecutor
import subprocess
import threading
from pathlib import Path
import hashlib
import mimetypes
from urllib.parse import urlparse, parse_qs
import re

# API and Web Framework
import googleapiclient.discovery
import googleapiclient.errors
from flask import Flask, render_template, jsonify, request, send_file
from flask_cors import CORS
import telebot
import redis
from sqlalchemy import create_engine, Column, String, Integer, Float, DateTime, Boolean, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import jwt

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('multi_playlist_streamer.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Database Models
Base = declarative_base()

class PlaylistContent(Base):
    __tablename__ = 'playlist_content'
    
    id = Column(String, primary_key=True)
    playlist_id = Column(String, index=True)
    video_id = Column(String, index=True)
    title = Column(String)
    duration = Column(Integer)
    content_type = Column(String, default='regular')  # regular, advertisement, promo, intermission
    priority = Column(Integer, default=5)  # 1-10 scale
    last_played = Column(DateTime)
    play_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    url = Column(String)
    thumbnail = Column(String)

class StreamSession(Base):
    __tablename__ = 'stream_sessions'
    
    id = Column(String, primary_key=True)
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    total_videos_played = Column(Integer, default=0)
    current_video = Column(String)
    status = Column(String, default='stopped')  # streaming, stopped, error
    total_runtime = Column(Integer, default=0)

@dataclass
class ContentConfig:
    """Configuration for content types and scheduling"""
    name: str
    playlist_id: str
    content_type: str  # regular, advertisement, promo, intermission
    priority: int = 5  # 1-10 scale (10 = highest priority)
    min_interval_minutes: int = 30  # Minimum time between content of this type
    max_consecutive: int = 1  # Maximum consecutive videos of this type
    weight: float = 1.0  # Scheduling weight (higher = more frequent)
    enabled: bool = True

@dataclass
class VideoItem:
    """Represents a video item with metadata"""
    video_id: str
    title: str
    duration: int
    url: str
    thumbnail: str
    content_type: str
    playlist_id: str
    priority: int
    last_played: Optional[datetime] = None
    play_count: int = 0

class MultiPlaylistStreamer:
    """Enhanced streamer with multi-playlist support and advertisement scheduling"""
    
    def __init__(self, config_path: str = "enhanced_multi_config.json"):
        self.config_path = config_path
        self.config = self.load_config()
        self.current_process = None
        self.current_video = None
        self.session_active = False
        self.redis_client = None
        self.db_engine = None
        self.Session = None
        self.web_app = None
        self.bot = None
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        # Content management
        self.content_queues = {}  # Dict[str, List[VideoItem]]
        self.last_content_play = {}  # Dict[str, datetime]
        self.consecutive_count = {}  # Dict[str, int]
        self.ad_block_active = False
        self.emergency_content = []  # Fallback content when primary fails
        
        # Statistics
        self.stats = {
            'total_sessions': 0,
            'total_runtime': 0,
            'videos_played': 0,
            'errors': 0,
            'last_error': None,
            'uptime_start': datetime.now()
        }
        
        self.initialize_components()
    
    def load_config(self) -> Dict:
        """Load configuration from JSON file"""
        default_config = {
            "youtube": {
                "api_key": "",
                "stream_key": "",
                "playlist_configs": [
                    {
                        "name": "Main Content",
                        "playlist_id": "PLnAweRQQBs3zcLjIfFUfWSc-_uslTbeBL",
                        "content_type": "regular",
                        "priority": 5,
                        "min_interval_minutes": 0,
                        "max_consecutive": 5,
                        "weight": 3.0,
                        "enabled": True
                    },
                    {
                        "name": "Advertisements",
                        "playlist_id": "",  # Empty = auto-generate ads
                        "content_type": "advertisement",
                        "priority": 8,
                        "min_interval_minutes": 15,
                        "max_consecutive": 1,
                        "weight": 0.5,
                        "enabled": True
                    },
                    {
                        "name": "Promotional Content",
                        "playlist_id": "",
                        "content_type": "promo",
                        "priority": 6,
                        "min_interval_minutes": 45,
                        "max_consecutive": 1,
                        "weight": 0.3,
                        "enabled": True
                    }
                ]
            },
            "streaming": {
                "ffmpeg_path": "ffmpeg",
                "rtmp_url": "rtmp://a.rtmp.youtube.com/live2/",
                "quality": "1080p",
                "bitrate": "5000k",
                "audio_bitrate": "128k",
                "preset": "medium",
                "crf": 23
            },
            "scheduler": {
                "pre_roll_ad": True,
                "mid_roll_frequency": 4,  # Every X videos
                "post_roll_ad": True,
                "content_rotation": True,
                "emergency_content_enabled": True,
                "min_gap_between_ads_minutes": 10
            },
            "web": {
                "enabled": True,
                "host": "0.0.0.0",
                "port": 8080,
                "jwt_secret": "your-secret-key",
                "dashboard_enabled": True
            },
            "telegram": {
                "enabled": False,
                "bot_token": "",
                "chat_id": ""
            },
            "discord": {
                "enabled": False,
                "webhook_url": "",
                "mention_role_id": ""
            },
            "monitoring": {
                "health_check_interval": 60,
                "alert_on_error": True,
                "log_retention_days": 7,
                "max_disk_usage_percent": 80
            },
            "cache": {
                "redis_url": "redis://localhost:6379/0",
                "cache_duration": 3600,
                "enable_redis": True
            }
        }
        
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    config = json.load(f)
                # Merge with defaults
                for key, value in default_config.items():
                    if key not in config:
                        config[key] = value
                    elif isinstance(value, dict):
                        for subkey, subvalue in value.items():
                            if subkey not in config[key]:
                                config[key][subkey] = subvalue
                return config
            else:
                # Save default config
                with open(self.config_path, 'w') as f:
                    json.dump(default_config, f, indent=2)
                logger.info(f"Created default config at {self.config_path}")
                return default_config
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            return default_config
    
    def initialize_components(self):
        """Initialize all system components"""
        try:
            # Initialize Redis
            if self.config['cache']['enable_redis']:
                try:
                    self.redis_client = redis.from_url(self.config['cache']['redis_url'])
                    self.redis_client.ping()
                    logger.info("Redis connection established")
                except Exception as e:
                    logger.warning(f"Redis connection failed: {e}, falling back to memory cache")
            
            # Initialize Database
            db_path = Path("multi_playlist_streamer.db")
            self.db_engine = create_engine(f"sqlite:///{db_path}")
            Base.metadata.create_all(self.db_engine)
            self.Session = sessionmaker(bind=self.db_engine)
            
            # Initialize Telegram Bot
            if self.config['telegram']['enabled'] and self.config['telegram']['bot_token']:
                self.bot = telebot.TeleBot(self.config['telegram']['bot_token'])
                self.setup_bot_handlers()
                logger.info("Telegram bot initialized")
            
            # Initialize Web App
            if self.config['web']['enabled']:
                self.web_app = Flask(__name__)
                CORS(self.web_app)
                self.setup_web_routes()
                logger.info("Web application initialized")
            
            logger.info("All components initialized successfully")
            
        except Exception as e:
            logger.error(f"Error initializing components: {e}")
            raise
    
    def setup_bot_handlers(self):
        """Setup Telegram bot command handlers"""
        if not self.bot:
            return
        
        @self.bot.message_handler(commands=['start', 'help'])
        def send_welcome(message):
            help_text = """
🎬 Multi-Playlist YouTube Streamer Bot

Available commands:
/start [duration] - Start streaming for specified duration (minutes)
/stop - Stop current stream
/status - Show current streaming status
/playlists - List configured playlists
/next - Skip to next video
/ad - Insert advertisement now
/config - Show current configuration
/health - System health check
/stats - Streaming statistics
/add_playlist [playlist_id] [name] [type] - Add new playlist
"""
            self.bot.reply_to(message, help_text)
        
        @self.bot.message_handler(commands=['status'])
        def get_status(message):
            status_text = self.get_status_text()
            self.bot.reply_to(message, status_text)
        
        @self.bot.message_handler(commands=['playlists'])
        def list_playlists(message):
            playlist_text = self.get_playlists_text()
            self.bot.reply_to(message, playlist_text)
        
        @self.bot.message_handler(commands=['ad'])
        def insert_ad(message):
            if self.session_active:
                self.ad_block_active = True
                self.bot.reply_to(message, "✅ Advertisement will be played next")
            else:
                self.bot.reply_to(message, "❌ No active streaming session")
        
        @self.bot.message_handler(commands=['next'])
        def skip_video(message):
            if self.session_active and self.current_process:
                self.bot.reply_to(message, "⏭️ Skipping to next video...")
                self.current_process.terminate()
            else:
                self.bot.reply_to(message, "❌ No active stream to skip")
        
        @self.bot.message_handler(commands=['health'])
        def health_check(message):
            health = self.perform_health_check()
            status_text = f"🟢 System Health: {health['status']}\n"
            status_text += f"CPU: {health['cpu']}%\n"
            status_text += f"Memory: {health['memory']}%\n"
            status_text += f"Disk: {health['disk']}%\n"
            status_text += f"Uptime: {health['uptime']}"
            self.bot.reply_to(message, status_text)
        
        @self.bot.message_handler(commands=['stats'])
        def get_stats(message):
            stats_text = self.get_statistics_text()
            self.bot.reply_to(message, stats_text)
        
        @self.bot.message_handler(commands=['config'])
        def show_config(message):
            config_text = self.get_configuration_text()
            self.bot.reply_to(message, config_text)
    
    def setup_web_routes(self):
        """Setup Flask web routes"""
        if not self.web_app:
            return
        
        @self.web_app.route('/')
        def dashboard():
            return render_template('multi_playlist_dashboard.html')
        
        @self.web_app.route('/api/status')
        def api_status():
            return jsonify(self.get_detailed_status())
        
        @self.web_app.route('/api/playlists')
        def api_playlists():
            return jsonify(self.get_playlists_status())
        
        @self.web_app.route('/api/videos')
        def api_videos():
            return jsonify(self.get_current_queue())
        
        @self.web_app.route('/api/stats')
        def api_stats():
            return jsonify(self.get_detailed_statistics())
        
        @self.web_app.route('/api/control/start', methods=['POST'])
        def api_start():
            duration = request.json.get('duration', 60)  # minutes
            success = self.start_streaming(duration)
            return jsonify({'success': success, 'message': 'Stream started' if success else 'Failed to start stream'})
        
        @self.web_app.route('/api/control/stop', methods=['POST'])
        def api_stop():
            success = self.stop_streaming()
            return jsonify({'success': success, 'message': 'Stream stopped' if success else 'Failed to stop stream'})
        
        @self.web_app.route('/api/control/next', methods=['POST'])
        def api_next():
            if self.session_active and self.current_process:
                self.current_process.terminate()
                return jsonify({'success': True, 'message': 'Skipped to next video'})
            return jsonify({'success': False, 'message': 'No active stream'})
        
        @self.web_app.route('/api/control/ad', methods=['POST'])
        def api_insert_ad():
            self.ad_block_active = True
            return jsonify({'success': True, 'message': 'Advertisement queued'})
        
        @self.web_app.route('/api/health')
        def api_health():
            return jsonify(self.perform_health_check())
    
    async def fetch_playlist_videos(self, playlist_config: ContentConfig) -> List[VideoItem]:
        """Fetch videos from a YouTube playlist"""
        videos = []
        
        if not playlist_config.playlist_id:
            logger.info(f"Playlist {playlist_config.name} has no ID, generating content...")
            return self.generate_content_for_type(playlist_config)
        
        try:
            youtube = googleapiclient.discovery.build(
                'youtube', 'v3', 
                developerKey=self.config['youtube']['api_key']
            )
            
            next_page_token = None
            while True:
                request = youtube.playlistItems().list(
                    part='snippet,contentDetails',
                    playlistId=playlist_config.playlist_id,
                    maxResults=50,
                    pageToken=next_page_token
                )
                
                response = request.execute()
                
                for item in response.get('items', []):
                    snippet = item['snippet']
                    video_id = snippet['resourceId']['videoId']
                    
                    # Get video duration
                    video_request = youtube.videos().list(
                        part='contentDetails',
                        id=video_id
                    )
                    video_response = video_request.execute()
                    
                    if video_response['items']:
                        duration_str = video_response['items'][0]['contentDetails']['duration']
                        duration = self.parse_iso8601_duration(duration_str)
                        
                        video_item = VideoItem(
                            video_id=video_id,
                            title=snippet['title'],
                            duration=duration,
                            url=f"https://www.youtube.com/watch?v={video_id}",
                            thumbnail=snippet.get('thumbnails', {}).get('high', {}).get('url', ''),
                            content_type=playlist_config.content_type,
                            playlist_id=playlist_config.playlist_id,
                            priority=playlist_config.priority
                        )
                        videos.append(video_item)
                
                next_page_token = response.get('nextPageToken')
                if not next_page_token:
                    break
            
            logger.info(f"Fetched {len(videos)} videos from playlist {playlist_config.name}")
            
        except Exception as e:
            logger.error(f"Error fetching playlist {playlist_config.playlist_id}: {e}")
        
        return videos
    
    def parse_iso8601_duration(self, duration_str: str) -> int:
        """Parse ISO 8601 duration to seconds"""
        import re
        
        # Match PT#H#M#S pattern
        match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', duration_str)
        if not match:
            return 0
        
        hours = int(match.group(1) or 0)
        minutes = int(match.group(2) or 0)
        seconds = int(match.group(3) or 0)
        
        return hours * 3600 + minutes * 60 + seconds
    
    def generate_content_for_type(self, config: ContentConfig) -> List[VideoItem]:
        """Generate content for types that don't use playlists"""
        videos = []
        
        if config.content_type == 'advertisement':
            # Generate ad content
            ad_videos = [
                {
                    'title': 'Advertisement - Subscribe to our channel!',
                    'duration': 30,
                    'content': 'Subscribe to our channel for more content!'
                },
                {
                    'title': 'Advertisement - Check out our website',
                    'duration': 45,
                    'content': 'Visit our website for exclusive content and merchandise!'
                },
                {
                    'title': 'Advertisement - Follow us on social media',
                    'duration': 20,
                    'content': 'Follow us on social media for updates and behind-the-scenes content!'
                }
            ]
            
            for i, ad in enumerate(ad_videos):
                video_item = VideoItem(
                    video_id=f"generated_ad_{i}",
                    title=ad['title'],
                    duration=ad['duration'],
                    url="",
                    thumbnail="",
                    content_type="advertisement",
                    playlist_id=config.playlist_id,
                    priority=config.priority
                )
                videos.append(video_item)
        
        elif config.content_type == 'promo':
            # Generate promotional content
            promo_videos = [
                {
                    'title': 'Promo - New series coming soon',
                    'duration': 60,
                    'content': 'Stay tuned for our new series launching next month!'
                },
                {
                    'title': 'Promo - Behind the scenes',
                    'duration': 90,
                    'content': 'Get a behind-the-scenes look at our production process!'
                }
            ]
            
            for i, promo in enumerate(promo_videos):
                video_item = VideoItem(
                    video_id=f"generated_promo_{i}",
                    title=promo['title'],
                    duration=promo['duration'],
                    url="",
                    thumbnail="",
                    content_type="promo",
                    playlist_id=config.playlist_id,
                    priority=config.priority
                )
                videos.append(video_item)
        
        return videos
    
    async def load_all_playlists(self):
        """Load all configured playlists"""
        logger.info("Loading all playlist configurations...")
        
        for playlist_config_dict in self.config['youtube']['playlist_configs']:
            if not playlist_config_dict['enabled']:
                continue
                
            config = ContentConfig(**playlist_config_dict)
            videos = await self.fetch_playlist_videos(config)
            
            self.content_queues[config.content_type] = videos
            logger.info(f"Loaded {len(videos)} videos for {config.content_type}")
        
        # Initialize tracking dictionaries
        for content_type in self.content_queues.keys():
            self.last_content_play[content_type] = datetime.min
            self.consecutive_count[content_type] = 0
    
    def select_next_video(self) -> Optional[VideoItem]:
        """Smart video selection based on scheduling rules"""
        if not self.content_queues:
            logger.warning("No content loaded")
            return None
        
        # Check for emergency advertisement
        if self.ad_block_active:
            ad_videos = self.content_queues.get('advertisement', [])
            if ad_videos:
                self.ad_block_active = False
                selected = random.choice(ad_videos)
                logger.info(f"Playing emergency advertisement: {selected.title}")
                return selected
        
        candidates = []
        
        for content_type, videos in self.content_queues.items():
            if not videos:
                continue
            
            config = self.get_config_for_type(content_type)
            if not config or not config.enabled:
                continue
            
            # Check minimum interval
            last_play = self.last_content_play.get(content_type, datetime.min)
            time_since_last = datetime.now() - last_play
            min_interval = timedelta(minutes=config.min_interval_minutes)
            
            if time_since_last < min_interval:
                continue
            
            # Check consecutive limit
            consecutive = self.consecutive_count.get(content_type, 0)
            if consecutive >= config.max_consecutive:
                continue
            
            # Calculate score based on priority and recency
            for video in videos:
                score = config.weight * video.priority * config.priority
                
                # Penalize recently played videos
                if video.last_played:
                    days_since = (datetime.now() - video.last_played).days
                    score *= (1 + days_since / 7)  # Boost older content
                
                candidates.append((score, video))
        
        if not candidates:
            logger.warning("No valid candidates found, using fallback")
            return self.get_fallback_video()
        
        # Sort by score and select
        candidates.sort(key=lambda x: x[0], reverse=True)
        selected = candidates[0][1]
        
        # Update tracking
        content_type = selected.content_type
        self.consecutive_count[content_type] = self.consecutive_count.get(content_type, 0) + 1
        self.last_content_play[content_type] = datetime.now()
        
        # Reset consecutive counts for other types
        for ct in self.consecutive_count:
            if ct != content_type:
                self.consecutive_count[ct] = 0
        
        logger.info(f"Selected video: {selected.title} ({selected.content_type})")
        return selected
    
    def get_config_for_type(self, content_type: str) -> Optional[ContentConfig]:
        """Get configuration for content type"""
        for config_dict in self.config['youtube']['playlist_configs']:
            if config_dict['content_type'] == content_type:
                return ContentConfig(**config_dict)
        return None
    
    def get_fallback_video(self) -> Optional[VideoItem]:
        """Get fallback video when no candidates available"""
        all_videos = []
        for videos in self.content_queues.values():
            all_videos.extend(videos)
        
        if all_videos:
            return random.choice(all_videos)
        
        return None
    
    def download_video(self, video: VideoItem) -> Optional[str]:
        """Download video using yt-dlp"""
        if not video.url:
            logger.warning(f"No URL for video {video.title}")
            return None
        
        output_path = Path(f"downloads/{video.video_id}.%(ext)s")
        output_path.parent.mkdir(exist_ok=True)
        
        command = [
            "yt-dlp",
            "--format", "best[height<=1080]",
            "--output", str(output_path),
            video.url,
            "--no-playlist"
        ]
        
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            if result.returncode == 0:
                # Find downloaded file
                downloaded_files = list(output_path.parent.glob(f"{video.video_id}.*"))
                if downloaded_files:
                    return str(downloaded_files[0])
            else:
                logger.error(f"Download failed for {video.title}: {result.stderr}")
        
        except subprocess.TimeoutExpired:
            logger.error(f"Download timeout for {video.title}")
        except Exception as e:
            logger.error(f"Error downloading {video.title}: {e}")
        
        return None
    
    def stream_video(self, video_file: str, video: VideoItem) -> bool:
        """Stream video using FFmpeg"""
        if not self.config['youtube']['stream_key']:
            logger.error("No YouTube stream key configured")
            return False
        
        rtmp_url = f"{self.config['streaming']['rtmp_url']}{self.config['youtube']['stream_key']}"
        
        # Build FFmpeg command
        command = [
            self.config['streaming']['ffmpeg_path'],
            "-i", video_file,
            "-c:v", "libx264",
            "-preset", self.config['streaming']['preset'],
            "-crf", str(self.config['streaming']['crf']),
            "-maxrate", self.config['streaming']['bitrate'],
            "-bufsize", "10000k",
            "-c:a", "aac",
            "-b:a", self.config['streaming']['audio_bitrate'],
            "-ar", "44100",
            "-ac", "2",
            "-f", "flv",
            rtmp_url
        ]
        
        try:
            logger.info(f"Starting stream: {video.title}")
            self.current_process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            # Monitor stream
            return self.monitor_stream(video)
            
        except Exception as e:
            logger.error(f"Error starting stream: {e}")
            return False
    
    def monitor_stream(self, video: VideoItem) -> bool:
        """Monitor stream for errors and completion"""
        start_time = time.time()
        
        while self.current_process and self.current_process.poll() is None:
            # Check if stream is running properly
            if time.time() - start_time > 10:  # Wait at least 10 seconds
                logger.info(f"Stream running: {video.title}")
                return True
            
            time.sleep(1)
        
        # Process ended
        if self.current_process:
            stdout, stderr = self.current_process.communicate()
            logger.error(f"Stream ended with code {self.current_process.returncode}")
            if stderr:
                logger.error(f"FFmpeg error: {stderr.decode()}")
        
        return False
    
    async def streaming_loop(self, duration_minutes: int = None):
        """Main streaming loop"""
        session_id = str(int(time.time()))
        session = StreamSession(id=session_id, start_time=datetime.now())
        
        try:
            # Add to database
            db_session = self.Session()
            db_session.add(session)
            db_session.commit()
            
            self.session_active = True
            self.stats['total_sessions'] += 1
            
            end_time = None
            if duration_minutes:
                end_time = datetime.now() + timedelta(minutes=duration_minutes)
            
            logger.info(f"Starting streaming session: {session_id}")
            
            while self.session_active:
                # Check duration limit
                if end_time and datetime.now() > end_time:
                    logger.info("Duration limit reached, stopping stream")
                    break
                
                # Select next video
                video = self.select_next_video()
                if not video:
                    logger.error("No video selected, stopping")
                    break
                
                self.current_video = video
                
                # Download video
                logger.info(f"Downloading: {video.title}")
                video_file = self.download_video(video)
                
                if not video_file:
                    logger.error(f"Failed to download {video.title}")
                    continue
                
                # Stream video
                success = self.stream_video(video_file, video)
                
                if success:
                    # Update statistics
                    self.stats['videos_played'] += 1
                    session.total_videos_played += 1
                    session.current_video = video.video_id
                    
                    # Update video play count
                    video.play_count += 1
                    video.last_played = datetime.now()
                    
                    # Update database
                    db_session.commit()
                    
                    logger.info(f"Successfully streamed: {video.title}")
                else:
                    self.stats['errors'] += 1
                    self.stats['last_error'] = f"Failed to stream {video.title}"
                    logger.error(f"Failed to stream {video.title}")
                
                # Clean up downloaded file
                try:
                    os.remove(video_file)
                except:
                    pass
                
                # Small delay between videos
                await asyncio.sleep(2)
        
        except Exception as e:
            logger.error(f"Error in streaming loop: {e}")
            self.stats['errors'] += 1
            self.stats['last_error'] = str(e)
        
        finally:
            self.session_active = False
            self.current_video = None
            self.current_process = None
            
            # Update session end time
            session.end_time = datetime.now()
            session.total_runtime = int((session.end_time - session.start_time).total_seconds())
            db_session.commit()
            db_session.close()
            
            logger.info(f"Streaming session ended: {session_id}")
    
    def start_streaming(self, duration_minutes: int = None) -> bool:
        """Start the streaming process"""
        try:
            # Load playlists first
            asyncio.run(self.load_all_playlists())
            
            # Start streaming loop
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(self.streaming_loop(duration_minutes))
            
            return True
        except Exception as e:
            logger.error(f"Error starting stream: {e}")
            return False
    
    def stop_streaming(self) -> bool:
        """Stop the streaming process"""
        try:
            self.session_active = False
            
            if self.current_process:
                self.current_process.terminate()
                self.current_process = None
            
            logger.info("Streaming stopped")
            return True
        except Exception as e:
            logger.error(f"Error stopping stream: {e}")
            return False
    
    def get_status_text(self) -> str:
        """Get current status for Telegram bot"""
        status = "🟢 LIVE STREAMING" if self.session_active else "⭕ STOPPED"
        current = f"Current: {self.current_video.title if self.current_video else 'None'}"
        
        stats_text = f"""
📺 Multi-Playlist YouTube Streamer
━━━━━━━━━━━━━━━━━━━━━━
Status: {status}
{current}

📊 Statistics:
• Total Sessions: {self.stats['total_sessions']}
• Videos Played: {self.stats['videos_played']}
• Errors: {self.stats['errors']}
• Uptime: {self.get_uptime_str()}
"""
        return stats_text
    
    def get_playlists_text(self) -> str:
        """Get playlist configuration text"""
        text = "📋 Configured Playlists:\n━━━━━━━━━━━━━━━━━━━━━\n"
        
        for config_dict in self.config['youtube']['playlist_configs']:
            enabled = "✅" if config_dict['enabled'] else "❌"
            text += f"{enabled} {config_dict['name']}\n"
            text += f"   Type: {config_dict['content_type']}\n"
            text += f"   Priority: {config_dict['priority']}\n"
            text += f"   Weight: {config_dict['weight']}\n\n"
        
        return text
    
    def get_configuration_text(self) -> str:
        """Get current configuration text"""
        stream_config = self.config['streaming']
        scheduler_config = self.config['scheduler']
        
        return f"""
⚙️ Current Configuration:
━━━━━━━━━━━━━━━━━━━━━
🎬 Streaming:
• Quality: {stream_config['quality']}
• Bitrate: {stream_config['bitrate']}
• Preset: {stream_config['preset']}

📅 Scheduling:
• Pre-roll Ads: {scheduler_config['pre_roll_ad']}
• Mid-roll Frequency: Every {scheduler_config['mid_roll_frequency']} videos
• Post-roll Ads: {scheduler_config['post_roll_ad']}

🔧 System:
• Web Dashboard: {'✅' if self.config['web']['enabled'] else '❌'}
• Telegram Bot: {'✅' if self.config['telegram']['enabled'] else '❌'}
• Discord Alerts: {'✅' if self.config['discord']['enabled'] else '❌'}
"""
    
    def get_detailed_status(self) -> Dict:
        """Get detailed status for web API"""
        return {
            'session_active': self.session_active,
            'current_video': {
                'title': self.current_video.title if self.current_video else None,
                'video_id': self.current_video.video_id if self.current_video else None,
                'content_type': self.current_video.content_type if self.current_video else None,
                'duration': self.current_video.duration if self.current_video else None
            } if self.current_video else None,
            'statistics': self.stats,
            'uptime': self.get_uptime_str(),
            'content_queues': {
                content_type: len(videos) 
                for content_type, videos in self.content_queues.items()
            }
        }
    
    def get_playlists_status(self) -> Dict:
        """Get playlists status"""
        return {
            'playlists': self.config['youtube']['playlist_configs'],
            'loaded_content': {
                content_type: len(videos) 
                for content_type, videos in self.content_queues.items()
            }
        }
    
    def get_current_queue(self) -> List[Dict]:
        """Get current content queue"""
        queue = []
        for content_type, videos in self.content_queues.items():
            for video in videos[:5]:  # Show first 5 videos of each type
                queue.append({
                    'title': video.title,
                    'content_type': video.content_type,
                    'duration': video.duration,
                    'priority': video.priority
                })
        return queue
    
    def get_detailed_statistics(self) -> Dict:
        """Get detailed statistics"""
        db_session = self.Session()
        
        # Get session statistics
        sessions = db_session.query(StreamSession).all()
        total_runtime = sum(session.total_runtime for session in sessions)
        avg_runtime = total_runtime / len(sessions) if sessions else 0
        
        # Get content statistics
        content_stats = {}
        for content_type in self.content_queues.keys():
            videos = db_session.query(PlaylistContent).filter(
                PlaylistContent.content_type == content_type
            ).all()
            
            content_stats[content_type] = {
                'total_videos': len(videos),
                'total_plays': sum(video.play_count for video in videos),
                'avg_duration': sum(video.duration for video in videos) / len(videos) if videos else 0
            }
        
        db_session.close()
        
        return {
            'sessions': {
                'total': len(sessions),
                'total_runtime_seconds': total_runtime,
                'average_runtime_seconds': avg_runtime
            },
            'content': content_stats,
            'system': self.stats
        }
    
    def get_uptime_str(self) -> str:
        """Get uptime string"""
        uptime = datetime.now() - self.stats['uptime_start']
        hours, remainder = divmod(int(uptime.total_seconds()), 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours}h {minutes}m {seconds}s"
    
    def perform_health_check(self) -> Dict:
        """Perform system health check"""
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = (disk.used / disk.total) * 100
            
            # Process status
            process_running = self.current_process is not None and self.current_process.poll() is None
            
            overall_status = "healthy"
            if cpu_percent > 80 or memory_percent > 80 or disk_percent > 80:
                overall_status = "warning"
            if cpu_percent > 95 or memory_percent > 95 or disk_percent > 95:
                overall_status = "critical"
            
            return {
                'status': overall_status,
                'cpu': round(cpu_percent, 1),
                'memory': round(memory_percent, 1),
                'disk': round(disk_percent, 1),
                'process_running': process_running,
                'uptime': self.get_uptime_str()
            }
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def start_web_server(self):
        """Start web server in background thread"""
        if self.web_app and self.config['web']['enabled']:
            def run_server():
                self.web_app.run(
                    host=self.config['web']['host'],
                    port=self.config['web']['port'],
                    debug=False
                )
            
            server_thread = threading.Thread(target=run_server, daemon=True)
            server_thread.start()
            logger.info(f"Web server started on port {self.config['web']['port']}")
    
    def start_telegram_polling(self):
        """Start Telegram bot polling"""
        if self.bot:
            try:
                self.bot.infinity_polling(timeout=10, long_polling_timeout=5)
            except Exception as e:
                logger.error(f"Telegram polling error: {e}")
    
    def add_playlist(self, playlist_id: str, name: str, content_type: str, 
                    priority: int = 5, weight: float = 1.0) -> bool:
        """Add new playlist configuration"""
        try:
            new_config = {
                'name': name,
                'playlist_id': playlist_id,
                'content_type': content_type,
                'priority': priority,
                'min_interval_minutes': 0,
                'max_consecutive': 5,
                'weight': weight,
                'enabled': True
            }
            
            self.config['youtube']['playlist_configs'].append(new_config)
            
            # Save configuration
            with open(self.config_path, 'w') as f:
                json.dump(self.config, f, indent=2)
            
            logger.info(f"Added playlist: {name}")
            return True
        except Exception as e:
            logger.error(f"Error adding playlist: {e}")
            return False


def main():
    """Main entry point"""
    streamer = MultiPlaylistStreamer()
    
    # Start web server
    streamer.start_web_server()
    
    # Start Telegram polling if enabled
    if streamer.config['telegram']['enabled']:
        telegram_thread = threading.Thread(target=streamer.start_telegram_polling, daemon=True)
        telegram_thread.start()
    
    # Start interactive mode
    print("\n🎬 Multi-Playlist YouTube Streamer")
    print("=================================")
    print("Commands:")
    print("1. Start streaming")
    print("2. Stop streaming")
    print("3. Show status")
    print("4. Add playlist")
    print("5. Show playlists")
    print("6. Show statistics")
    print("7. Health check")
    print("8. Add advertisement")
    print("9. Exit")
    print("=================================")
    
    while True:
        try:
            choice = input("\nSelect option (1-9): ").strip()
            
            if choice == '1':
                duration = input("Duration in minutes (or press Enter for continuous): ").strip()
                duration_minutes = int(duration) if duration.isdigit() else None
                
                # Start streaming in separate thread
                stream_thread = threading.Thread(
                    target=streamer.start_streaming,
                    args=(duration_minutes,),
                    daemon=True
                )
                stream_thread.start()
                print("✅ Streaming started")
                
            elif choice == '2':
                streamer.stop_streaming()
                print("⏹️ Streaming stopped")
                
            elif choice == '3':
                status = streamer.get_status_text()
                print(status)
                
            elif choice == '4':
                playlist_id = input("Playlist ID: ").strip()
                name = input("Playlist name: ").strip()
                content_type = input("Content type (regular/advertisement/promo): ").strip()
                
                priority = input("Priority (1-10, default 5): ").strip() or "5"
                weight = input("Weight (default 1.0): ").strip() or "1.0"
                
                success = streamer.add_playlist(
                    playlist_id, name, content_type,
                    int(priority), float(weight)
                )
                
                if success:
                    print("✅ Playlist added")
                else:
                    print("❌ Failed to add playlist")
                    
            elif choice == '5':
                playlists = streamer.get_playlists_text()
                print(playlists)
                
            elif choice == '6':
                stats = streamer.get_statistics_text()
                print(stats)
                
            elif choice == '7':
                health = streamer.perform_health_check()
                print(f"Health: {health}")
                
            elif choice == '8':
                streamer.ad_block_active = True
                print("✅ Advertisement queued")
                
            elif choice == '9':
                print("👋 Goodbye!")
                break
                
            else:
                print("Invalid option")
                
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            logger.error(f"Error in main loop: {e}")
            print(f"Error: {e}")


if __name__ == "__main__":
    main()