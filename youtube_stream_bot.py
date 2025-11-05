#!/usr/bin/env python3
"""
YouTube 24-Hour Livestream Automation System
Author: MiniMax Agent
Created: 2025-11-05

Comprehensive system for creating autonomous 24-hour YouTube livestreams
from YouTube playlists with real-time overlays, bot controls, and monitoring.
"""

import os
import sys
import json
import time
import logging
import asyncio
import subprocess
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import signal
import psutil
import requests
from pathlib import Path

# Third-party imports (install with pip)
try:
    import telegram
    from telegram.ext import Application, CommandHandler, ContextTypes
    from youtube_dl import YoutubeDL
    import yt_dlp
except ImportError as e:
    print(f"Missing required package: {e}")
    print("Please install: pip install python-telegram-bot yt-dlp psutil")
    sys.exit(1)

class YouTubeStreamer:
    """
    Main orchestrator for 24-hour YouTube livestream automation
    """
    
    def __init__(self, config_path: str = "config.json"):
        self.config = self.load_config(config_path)
        self.playlist_url = "https://www.youtube.com/watch?v=1kxx29S8tGM&list=PLnAweRQQBs3zcLjIfFUfWSc-_uslTbeBL&pp=gAQB0gcJCbAEOCosWNin"
        self.videos_queue = []
        self.current_video = None
        self.current_video_index = 0
        self.stream_process = None
        self.is_streaming = False
        self.start_time = None
        self.stream_duration = 0
        self.bot_app = None
        self.setup_logging()
        
        # Health monitoring
        self.last_health_check = time.time()
        self.error_count = 0
        self.max_errors = 10
        
    def load_config(self, config_path: str) -> dict:
        """Load configuration from JSON file"""
        default_config = {
            "youtube": {
                "stream_key": "YOUR_YOUTUBE_STREAM_KEY_HERE",
                "rtmp_url": "rtmp://a.rtmp.youtube.com/live2/",
                "stream_quality": "1080p60",
                "video_codec": "libx264",
                "audio_codec": "aac"
            },
            "bot": {
                "token": "YOUR_TELEGRAM_BOT_TOKEN_HERE",
                "chat_id": "YOUR_CHAT_ID_HERE",
                "allowed_users": []
            },
            "stream": {
                "target_duration_hours": 24,
                "buffer_videos": 5,
                "check_interval_seconds": 30,
                "overlay_enabled": True,
                "logo_position": "bottom-right",
                "font_size": 24
            },
            "monitoring": {
                "discord_webhook": "",
                "disk_space_threshold": 10,  # GB
                "max_log_size": 100,  # MB
                "health_check_interval": 60  # seconds
            },
            "paths": {
                "videos_dir": "./cached_videos",
                "logs_dir": "./logs",
                "temp_dir": "./temp",
                "overlays_dir": "./overlays"
            }
        }
        
        try:
            if os.path.exists(config_path):
                with open(config_path, 'r') as f:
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
        except Exception as e:
            logging.error(f"Error loading config: {e}")
            
        # Save default config if it doesn't exist
        try:
            os.makedirs(os.path.dirname(config_path), exist_ok=True)
            with open(config_path, 'w') as f:
                json.dump(default_config, f, indent=4)
            logging.info(f"Created default config at {config_path}")
        except Exception as e:
            logging.error(f"Error creating default config: {e}")
            
        return default_config
    
    def setup_logging(self):
        """Configure logging system"""
        log_dir = Path(self.config["paths"]["logs_dir"])
        log_dir.mkdir(exist_ok=True)
        
        log_file = log_dir / f"streamer_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        self.logger.info("YouTube Streamer initialized")
    
    async def fetch_playlist_videos(self) -> List[Dict]:
        """Fetch all videos from YouTube playlist"""
        self.logger.info("Fetching videos from playlist...")
        
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
            'force_json': True,
            'writesubtitles': False,
            'writeautomaticsub': False,
        }
        
        videos = []
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                playlist_info = ydl.extract_info(self.playlist_url, download=False)
                
                if 'entries' in playlist_info:
                    for entry in playlist_info['entries']:
                        if entry and 'id' in entry:
                            video_info = {
                                'id': entry['id'],
                                'title': entry.get('title', 'Unknown'),
                                'duration': entry.get('duration', 0),
                                'uploader': entry.get('uploader', 'Unknown'),
                                'view_count': entry.get('view_count', 0),
                                'url': f"https://www.youtube.com/watch?v={entry['id']}"
                            }
                            videos.append(video_info)
                            
                self.logger.info(f"Found {len(videos)} videos in playlist")
                return videos
                
        except Exception as e:
            self.logger.error(f"Error fetching playlist: {e}")
            return []
    
    def download_video(self, video_info: Dict) -> Optional[str]:
        """Download a video for streaming"""
        video_id = video_info['id']
        output_dir = Path(self.config["paths"]["videos_dir"])
        output_dir.mkdir(exist_ok=True)
        
        output_path = output_dir / f"{video_id}.%(ext)s"
        
        ydl_opts = {
            'format': 'best[height<=1080][fps<=60]/best',
            'outtmpl': str(output_path),
            'no_warnings': True,
            'quiet': True,
        }
        
        try:
            self.logger.info(f"Downloading video: {video_info['title']}")
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([video_info['url']])
                
            # Find the downloaded file
            for ext in ['mp4', 'mkv', 'webm']:
                file_path = output_dir / f"{video_id}.{ext}"
                if file_path.exists():
                    self.logger.info(f"Downloaded video to: {file_path}")
                    return str(file_path)
                    
            return None
            
        except Exception as e:
            self.logger.error(f"Error downloading video {video_id}: {e}")
            return None
    
    def create_ffmpeg_overlay_filter(self, video_path: str) -> str:
        """Create FFmpeg filter complex for overlays"""
        filters = []
        
        if self.config["stream"]["overlay_enabled"]:
            # Logo overlay
            logo_path = Path(self.config["paths"]["overlays_dir"]) / "logo.png"
            if logo_path.exists():
                position = self.config["stream"]["logo_position"]
                if position == "bottom-right":
                    x = "main_w-overlay_w-20"
                    y = "main_h-overlay_h-20"
                elif position == "top-left":
                    x = "20"
                    y = "20"
                elif position == "top-right":
                    x = "main_w-overlay_w-20"
                    y = "20"
                else:  # bottom-left
                    x = "20"
                    y = "main_h-overlay_h-20"
                    
                filters.append(f"[1:v]scale=iw/5:ih/5[overlay]")
                filters.append(f"[0:v][overlay]overlay={x}:{y}")
            
            # Timestamp overlay
            filters.append("drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='%{localtime\\:%H\\\\:%M\\\\:%S}':fontcolor=white:fontsize=24:x=w-tw-50:y=h-th-50:box=1:boxcolor=black@0.5:boxborderw=5")
            
            # Now playing overlay
            if self.current_video:
                title = self.current_video['title'][:50] + "..." if len(self.current_video['title']) > 50 else self.current_video['title']
                filters.append(f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='Now Playing: {title}':fontcolor=white:fontsize=20:x=20:y=20:box=1:boxcolor=black@0.5:boxborderw=5")
        
        return ",".join(filters) if filters else ""
    
    def build_ffmpeg_command(self, video_path: str) -> List[str]:
        """Build FFmpeg command for streaming"""
        rtmp_url = f"{self.config['youtube']['rtmp_url']}{self.config['youtube']['stream_key']}"
        
        cmd = [
            'ffmpeg',
            '-re',  # Real-time input
            '-i', video_path,  # Input video
            '-c:v', self.config['youtube']['video_codec'],  # Video codec
            '-preset', 'fast',  # Encoding preset
            '-crf', '23',  # Quality
            '-maxrate', '6000k',  # Max bitrate
            '-bufsize', '12000k',  # Buffer size
            '-c:a', self.config['youtube']['audio_codec'],  # Audio codec
            '-ar', '48000',  # Audio sample rate
            '-b:a', '160k',  # Audio bitrate
            '-f', 'flv',  # Output format
            rtmp_url  # RTMP URL
        ]
        
        # Add overlay filters if enabled
        if self.config["stream"]["overlay_enabled"]:
            overlay_filter = self.create_ffmpeg_overlay_filter(video_path)
            if overlay_filter:
                cmd.insert(-2, '-filter_complex')
                cmd.insert(-2, overlay_filter)
        
        return cmd
    
    def start_streaming(self, target_duration: int = None) -> bool:
        """Start the streaming process"""
        if not target_duration:
            target_duration = self.config["stream"]["target_duration_hours"] * 3600  # Convert to seconds
            
        self.logger.info(f"Starting stream for {target_duration/3600:.1f} hours")
        
        if not self.videos_queue:
            self.logger.error("No videos in queue")
            return False
            
        self.is_streaming = True
        self.start_time = time.time()
        self.stream_duration = target_duration
        
        # Start streaming in a separate thread
        stream_thread = threading.Thread(target=self._stream_worker, args=(target_duration,))
        stream_thread.daemon = True
        stream_thread.start()
        
        return True
    
    def _stream_worker(self, target_duration: int):
        """Worker thread for streaming videos sequentially"""
        try:
            while self.is_streaming and time.time() - self.start_time < target_duration:
                if not self.videos_queue:
                    self.logger.warning("No videos in queue, waiting...")
                    time.sleep(30)
                    continue
                
                # Get current video
                if self.current_video_index >= len(self.videos_queue):
                    self.current_video_index = 0  # Loop back to first video
                    
                self.current_video = self.videos_queue[self.current_video_index]
                self.logger.info(f"Streaming video {self.current_video_index + 1}/{len(self.videos_queue)}: {self.current_video['title']}")
                
                # Download video if not cached
                video_path = self.download_video(self.current_video)
                if not video_path:
                    self.logger.error(f"Failed to download video: {self.current_video['title']}")
                    self.current_video_index += 1
                    continue
                
                # Build and start FFmpeg command
                ffmpeg_cmd = self.build_ffmpeg_command(video_path)
                self.logger.info(f"FFmpeg command: {' '.join(ffmpeg_cmd)}")
                
                try:
                    self.stream_process = subprocess.Popen(
                        ffmpeg_cmd,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        universal_newlines=True
                    )
                    
                    # Wait for video to complete or process to fail
                    while self.stream_process.poll() is None:
                        if not self.is_streaming:
                            self.stream_process.terminate()
                            break
                        time.sleep(1)
                        
                    if self.stream_process.returncode != 0:
                        self.logger.error(f"FFmpeg process failed with code: {self.stream_process.returncode}")
                        self.error_count += 1
                    else:
                        self.logger.info("Video streaming completed")
                        self.error_count = 0
                        
                except Exception as e:
                    self.logger.error(f"Error starting stream process: {e}")
                    self.error_count += 1
                
                # Move to next video
                self.current_video_index += 1
                
                # Reset error count if we've made progress
                if self.error_count > 0:
                    self.error_count = max(0, self.error_count - 1)
                
        except Exception as e:
            self.logger.error(f"Stream worker error: {e}")
        finally:
            self.is_streaming = False
            if self.stream_process:
                self.stream_process.terminate()
            self.logger.info("Streaming stopped")
    
    def stop_streaming(self):
        """Stop the streaming process"""
        self.logger.info("Stopping stream...")
        self.is_streaming = False
        
        if self.stream_process:
            try:
                self.stream_process.terminate()
                self.stream_process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.stream_process.kill()
            except Exception as e:
                self.logger.error(f"Error stopping stream process: {e}")
    
    def get_status(self) -> Dict:
        """Get current streaming status"""
        uptime = 0
        if self.start_time:
            uptime = time.time() - self.start_time
            
        return {
            "is_streaming": self.is_streaming,
            "uptime_seconds": int(uptime),
            "uptime_formatted": str(timedelta(seconds=int(uptime))),
            "current_video": self.current_video['title'] if self.current_video else None,
            "video_index": self.current_video_index + 1 if self.current_video else 0,
            "total_videos": len(self.videos_queue),
            "target_duration": f"{self.config['stream']['target_duration_hours']} hours",
            "error_count": self.error_count,
            "start_time": datetime.fromtimestamp(self.start_time).isoformat() if self.start_time else None
        }
    
    def health_check(self) -> Dict:
        """Perform system health check"""
        health = {
            "timestamp": datetime.now().isoformat(),
            "status": "healthy",
            "checks": {}
        }
        
        # Check disk space
        disk_usage = psutil.disk_usage('/')
        free_gb = disk_usage.free / (1024**3)
        health["checks"]["disk_space"] = {
            "free_gb": round(free_gb, 2),
            "status": "ok" if free_gb > self.config["monitoring"]["disk_space_threshold"] else "warning"
        }
        
        # Check memory
        memory = psutil.virtual_memory()
        health["checks"]["memory"] = {
            "used_percent": memory.percent,
            "available_gb": round(memory.available / (1024**3), 2),
            "status": "ok" if memory.percent < 90 else "warning"
        }
        
        # Check if FFmpeg is running
        ffmpeg_running = False
        if self.stream_process and self.stream_process.poll() is None:
            ffmpeg_running = True
            
        health["checks"]["ffmpeg"] = {
            "running": ffmpeg_running,
            "status": "ok" if ffmpeg_running else "warning"
        }
        
        # Overall health status
        if any(check["status"] == "critical" for check in health["checks"].values()):
            health["status"] = "critical"
        elif any(check["status"] == "warning" for check in health["checks"].values()):
            health["status"] = "warning"
            
        return health
    
    async def setup_bot(self):
        """Setup Telegram bot for control"""
        if not self.config["bot"]["token"] or self.config["bot"]["token"] == "YOUR_TELEGRAM_BOT_TOKEN_HERE":
            self.logger.warning("Telegram bot token not configured")
            return
            
        try:
            # Create application
            self.bot_app = Application.builder().token(self.config["bot"]["token"]).build()
            
            # Add command handlers
            self.bot_app.add_handler(CommandHandler("start", self.start_command))
            self.bot_app.add_handler(CommandHandler("stop", self.stop_command))
            self.bot_app.add_handler(CommandHandler("status", self.status_command))
            self.bot_app.add_handler(CommandHandler("health", self.health_command))
            self.bot_app.add_handler(CommandHandler("queue", self.queue_command))
            
            # Start the bot
            self.bot_app.run_polling()
            
        except Exception as e:
            self.logger.error(f"Error setting up bot: {e}")
    
    async def start_command(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        if not self.check_user_permissions(update):
            return
            
        try:
            duration_str = update.message.text.split()[1] if len(update.message.text.split()) > 1 else "24"
            duration = int(duration_str) * 3600  # Convert hours to seconds
            
            if self.start_streaming(duration):
                await update.message.reply_text(f"✅ Stream started for {duration/3600:.1f} hours")
                await self.send_status_update()
            else:
                await update.message.reply_text("❌ Failed to start stream")
                
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {e}")
    
    async def stop_command(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /stop command"""
        if not self.check_user_permissions(update):
            return
            
        try:
            self.stop_streaming()
            await update.message.reply_text("🛑 Stream stopped")
        except Exception as e:
            await update.message.reply_text(f"❌ Error: {e}")
    
    async def status_command(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /status command"""
        if not self.check_user_permissions(update):
            return
            
        status = self.get_status()
        health = self.health_check()
        
        response = f"""
📊 **Stream Status**

🎥 **Streaming**: {'Yes' if status['is_streaming'] else 'No'}
⏱️ **Uptime**: {status['uptime_formatted']}
🎬 **Current Video**: {status['current_video'] or 'None'}
📋 **Position**: {status['video_index']}/{status['total_videos']}
🎯 **Target**: {status['target_duration']}
⚠️ **Errors**: {status['error_count']}

💾 **Health**: {health['status'].title()}
"""
        
        await update.message.reply_text(response)
    
    async def health_command(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /health command"""
        if not self.check_user_permissions(update):
            return
            
        health = self.health_check()
        response = f"""
🏥 **System Health** - {health['timestamp']}

💾 **Disk Space**: {health['checks']['disk_space']['free_gb']} GB free ({health['checks']['disk_space']['status']})
🧠 **Memory**: {health['checks']['memory']['used_percent']}% used ({health['checks']['memory']['status']})
🎬 **FFmpeg**: {'Running' if health['checks']['ffmpeg']['running'] else 'Stopped'} ({health['checks']['ffmpeg']['status']})

**Overall Status**: {health['status'].title()}
"""
        
        await update.message.reply_text(response)
    
    async def queue_command(self, update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /queue command"""
        if not self.check_user_permissions(update):
            return
            
        if not self.videos_queue:
            await update.message.reply_text("📋 Queue is empty. Fetching videos...")
            await self.refresh_playlist()
        
        response = f"""
📋 **Video Queue** ({len(self.videos_queue)} videos)

"""
        
        for i, video in enumerate(self.videos_queue[:10]):  # Show first 10
            response += f"{i+1}. {video['title'][:50]}... ({video['duration']}s)\n"
        
        if len(self.videos_queue) > 10:
            response += f"\n... and {len(self.videos_queue) - 10} more videos"
            
        await update.message.reply_text(response)
    
    def check_user_permissions(self, update) -> bool:
        """Check if user has permissions to control the bot"""
        if not self.config["bot"]["allowed_users"]:
            return True  # Allow all users if no restrictions configured
            
        user_id = str(update.effective_user.id)
        return user_id in self.config["bot"]["allowed_users"]
    
    async def send_status_update(self):
        """Send status update to configured chat"""
        if not self.bot_app or not self.config["bot"]["chat_id"]:
            return
            
        try:
            status = self.get_status()
            message = f"🔴 **Stream Status Update**\n\n"
            message += f"Status: {'Streaming' if status['is_streaming'] else 'Stopped'}\n"
            message += f"Current: {status['current_video'] or 'None'}\n"
            message += f"Position: {status['video_index']}/{status['total_videos']}\n"
            message += f"Uptime: {status['uptime_formatted']}\n"
            
            await self.bot_app.bot.send_message(
                chat_id=self.config["bot"]["chat_id"],
                text=message
            )
        except Exception as e:
            self.logger.error(f"Error sending status update: {e}")
    
    async def refresh_playlist(self):
        """Refresh the playlist and update video queue"""
        self.logger.info("Refreshing playlist...")
        self.videos_queue = await self.fetch_playlist_videos()
        self.current_video_index = 0
        self.logger.info(f"Updated queue with {len(self.videos_queue)} videos")
    
    async def run(self):
        """Main execution loop"""
        self.logger.info("Starting YouTube Streamer...")
        
        # Initial setup
        await self.refresh_playlist()
        
        # Create necessary directories
        for path in self.config["paths"].values():
            Path(path).mkdir(parents=True, exist_ok=True)
        
        # Start bot in background
        bot_task = None
        if self.config["bot"]["token"] and self.config["bot"]["token"] != "YOUR_TELEGRAM_BOT_TOKEN_HERE":
            bot_task = asyncio.create_task(self.setup_bot())
        
        # Start health monitoring
        health_monitor_task = asyncio.create_task(self.health_monitor())
        
        # Wait for completion
        try:
            if bot_task:
                await bot_task
            else:
                while True:
                    await asyncio.sleep(1)
        except KeyboardInterrupt:
            self.logger.info("Received interrupt signal")
        finally:
            self.stop_streaming()
            if bot_task:
                bot_task.cancel()
            health_monitor_task.cancel()
    
    async def health_monitor(self):
        """Background health monitoring task"""
        while True:
            try:
                health = self.health_check()
                
                # Log health status
                if health["status"] != "healthy":
                    self.logger.warning(f"Health check failed: {health['status']}")
                
                # Send Discord notification if configured
                if (health["status"] == "critical" or health["status"] == "warning") and self.config["monitoring"]["discord_webhook"]:
                    await self.send_discord_notification(health)
                
                # Auto-restart if too many errors
                if self.error_count >= self.max_errors and self.is_streaming:
                    self.logger.critical("Too many errors, restarting stream")
                    self.stop_streaming()
                    await asyncio.sleep(30)
                    self.start_streaming()
                    self.error_count = 0
                
                await asyncio.sleep(self.config["monitoring"]["health_check_interval"])
                
            except Exception as e:
                self.logger.error(f"Health monitor error: {e}")
                await asyncio.sleep(60)  # Wait longer on error
    
    async def send_discord_notification(self, health):
        """Send health notification to Discord"""
        try:
            webhook_url = self.config["monitoring"]["discord_webhook"]
            if not webhook_url:
                return
                
            embed = {
                "title": f"🚨 Stream Health Alert - {health['status'].title()}",
                "description": f"System health check at {health['timestamp']}",
                "color": 0xff0000 if health["status"] == "critical" else 0xffaa00,
                "fields": []
            }
            
            for check_name, check_data in health["checks"].items():
                embed["fields"].append({
                    "name": check_name.replace("_", " ").title(),
                    "value": f"Status: {check_data['status']}",
                    "inline": True
                })
            
            payload = {
                "embeds": [embed]
            }
            
            requests.post(webhook_url, json=payload)
            
        except Exception as e:
            self.logger.error(f"Error sending Discord notification: {e}")

async def main():
    """Main entry point"""
    streamer = YouTubeStreamer()
    await streamer.run()

if __name__ == "__main__":
    asyncio.run(main())