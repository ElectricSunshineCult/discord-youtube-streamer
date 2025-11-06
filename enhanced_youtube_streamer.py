#!/usr/bin/env python3
"""
Enhanced YouTube 24-Hour Livestream Automation System
Author: MiniMax Agent
Created: 2025-11-06

Advanced system with web dashboard, parallel processing, enhanced monitoring,
and production-grade features for 24-hour YouTube livestreams.
"""

import os
import sys
import json
import time
import logging
import asyncio
import subprocess
import threading
import aiohttp
import aiofiles
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
import signal
import psutil
import requests
import hashlib
import gzip
import shutil
from pathlib import Path
from dataclasses import dataclass, asdict
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import redis
import sqlite3
import weakref

# Web dashboard dependencies
try:
    from flask import Flask, render_template, jsonify, request, send_from_directory
    from flask_socketio import SocketIO, emit
    import plotly.graph_objs as go
    import plotly.utils
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger
    import schedule
except ImportError as e:
    print(f"Optional dependency missing: {e}")
    print("Install with: pip install flask flask-socketio plotly apscheduler schedule")

@dataclass
class StreamSession:
    """Stream session data structure"""
    session_id: str
    start_time: datetime
    end_time: Optional[datetime]
    total_duration: int
    videos_streamed: int
    current_video: Optional[Dict]
    errors_count: int
    bandwidth_usage: float
    viewer_count: int
    quality: str
    status: str  # 'active', 'completed', 'error', 'stopped'

@dataclass
class VideoInfo:
    """Enhanced video information structure"""
    id: str
    title: str
    duration: int
    uploader: str
    view_count: int
    upload_date: str
    quality: str
    file_size: int
    download_path: Optional[str]
    last_accessed: datetime
    access_count: int
    transcoded_versions: List[str]
    cache_key: str
    hash_md5: str

class EnhancedCacheManager:
    """Advanced caching system with compression and intelligent cleanup"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.cache_dir = Path(config.get("paths", {}).get("videos_dir", "./cached_videos"))
        self.cache_dir.mkdir(exist_ok=True)
        
        # SQLite database for cache metadata
        self.db_path = self.cache_dir / "cache_metadata.db"
        self.init_database()
        
        # Redis for in-memory caching (if available)
        try:
            self.redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
            self.redis_client.ping()
        except:
            self.redis_client = None
            print("Redis not available, using local caching only")
        
        self.cache_stats = {
            "hits": 0,
            "misses": 0,
            "evictions": 0,
            "total_size": 0,
            "file_count": 0
        }
        
        # Load existing cache stats
        self.load_cache_stats()
    
    def init_database(self):
        """Initialize SQLite database for cache metadata"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS video_metadata (
                id TEXT PRIMARY KEY,
                title TEXT,
                duration INTEGER,
                file_size INTEGER,
                download_path TEXT,
                last_accessed TIMESTAMP,
                access_count INTEGER DEFAULT 0,
                transcoded_versions TEXT,
                quality TEXT,
                hash_md5 TEXT,
                compressed BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS cache_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                metric_name TEXT UNIQUE,
                metric_value INTEGER,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def generate_cache_key(self, video_info: Dict) -> str:
        """Generate unique cache key for video"""
        key_data = f"{video_info['id']}_{video_info.get('quality', 'best')}_{video_info.get('duration', 0)}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def get_cache_entry(self, cache_key: str) -> Optional[VideoInfo]:
        """Retrieve video from cache"""
        # Check Redis first
        if self.redis_client:
            try:
                cached_data = self.redis_client.get(f"video:{cache_key}")
                if cached_data:
                    data = json.loads(cached_data)
                    video_info = VideoInfo(**data)
                    self.cache_stats["hits"] += 1
                    self.update_access_stats(cache_key)
                    return video_info
            except Exception as e:
                logging.error(f"Redis cache error: {e}")
        
        # Check SQLite database
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, title, duration, uploader, view_count, upload_date,
                   quality, file_size, download_path, last_accessed, access_count,
                   transcoded_versions, hash_md5
            FROM video_metadata WHERE id = ?
        ''', (cache_key,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            video_info = VideoInfo(
                id=row[0], title=row[1], duration=row[2], uploader="", view_count=0,
                upload_date="", quality=row[7], file_size=row[8], download_path=row[9],
                last_accessed=datetime.fromisoformat(row[10]) if row[10] else datetime.now(),
                access_count=row[11], transcoded_versions=json.loads(row[12]) if row[12] else [],
                cache_key=cache_key, hash_md5=row[13]
            )
            self.cache_stats["hits"] += 1
            self.update_access_stats(cache_key)
            return video_info
        
        self.cache_stats["misses"] += 1
        return None
    
    def store_cache_entry(self, video_info: VideoInfo, compress: bool = True):
        """Store video in cache with optional compression"""
        download_path = self.cache_dir / f"{video_info.cache_key}.mp4"
        
        # Compress if enabled and file exists
        if compress and download_path.exists():
            compressed_path = download_path.with_suffix('.mp4.gz')
            try:
                with open(download_path, 'rb') as f_in:
                    with gzip.open(compressed_path, 'wb') as f_out:
                        shutil.copyfileobj(f_in, f_out)
                compressed_size = compressed_path.stat().st_size
                original_size = download_path.stat().st_size
                
                if compressed_size < original_size:
                    download_path.unlink()
                    video_info.download_path = str(compressed_path)
                    video_info.file_size = compressed_size
                    logging.info(f"Compressed video: {original_size} -> {compressed_size} bytes")
            except Exception as e:
                logging.error(f"Compression failed: {e}")
        
        # Store in SQLite
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO video_metadata
            (id, title, duration, file_size, download_path, last_accessed,
             access_count, transcoded_versions, quality, hash_md5)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            video_info.cache_key, video_info.title, video_info.duration,
            video_info.file_size, video_info.download_path, video_info.last_accessed,
            video_info.access_count, json.dumps(video_info.transcoded_versions),
            video_info.quality, video_info.hash_md5
        ))
        
        conn.commit()
        conn.close()
        
        # Store in Redis if available
        if self.redis_client:
            try:
                redis_data = json.dumps(asdict(video_info), default=str)
                self.redis_client.setex(f"video:{video_info.cache_key}", 3600, redis_data)
            except Exception as e:
                logging.error(f"Redis storage error: {e}")
        
        self.update_cache_stats()
    
    def update_access_stats(self, cache_key: str):
        """Update access statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE video_metadata 
            SET last_accessed = ?, access_count = access_count + 1
            WHERE id = ?
        ''', (datetime.now(), cache_key))
        
        conn.commit()
        conn.close()
    
    def cleanup_cache(self, max_age_days: int = 7, max_size_gb: float = 10.0):
        """Intelligent cache cleanup based on age and size"""
        cutoff_time = datetime.now() - timedelta(days=max_age_days)
        max_size_bytes = max_size_gb * 1024 * 1024 * 1024
        
        # Get all cached videos
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, file_size, last_accessed, download_path
            FROM video_metadata
            ORDER BY last_accessed ASC
        ''')
        
        videos = cursor.fetchall()
        conn.close()
        
        total_size = sum(v[1] for v in videos if v[1])
        cleaned_files = 0
        freed_size = 0
        
        # Remove old videos
        for video_id, file_size, last_accessed, download_path in videos:
            if last_accessed < cutoff_time or total_size > max_size_bytes:
                try:
                    if download_path and os.path.exists(download_path):
                        os.remove(download_path)
                    
                    # Remove from database
                    conn = sqlite3.connect(self.db_path)
                    cursor = conn.cursor()
                    cursor.execute('DELETE FROM video_metadata WHERE id = ?', (video_id,))
                    conn.commit()
                    conn.close()
                    
                    cleaned_files += 1
                    freed_size += file_size or 0
                    total_size -= file_size or 0
                    self.cache_stats["evictions"] += 1
                    
                    logging.info(f"Cleaned cache entry: {video_id}")
                    
                except Exception as e:
                    logging.error(f"Error cleaning cache entry {video_id}: {e}")
        
        logging.info(f"Cache cleanup: {cleaned_files} files, freed {freed_size / 1024 / 1024:.2f} MB")
        return cleaned_files, freed_size
    
    def load_cache_stats(self):
        """Load cache statistics from database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT metric_name, metric_value FROM cache_stats')
        for metric_name, metric_value in cursor.fetchall():
            if metric_name in self.cache_stats:
                self.cache_stats[metric_name] = metric_value
        
        conn.close()
    
    def update_cache_stats(self):
        """Update cache statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for metric_name, metric_value in self.cache_stats.items():
            cursor.execute('''
                INSERT OR REPLACE INTO cache_stats (metric_name, metric_value)
                VALUES (?, ?)
            ''', (metric_name, metric_value))
        
        conn.commit()
        conn.close()
    
    def get_cache_statistics(self) -> Dict:
        """Get comprehensive cache statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get file count and total size
        cursor.execute('SELECT COUNT(*), SUM(file_size) FROM video_metadata')
        file_count, total_size = cursor.fetchone()
        
        # Get recent accesses
        cursor.execute('''
            SELECT COUNT(*) FROM video_metadata 
            WHERE last_accessed > datetime('now', '-24 hours')
        ''')
        recent_accesses = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            **self.cache_stats,
            "file_count": file_count or 0,
            "total_size_mb": round((total_size or 0) / 1024 / 1024, 2),
            "recent_accesses_24h": recent_accesses or 0,
            "cache_hit_ratio": self.cache_stats["hits"] / max(1, self.cache_stats["hits"] + self.cache_stats["misses"])
        }

class ParallelDownloader:
    """High-performance parallel video downloader with smart queue management"""
    
    def __init__(self, config: Dict, max_workers: int = 4):
        self.config = config
        self.max_workers = max_workers
        self.download_queue = asyncio.Queue()
        self.active_downloads = {}
        self.completed_downloads = {}
        self.failed_downloads = {}
        self.download_stats = {
            "total": 0,
            "completed": 0,
            "failed": 0,
            "bytes_downloaded": 0,
            "start_time": None,
            "average_speed": 0
        }
        
        # Thread pool for CPU-intensive tasks
        self.thread_pool = ThreadPoolExecutor(max_workers=max_workers)
        self.process_pool = ProcessPoolExecutor(max_workers=max_workers)
    
    async def download_videos_parallel(self, video_list: List[Dict]) -> Dict[str, str]:
        """Download multiple videos in parallel with smart scheduling"""
        self.download_stats["total"] = len(video_list)
        self.download_stats["start_time"] = time.time()
        
        # Create download tasks
        tasks = []
        for video_info in video_list:
            task = asyncio.create_task(self.download_single_video(video_info))
            tasks.append(task)
        
        # Process downloads with progress tracking
        completed_paths = {}
        
        for task in asyncio.as_completed(tasks):
            try:
                video_id, file_path = await task
                if file_path:
                    completed_paths[video_id] = file_path
                    self.download_stats["completed"] += 1
                else:
                    self.download_stats["failed"] += 1
            except Exception as e:
                logging.error(f"Download task failed: {e}")
                self.download_stats["failed"] += 1
        
        # Calculate final statistics
        elapsed_time = time.time() - self.download_stats["start_time"]
        if elapsed_time > 0:
            self.download_stats["average_speed"] = self.download_stats["bytes_downloaded"] / elapsed_time
        
        logging.info(f"Parallel download completed: {self.download_stats['completed']}/{self.download_stats['total']} successful")
        return completed_paths
    
    async def download_single_video(self, video_info: Dict) -> Tuple[str, Optional[str]]:
        """Download a single video with retry logic"""
        video_id = video_info['id']
        max_retries = 3
        
        for attempt in range(max_retries):
            try:
                # Check if already downloading
                if video_id in self.active_downloads:
                    await self.active_downloads[video_id]
                    return video_id, self.completed_downloads.get(video_id)
                
                # Start download task
                download_task = asyncio.create_task(
                    self._perform_download(video_info)
                )
                self.active_downloads[video_id] = download_task
                
                # Wait for completion
                file_path = await download_task
                
                if file_path:
                    self.completed_downloads[video_id] = file_path
                    return video_id, file_path
                else:
                    raise Exception("Download failed")
                    
            except Exception as e:
                logging.warning(f"Download attempt {attempt + 1} failed for {video_id}: {e}")
                if attempt == max_retries - 1:
                    self.failed_downloads[video_id] = str(e)
                    return video_id, None
                else:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
            
            finally:
                # Clean up active downloads
                self.active_downloads.pop(video_id, None)
        
        return video_id, None
    
    async def _perform_download(self, video_info: Dict) -> Optional[str]:
        """Perform the actual download with progress tracking"""
        video_id = video_info['id']
        output_dir = Path(self.config.get("paths", {}).get("videos_dir", "./cached_videos"))
        output_dir.mkdir(exist_ok=True)
        
        output_path = output_dir / f"{video_id}.%(ext)s"
        
        # Enhanced ydl options for better performance
        ydl_opts = {
            'format': 'best[height<=1080][fps<=60]/best',
            'outtmpl': str(output_path),
            'no_warnings': True,
            'quiet': False,
            'extract_audio': False,
            'audio_format': 'mp3',
            'audio_quality': '192',
            'retries': 3,
            'fragment_retries': 3,
            'skip_unavailable_fragments': True,
            'keep_fragments': False,
            'ignoreerrors': True,
            'no_warnings': True,
        }
        
        try:
            # Use thread pool for blocking I/O operations
            loop = asyncio.get_event_loop()
            
            def download_video():
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([video_info['url']])
            
            await loop.run_in_executor(self.thread_pool, download_video)
            
            # Find downloaded file
            for ext in ['mp4', 'mkv', 'webm', 'avi']:
                file_path = output_dir / f"{video_id}.{ext}"
                if file_path.exists():
                    file_size = file_path.stat().st_size
                    self.download_stats["bytes_downloaded"] += file_size
                    return str(file_path)
            
            return None
            
        except Exception as e:
            logging.error(f"Video download failed for {video_id}: {e}")
            return None
    
    def get_download_statistics(self) -> Dict:
        """Get download performance statistics"""
        elapsed_time = time.time() - (self.download_stats["start_time"] or time.time())
        
        return {
            **self.download_stats,
            "elapsed_time": elapsed_time,
            "completion_rate": self.download_stats["completed"] / max(1, self.download_stats["total"]),
            "average_speed_mbps": round(self.download_stats["average_speed"] / 1024 / 1024, 2)
        }

class WebDashboard:
    """Real-time web dashboard for monitoring and control"""
    
    def __init__(self, streamer_instance, host='0.0.0.0', port=5000):
        self.streamer = weakref.ref(streamer_instance)()
        self.app = Flask(__name__)
        self.app.config['SECRET_KEY'] = 'your-secret-key-here'
        self.socketio = SocketIO(self.app, cors_allowed_origins="*")
        
        self.host = host
        self.port = port
        
        # Setup routes
        self.setup_routes()
        self.setup_websocket()
        
        # Performance monitoring
        self.performance_history = []
        self.metrics_interval = 30  # seconds
        
    def setup_routes(self):
        """Setup Flask routes"""
        
        @self.app.route('/')
        def dashboard():
            """Main dashboard page"""
            return render_template('dashboard.html')
        
        @self.app.route('/api/status')
        def api_status():
            """Get current stream status"""
            if self.streamer:
                status = self.streamer.get_status()
                health = self.streamer.health_check()
                cache_stats = self.streamer.cache_manager.get_cache_statistics()
                download_stats = self.streamer.downloader.get_download_statistics()
                
                return jsonify({
                    "stream": status,
                    "health": health,
                    "cache": cache_stats,
                    "downloads": download_stats,
                    "timestamp": datetime.now().isoformat()
                })
            return jsonify({"error": "Streamer not available"}), 503
        
        @self.app.route('/api/control/<action>', methods=['POST'])
        def api_control(action):
            """API endpoints for stream control"""
            if not self.streamer:
                return jsonify({"error": "Streamer not available"}), 503
            
            data = request.get_json() or {}
            
            try:
                if action == "start":
                    duration = data.get('duration', 24) * 3600  # hours to seconds
                    success = self.streamer.start_streaming(duration)
                    return jsonify({"success": success, "action": "start"})
                
                elif action == "stop":
                    self.streamer.stop_streaming()
                    return jsonify({"success": True, "action": "stop"})
                
                elif action == "restart":
                    if self.streamer.is_streaming:
                        self.streamer.stop_streaming()
                    time.sleep(5)
                    success = self.streamer.start_streaming()
                    return jsonify({"success": success, "action": "restart"})
                
                elif action == "refresh":
                    asyncio.create_task(self.streamer.refresh_playlist())
                    return jsonify({"success": True, "action": "refresh"})
                
                else:
                    return jsonify({"error": "Unknown action"}), 400
            
            except Exception as e:
                return jsonify({"error": str(e)}), 500
        
        @self.app.route('/api/playlist')
        def api_playlist():
            """Get playlist information"""
            if self.streamer and self.streamer.videos_queue:
                return jsonify({
                    "total_videos": len(self.streamer.videos_queue),
                    "current_index": self.streamer.current_video_index,
                    "current_video": self.streamer.current_video,
                    "videos": [
                        {
                            "index": i,
                            "title": video['title'],
                            "duration": video['duration'],
                            "uploader": video.get('uploader', 'Unknown')
                        }
                        for i, video in enumerate(self.streamer.videos_queue[:50])  # Limit to first 50
                    ]
                })
            return jsonify({"error": "No playlist data"}), 503
        
        @self.app.route('/api/metrics')
        def api_metrics():
            """Get performance metrics"""
            if self.streamer:
                # Collect metrics
                metrics = {
                    "timestamp": datetime.now().isoformat(),
                    "cpu_percent": psutil.cpu_percent(interval=1),
                    "memory_percent": psutil.virtual_memory().percent,
                    "disk_usage": psutil.disk_usage('/').percent,
                    "network_io": psutil.net_io_counters()._asdict(),
                    "process_count": len(psutil.pids())
                }
                
                # Add streaming-specific metrics
                if hasattr(self.streamer, 'stream_process') and self.streamer.stream_process:
                    try:
                        process = psutil.Process(self.streamer.stream_process.pid)
                        metrics["ffmpeg"] = {
                            "cpu_percent": process.cpu_percent(),
                            "memory_mb": process.memory_info().rss / 1024 / 1024,
                            "status": "running"
                        }
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        metrics["ffmpeg"] = {"status": "stopped"}
                else:
                    metrics["ffmpeg"] = {"status": "not_running"}
                
                return jsonify(metrics)
            return jsonify({"error": "Streamer not available"}), 503
        
        @self.app.route('/logs')
        def logs():
            """Log viewer endpoint"""
            log_dir = Path(self.config.get("paths", {}).get("logs_dir", "./logs"))
            if log_dir.exists():
                log_files = [f.name for f in log_dir.glob("*.log")]
                return jsonify({"log_files": log_files})
            return jsonify({"log_files": []})
        
        @self.app.route('/logs/<log_file>')
        def get_log(log_file):
            """Get specific log file content"""
            log_dir = Path(self.config.get("paths", {}).get("logs_dir", "./logs"))
            log_path = log_dir / log_file
            
            if log_path.exists():
                with open(log_path, 'r') as f:
                    # Return last 1000 lines
                    lines = f.readlines()[-1000:]
                    return '\n'.join(lines)
            return "Log file not found", 404
    
    def setup_websocket(self):
        """Setup WebSocket events for real-time updates"""
        
        @self.socketio.on('connect')
        def handle_connect():
            print('Client connected')
            emit('status', {'data': 'Connected'})
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            print('Client disconnected')
        
        @self.socketio.on('request_status')
        def handle_status_request():
            """Handle client status request"""
            if self.streamer:
                status = self.streamer.get_status()
                emit('status_update', status)
    
    def start_metrics_collection(self):
        """Start background metrics collection"""
        def collect_metrics():
            while True:
                try:
                    if self.streamer:
                        metrics = {
                            "timestamp": datetime.now().isoformat(),
                            "cpu_percent": psutil.cpu_percent(),
                            "memory_percent": psutil.virtual_memory().percent,
                            "disk_usage": psutil.disk_usage('/').percent
                        }
                        
                        self.performance_history.append(metrics)
                        
                        # Keep only last 100 data points
                        if len(self.performance_history) > 100:
                            self.performance_history = self.performance_history[-100:]
                        
                        # Emit to all connected clients
                        self.socketio.emit('metrics_update', metrics)
                    
                    time.sleep(self.metrics_interval)
                except Exception as e:
                    logging.error(f"Metrics collection error: {e}")
                    time.sleep(60)
        
        # Start metrics collection in background thread
        metrics_thread = threading.Thread(target=collect_metrics, daemon=True)
        metrics_thread.start()
    
    def run(self):
        """Start the web dashboard"""
        logging.info(f"Starting web dashboard on {self.host}:{self.port}")
        self.start_metrics_collection()
        self.socketio.run(self.app, host=self.host, port=self.port, debug=False)

class EnhancedYouTubeStreamer(YouTubeStreamer):
    """Enhanced version with all advanced features"""
    
    def __init__(self, config_path: str = "config.json"):
        super().__init__(config_path)
        
        # Initialize enhanced components
        self.cache_manager = EnhancedCacheManager(self.config)
        self.downloader = ParallelDownloader(self.config)
        
        # Web dashboard
        self.dashboard = None
        dashboard_config = self.config.get("dashboard", {})
        if dashboard_config.get("enabled", False):
            self.dashboard = WebDashboard(
                self,
                host=dashboard_config.get("host", "0.0.0.0"),
                port=dashboard_config.get("port", 5000)
            )
        
        # Advanced monitoring
        self.session_data = StreamSession(
            session_id=hashlib.md5(str(datetime.now()).encode()).hexdigest()[:8],
            start_time=datetime.now(),
            end_time=None,
            total_duration=0,
            videos_streamed=0,
            current_video=None,
            errors_count=0,
            bandwidth_usage=0.0,
            viewer_count=0,
            quality="1080p60",
            status="initialized"
        )
        
        # Performance optimization
        self.async_pool = ThreadPoolExecutor(max_workers=self.config.get("performance", {}).get("max_workers", 4))
        self.process_pool = ProcessPoolExecutor(max_workers=2)
        
        # Enhanced logging
        self.setup_enhanced_logging()
        
        # Auto-optimization
        self.start_auto_optimization()
    
    def setup_enhanced_logging(self):
        """Setup enhanced logging with multiple handlers and formats"""
        log_dir = Path(self.config["paths"]["logs_dir"])
        log_dir.mkdir(exist_ok=True)
        
        # Main log file
        main_log = log_dir / f"enhanced_streamer_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        # Error log file
        error_log = log_dir / f"errors_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        # Performance log file
        perf_log = log_dir / f"performance_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        # Configure main logger
        logging.getLogger().handlers.clear()
        
        # Main file handler
        main_handler = logging.FileHandler(main_log)
        main_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
        
        # Error file handler
        error_handler = logging.FileHandler(error_log)
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
        
        # Performance handler
        perf_handler = logging.FileHandler(perf_log)
        perf_handler.setLevel(logging.INFO)
        perf_handler.setFormatter(logging.Formatter(
            '%(asctime)s - PERF - %(message)s'
        ))
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s'
        ))
        
        # Setup logger
        self.logger = logging.getLogger('EnhancedYouTubeStreamer')
        self.logger.setLevel(logging.INFO)
        self.logger.addHandler(main_handler)
        self.logger.addHandler(error_handler)
        self.logger.addHandler(perf_handler)
        self.logger.addHandler(console_handler)
    
    async def enhanced_playlist_fetch(self) -> List[Dict]:
        """Enhanced playlist fetching with caching and parallel processing"""
        self.logger.info("Starting enhanced playlist fetch...")
        
        # Check cache first
        cache_key = hashlib.md5(self.playlist_url.encode()).hexdigest()
        cached_data = self.cache_manager.get_cache_entry(cache_key)
        
        if cached_data and cached_data.last_accessed > datetime.now() - timedelta(hours=1):
            self.logger.info("Using cached playlist data")
            return json.loads(cached_data.transcoded_versions[0]) if cached_data.transcoded_versions else []
        
        # Fetch fresh data
        try:
            with yt_dlp.YoutubeDL({
                'quiet': True,
                'no_warnings': True,
                'extract_flat': False,
                'force_json': True,
            }) as ydl:
                playlist_info = ydl.extract_info(self.playlist_url, download=False)
                
                if 'entries' in playlist_info:
                    # Process videos in parallel for enhanced metadata
                    tasks = []
                    for entry in playlist_info['entries']:
                        if entry and 'id' in entry:
                            task = asyncio.create_task(self.enhance_video_metadata(entry))
                            tasks.append(task)
                    
                    enhanced_videos = await asyncio.gather(*tasks, return_exceptions=True)
                    
                    # Filter out failed entries
                    videos = [v for v in enhanced_videos if isinstance(v, dict)]
                    
                    # Cache the results
                    cache_entry = VideoInfo(
                        id=cache_key,
                        title=f"Playlist: {playlist_info.get('title', 'Unknown')}",
                        duration=sum(v.get('duration', 0) for v in videos),
                        uploader="YouTube",
                        view_count=0,
                        upload_date=datetime.now().isoformat(),
                        quality="playlist",
                        file_size=0,
                        download_path=None,
                        last_accessed=datetime.now(),
                        access_count=0,
                        transcoded_versions=[json.dumps(videos)],
                        cache_key=cache_key,
                        hash_md5=hashlib.md5(json.dumps(videos, sort_keys=True).encode()).hexdigest()
                    )
                    
                    self.cache_manager.store_cache_entry(cache_entry)
                    
                    self.logger.info(f"Enhanced fetch completed: {len(videos)} videos")
                    return videos
        
        except Exception as e:
            self.logger.error(f"Enhanced playlist fetch failed: {e}")
            return []
    
    async def enhance_video_metadata(self, entry: Dict) -> Dict:
        """Enhance video metadata with additional information"""
        try:
            video_id = entry['id']
            
            # Get additional metadata
            enhanced_entry = {
                'id': video_id,
                'title': entry.get('title', 'Unknown'),
                'duration': entry.get('duration', 0),
                'uploader': entry.get('uploader', 'Unknown'),
                'view_count': entry.get('view_count', 0),
                'upload_date': entry.get('upload_date', ''),
                'description': entry.get('description', '')[:500],  # Truncate for storage
                'tags': entry.get('tags', [])[:10],  # Limit tags
                'url': f"https://www.youtube.com/watch?v={video_id}",
                'thumbnail': entry.get('thumbnail', ''),
                'quality': self.determine_optimal_quality(entry),
                'estimated_size': self.estimate_file_size(entry),
                'popularity_score': self.calculate_popularity_score(entry),
                'processing_priority': self.determine_processing_priority(entry)
            }
            
            return enhanced_entry
            
        except Exception as e:
            self.logger.error(f"Metadata enhancement failed for {entry.get('id', 'unknown')}: {e}")
            return entry
    
    def determine_optimal_quality(self, entry: Dict) -> str:
        """Determine optimal quality based on available formats and system resources"""
        formats = entry.get('formats', [])
        
        # Check available qualities
        available_qualities = {}
        for fmt in formats:
            height = fmt.get('height')
            fps = fmt.get('fps')
            if height and fps:
                quality_key = f"{height}p{fps}"
                available_qualities[quality_key] = fmt.get('tbr', 0)
        
        # System-dependent quality selection
        memory_gb = psutil.virtual_memory().total / (1024**3)
        cpu_cores = psutil.cpu_count()
        
        # Prefer higher quality with better systems
        if memory_gb >= 8 and cpu_cores >= 4:
            preferred = ['1080p60', '1080p30', '720p60', '720p30']
        elif memory_gb >= 4:
            preferred = ['720p60', '720p30', '480p30']
        else:
            preferred = ['480p30', '360p30']
        
        for quality in preferred:
            if quality in available_qualities:
                return quality
        
        return '480p30'  # Default fallback
    
    def estimate_file_size(self, entry: Dict) -> int:
        """Estimate file size based on duration and quality"""
        duration = entry.get('duration', 0)
        quality = self.determine_optimal_quality(entry)
        
        # Bitrate estimates (Mbps)
        bitrates = {
            '1080p60': 8.0,
            '1080p30': 5.0,
            '720p60': 4.0,
            '720p30': 2.5,
            '480p30': 1.5,
            '360p30': 1.0,
            '240p30': 0.5
        }
        
        bitrate = bitrates.get(quality, 1.5) * 1024 * 1024 / 8  # Convert to bytes per second
        return int(duration * bitrate)
    
    def calculate_popularity_score(self, entry: Dict) -> float:
        """Calculate popularity score for processing priority"""
        view_count = entry.get('view_count', 0)
        duration = entry.get('duration', 0)
        upload_date = entry.get('upload_date', '')
        
        # Base score from views
        score = min(100, (view_count / 10000) ** 0.5)
        
        # Bonus for recent uploads
        if upload_date:
            try:
                upload_dt = datetime.strptime(upload_date, '%Y-%m-%d')
                days_old = (datetime.now() - upload_dt).days
                if days_old < 7:
                    score *= 1.5
                elif days_old < 30:
                    score *= 1.2
            except:
                pass
        
        # Duration factor (prefer medium-length content)
        if 300 <= duration <= 1800:  # 5-30 minutes
            score *= 1.1
        elif duration < 60:  # Short clips
            score *= 0.9
        
        return round(score, 2)
    
    def determine_processing_priority(self, entry: Dict) -> int:
        """Determine processing priority (1-10, higher = more priority)"""
        popularity = self.calculate_popularity_score(entry)
        duration = entry.get('duration', 0)
        
        # Base priority from popularity
        priority = int(popularity / 10)
        
        # Adjust for duration
        if 300 <= duration <= 600:  # 5-10 minutes (good for streams)
            priority += 2
        elif duration < 300:  # Short content
            priority += 1
        elif duration > 1800:  # Very long content
            priority -= 1
        
        return max(1, min(10, priority))
    
    def start_auto_optimization(self):
        """Start automatic system optimization"""
        def optimization_worker():
            while True:
                try:
                    # System optimization
                    self.auto_optimize_settings()
                    
                    # Cache cleanup
                    self.cache_manager.cleanup_cache()
                    
                    # Performance monitoring
                    self.log_performance_metrics()
                    
                    # Wait 1 hour before next optimization
                    time.sleep(3600)
                except Exception as e:
                    self.logger.error(f"Auto-optimization error: {e}")
                    time.sleep(300)  # Wait 5 minutes on error
        
        optimization_thread = threading.Thread(target=optimization_worker, daemon=True)
        optimization_thread.start()
    
    def auto_optimize_settings(self):
        """Automatically optimize system settings based on current conditions"""
        try:
            # Memory optimization
            memory = psutil.virtual_memory()
            if memory.percent > 80:
                # Reduce concurrency
                self.config["performance"]["max_workers"] = max(2, self.config["performance"].get("max_workers", 4) - 1)
                self.logger.warning(f"High memory usage ({memory.percent}%), reduced workers to {self.config['performance']['max_workers']}")
            
            elif memory.percent < 60:
                # Increase concurrency if system has resources
                cpu_count = psutil.cpu_count()
                current_workers = self.config["performance"].get("max_workers", 4)
                if current_workers < min(cpu_count, 8):
                    self.config["performance"]["max_workers"] = current_workers + 1
                    self.logger.info(f"Memory available, increased workers to {self.config['performance']['max_workers']}")
            
            # Disk space optimization
            disk_usage = psutil.disk_usage('/')
            if disk_usage.free / (1024**3) < 5:  # Less than 5GB free
                # Aggressive cache cleanup
                self.cache_manager.cleanup_cache(max_age_days=1, max_size_gb=2.0)
                self.logger.warning("Low disk space, aggressive cache cleanup performed")
            
            # CPU optimization
            cpu_percent = psutil.cpu_percent()
            if cpu_percent > 90:
                # Reduce quality to reduce CPU load
                if "youtube" in self.config and "stream_quality" in self.config["youtube"]:
                    current_quality = self.config["youtube"]["stream_quality"]
                    if current_quality == "1080p60":
                        self.config["youtube"]["stream_quality"] = "720p60"
                        self.logger.warning("High CPU usage, reduced quality to 720p60")
            
        except Exception as e:
            self.logger.error(f"Auto-optimization failed: {e}")
    
    def log_performance_metrics(self):
        """Log current performance metrics"""
        try:
            metrics = {
                "timestamp": datetime.now().isoformat(),
                "cpu_percent": psutil.cpu_percent(),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_usage_percent": psutil.disk_usage('/').percent,
                "process_count": len(psutil.pids()),
                "active_threads": threading.active_count(),
                "cache_hit_ratio": self.cache_manager.get_cache_statistics()["cache_hit_ratio"]
            }
            
            # Add streaming-specific metrics
            if self.is_streaming:
                metrics.update({
                    "streaming_duration": time.time() - self.start_time if self.start_time else 0,
                    "videos_streamed": self.session_data.videos_streamed,
                    "error_count": self.session_data.errors_count
                })
            
            self.logger.info(f"PERFORMANCE: {json.dumps(metrics, indent=2)}")
            
        except Exception as e:
            self.logger.error(f"Performance logging failed: {e}")
    
    async def run_enhanced(self):
        """Enhanced main execution loop with all advanced features"""
        self.logger.info("Starting Enhanced YouTube Streamer...")
        
        # Initial setup
        await self.refresh_playlist()
        
        # Create necessary directories
        for path in self.config["paths"].values():
            Path(path).mkdir(parents=True, exist_ok=True)
        
        # Start web dashboard if enabled
        dashboard_task = None
        if self.dashboard:
            dashboard_task = asyncio.create_task(
                asyncio.to_thread(self.dashboard.run)
            )
        
        # Start bot in background
        bot_task = None
        if self.config["bot"]["token"] and self.config["bot"]["token"] != "YOUR_TELEGRAM_BOT_TOKEN_HERE":
            bot_task = asyncio.create_task(self.setup_bot())
        
        # Start enhanced health monitoring
        health_monitor_task = asyncio.create_task(self.enhanced_health_monitor())
        
        # Start session monitoring
        session_monitor_task = asyncio.create_task(self.session_monitor())
        
        self.logger.info("Enhanced streamer fully initialized and running")
        
        # Wait for completion
        try:
            tasks = [t for t in [dashboard_task, bot_task, health_monitor_task, session_monitor_task] if t]
            if tasks:
                await asyncio.gather(*tasks)
            else:
                while True:
                    await asyncio.sleep(1)
        except KeyboardInterrupt:
            self.logger.info("Received interrupt signal")
        finally:
            await self.shutdown_enhanced()
    
    async def enhanced_health_monitor(self):
        """Enhanced health monitoring with predictive analytics"""
        while True:
            try:
                health = self.health_check()
                
                # Enhanced alert system
                if health["overall_status"] != "healthy":
                    await self.send_enhanced_alerts(health)
                
                # Predictive health check
                predictions = self.predict_health_issues()
                if predictions:
                    await self.send_predictive_alerts(predictions)
                
                # Auto-recovery for critical issues
                if health["overall_status"] == "critical" and self.config["monitoring"].get("auto_restart", True):
                    self.logger.critical("Critical health status, initiating auto-restart")
                    await self.emergency_restart()
                
                await asyncio.sleep(self.config["monitoring"].get("health_check_interval", 60))
                
            except Exception as e:
                self.logger.error(f"Enhanced health monitor error: {e}")
                await asyncio.sleep(60)
    
    def predict_health_issues(self) -> List[Dict]:
        """Predict potential health issues based on trends"""
        predictions = []
        
        try:
            # Memory leak prediction
            memory = psutil.virtual_memory()
            if memory.percent > 85:
                predictions.append({
                    "type": "memory_warning",
                    "severity": "medium",
                    "message": f"Memory usage at {memory.percent}%, consider restart soon",
                    "action": "Monitor closely"
                })
            
            # Disk space prediction
            disk = psutil.disk_usage('/')
            free_gb = disk.free / (1024**3)
            if free_gb < 10:
                predictions.append({
                    "type": "disk_warning",
                    "severity": "high",
                    "message": f"Only {free_gb:.1f}GB disk space remaining",
                    "action": "Clean cache immediately"
                })
            
            # Performance degradation
            cpu = psutil.cpu_percent()
            if cpu > 80:
                predictions.append({
                    "type": "performance_warning",
                    "severity": "medium",
                    "message": f"High CPU usage {cpu}%",
                    "action": "May need quality reduction"
                })
            
        except Exception as e:
            self.logger.error(f"Health prediction error: {e}")
        
        return predictions
    
    async def send_enhanced_alerts(self, health: Dict):
        """Send enhanced alert notifications"""
        try:
            status = health["overall_status"]
            color = 0xff0000 if status == "critical" else 0xffaa00
            
            # Prepare detailed embed
            fields = []
            for check_name, check_data in health["checks"].items():
                if check_data.get("status") in ["error", "warning"]:
                    value = f"Status: {check_data['status']}"
                    if "free_gb" in check_data:
                        value += f" ({check_data['free_gb']}GB free)"
                    if "used_percent" in check_data:
                        value += f" ({check_data['used_percent']}% used)"
                    
                    fields.append({
                        "name": check_name.replace("_", " ").title(),
                        "value": value,
                        "inline": True
                    })
            
            # Add session information
            if self.session_data.status != "stopped":
                fields.append({
                    "name": "Session Info",
                    "value": f"Duration: {self.session_data.total_duration}s\nVideos: {self.session_data.videos_streamed}\nErrors: {self.session_data.errors_count}",
                    "inline": False
                })
            
            # Send to Discord
            if self.config["monitoring"].get("discord_webhook"):
                await self.send_discord_notification(
                    f"🚨 Enhanced Stream Alert - {status.title()}",
                    f"System health at {health['timestamp']}",
                    color,
                    fields
                )
            
            # Send to Telegram if configured
            if self.config["bot"].get("chat_id") and self.bot_app:
                message = f"🚨 System Alert: {status.title()}\n"
                for field in fields[:5]:  # Limit to 5 fields for Telegram
                    message += f"{field['name']}: {field['value']}\n"
                
                await self.bot_app.bot.send_message(
                    chat_id=self.config["bot"]["chat_id"],
                    text=message
                )
                
        except Exception as e:
            self.logger.error(f"Enhanced alerts failed: {e}")
    
    async def send_predictive_alerts(self, predictions: List[Dict]):
        """Send predictive health alerts"""
        try:
            # Group predictions by severity
            high_severity = [p for p in predictions if p["severity"] == "high"]
            medium_severity = [p for p in predictions if p["severity"] == "medium"]
            
            if high_severity:
                fields = [
                    {
                        "name": pred["type"].replace("_", " ").title(),
                        "value": f"{pred['message']}\nAction: {pred['action']}",
                        "inline": False
                    }
                    for pred in high_severity
                ]
                
                await self.send_discord_notification(
                    "🔮 Predictive Health Alert",
                    f"Predicted issues detected at {datetime.now().isoformat()}",
                    0xff6600,  # Orange for predictive
                    fields
                )
            
        except Exception as e:
            self.logger.error(f"Predictive alerts failed: {e}")
    
    async def emergency_restart(self):
        """Emergency restart procedure"""
        try:
            self.logger.critical("Initiating emergency restart...")
            
            # Save current state
            await self.save_session_state()
            
            # Stop current operations
            self.stop_streaming()
            
            # Wait for cleanup
            await asyncio.sleep(10)
            
            # Restart with delay
            await asyncio.sleep(30)
            
            # Resume operation
            self.start_streaming()
            
            self.logger.info("Emergency restart completed")
            
        except Exception as e:
            self.logger.error(f"Emergency restart failed: {e}")
    
    async def save_session_state(self):
        """Save current session state for recovery"""
        try:
            session_file = Path("logs") / f"session_{self.session_data.session_id}.json"
            
            session_data = asdict(self.session_data)
            session_data["start_time"] = self.session_data.start_time.isoformat()
            session_data["end_time"] = self.session_data.end_time.isoformat() if self.session_data.end_time else None
            session_data["current_video"] = self.session_data.current_video
            
            async with aiofiles.open(session_file, 'w') as f:
                await f.write(json.dumps(session_data, indent=2, default=str))
            
            self.logger.info(f"Session state saved to {session_file}")
            
        except Exception as e:
            self.logger.error(f"Session save failed: {e}")
    
    async def session_monitor(self):
        """Monitor and track streaming sessions"""
        while True:
            try:
                if self.is_streaming and self.start_time:
                    # Update session data
                    self.session_data.status = "active"
                    self.session_data.total_duration = int(time.time() - self.start_time)
                    self.session_data.videos_streamed = self.current_video_index
                    self.session_data.current_video = self.current_video
                    
                    # Update resource usage
                    self.session_data.bandwidth_usage = self.get_current_bandwidth_usage()
                
                # Log periodic session status
                if self.session_data.status == "active" and self.session_data.total_duration % 3600 == 0:  # Every hour
                    self.logger.info(f"Session status: {self.session_data.total_duration}s duration, {self.session_data.videos_streamed} videos streamed")
                
                await asyncio.sleep(30)  # Update every 30 seconds
                
            except Exception as e:
                self.logger.error(f"Session monitor error: {e}")
                await asyncio.sleep(60)
    
    def get_current_bandwidth_usage(self) -> float:
        """Get current bandwidth usage estimate"""
        try:
            # Simple bandwidth estimation based on stream quality and duration
            quality_bitrates = {
                "1080p60": 6000,  # kbps
                "1080p30": 4000,
                "720p60": 3000,
                "720p30": 2000,
                "480p30": 1000
            }
            
            bitrate = quality_bitrates.get(self.session_data.quality, 2000)
            return bitrate * self.session_data.total_duration / 8 / 1024 / 1024  # MB
        except:
            return 0.0
    
    async def shutdown_enhanced(self):
        """Enhanced shutdown procedure"""
        try:
            self.logger.info("Starting enhanced shutdown...")
            
            # Save final session state
            self.session_data.status = "completed"
            self.session_data.end_time = datetime.now()
            await self.save_session_state()
            
            # Stop streaming
            self.stop_streaming()
            
            # Cleanup resources
            if self.async_pool:
                self.async_pool.shutdown(wait=True)
            
            if self.process_pool:
                self.process_pool.shutdown(wait=True)
            
            # Final cache optimization
            self.cache_manager.cleanup_cache()
            
            self.logger.info("Enhanced shutdown completed")
            
        except Exception as e:
            self.logger.error(f"Enhanced shutdown error: {e}")

async def main():
    """Enhanced main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Enhanced YouTube 24-Hour Livestream Automation System")
    parser.add_argument("--config", default="config.json", help="Configuration file path")
    parser.add_argument("--enhanced", action="store_true", help="Use enhanced features")
    parser.add_argument("--dashboard", action="store_true", help="Enable web dashboard")
    parser.add_argument("--no-cache", action="store_true", help="Disable caching")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")
    
    args = parser.parse_args()
    
    # Configure logging level
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Load configuration
    config_path = args.config
    if not os.path.exists(config_path):
        print(f"Configuration file {config_path} not found!")
        print("Run setup.sh first to create the configuration file.")
        return
    
    with open(config_path, 'r') as f:
        config = json.load(f)
    
    # Enable dashboard if requested
    if args.dashboard:
        if "dashboard" not in config:
            config["dashboard"] = {}
        config["dashboard"]["enabled"] = True
        config["dashboard"]["host"] = "0.0.0.0"
        config["dashboard"]["port"] = 5000
    
    # Initialize enhanced streamer
    streamer = EnhancedYouTubeStreamer(config_path)
    
    # Disable caching if requested
    if args.no_cache:
        streamer.cache_manager = None
    
    # Run enhanced version
    await streamer.run_enhanced()

if __name__ == "__main__":
    asyncio.run(main())