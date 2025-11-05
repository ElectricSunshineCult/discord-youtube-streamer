#!/usr/bin/env python3
"""
System Maintenance Script for YouTube Livestream Automation
Author: MiniMax Agent
Created: 2025-11-05

Automated maintenance tasks including cache cleanup, log rotation,
disk space management, and system optimization.
"""

import os
import sys
import json
import shutil
import subprocess
import time
from datetime import datetime, timedelta
from pathlib import Path
import logging
import argparse

class SystemMaintenance:
    """Handle system maintenance tasks"""
    
    def __init__(self, config_path: str = "config.json"):
        self.config = self.load_config(config_path)
        self.setup_logging()
        
    def load_config(self, config_path: str) -> dict:
        """Load configuration from JSON file"""
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading config: {e}")
            return self.get_default_config()
    
    def get_default_config(self) -> dict:
        """Return default configuration"""
        return {
            "paths": {
                "videos_dir": "./cached_videos",
                "logs_dir": "./logs",
                "temp_dir": "./temp",
                "overlays_dir": "./overlays"
            },
            "maintenance": {
                "max_log_age_days": 30,
                "max_log_size_mb": 100,
                "max_temp_age_hours": 24,
                "max_video_age_days": 7,
                "min_disk_space_gb": 10,
                "cleanup_on_startup": True,
                "backup_config": True,
                "optimize_database": True
            }
        }
    
    def setup_logging(self):
        """Setup logging for maintenance operations"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
    
    def cleanup_log_files(self):
        """Clean up old log files"""
        log_dir = Path(self.config["paths"]["logs_dir"])
        if not log_dir.exists():
            return
        
        max_age_days = self.config["maintenance"]["max_log_age_days"]
        cutoff_time = datetime.now() - timedelta(days=max_age_days)
        
        cleaned_files = 0
        total_size_freed = 0
        
        try:
            for log_file in log_dir.glob("*.log"):
                if log_file.stat().st_mtime < cutoff_time.timestamp():
                    file_size = log_file.stat().st_size
                    log_file.unlink()
                    cleaned_files += 1
                    total_size_freed += file_size
                    self.logger.info(f"Deleted old log: {log_file.name}")
            
            self.logger.info(f"Cleaned {cleaned_files} log files, freed {total_size_freed / 1024 / 1024:.2f} MB")
            
        except Exception as e:
            self.logger.error(f"Error cleaning log files: {e}")
    
    def rotate_large_logs(self):
        """Rotate log files that exceed size limit"""
        log_dir = Path(self.config["paths"]["logs_dir"])
        if not log_dir.exists():
            return
        
        max_size_mb = self.config["maintenance"]["max_log_size_mb"]
        max_size_bytes = max_size_mb * 1024 * 1024
        
        for log_file in log_dir.glob("*.log"):
            try:
                if log_file.stat().st_size > max_size_bytes:
                    # Rotate the log file
                    backup_file = log_file.with_suffix(f".{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
                    log_file.rename(backup_file)
                    
                    # Create new empty log file
                    log_file.touch()
                    
                    self.logger.info(f"Rotated large log: {log_file.name} -> {backup_file.name}")
                    
            except Exception as e:
                self.logger.error(f"Error rotating log {log_file.name}: {e}")
    
    def cleanup_temp_files(self):
        """Clean up temporary files"""
        temp_dir = Path(self.config["paths"]["temp_dir"])
        if not temp_dir.exists():
            return
        
        max_age_hours = self.config["maintenance"]["max_temp_age_hours"]
        cutoff_time = time.time() - (max_age_hours * 3600)
        
        cleaned_files = 0
        total_size_freed = 0
        
        try:
            for temp_file in temp_dir.rglob("*"):
                if temp_file.is_file() and temp_file.stat().st_mtime < cutoff_time:
                    file_size = temp_file.stat().st_size
                    temp_file.unlink()
                    cleaned_files += 1
                    total_size_freed += file_size
                    self.logger.info(f"Deleted temp file: {temp_file}")
            
            self.logger.info(f"Cleaned {cleaned_files} temp files, freed {total_size_freed / 1024 / 1024:.2f} MB")
            
        except Exception as e:
            self.logger.error(f"Error cleaning temp files: {e}")
    
    def cleanup_video_cache(self):
        """Clean up old video cache files"""
        videos_dir = Path(self.config["paths"]["videos_dir"])
        if not videos_dir.exists():
            return
        
        max_age_days = self.config["maintenance"]["max_video_age_days"]
        cutoff_time = datetime.now() - timedelta(days=max_age_days)
        
        cleaned_files = 0
        total_size_freed = 0
        
        try:
            for video_file in videos_dir.rglob("*"):
                if video_file.is_file():
                    file_time = datetime.fromtimestamp(video_file.stat().st_mtime)
                    if file_time < cutoff_time:
                        file_size = video_file.stat().st_size
                        video_file.unlink()
                        cleaned_files += 1
                        total_size_freed += file_size
                        self.logger.info(f"Deleted old video: {video_file.name}")
            
            self.logger.info(f"Cleaned {cleaned_files} video files, freed {total_size_freed / 1024 / 1024:.2f} MB")
            
        except Exception as e:
            self.logger.error(f"Error cleaning video cache: {e}")
    
    def check_disk_space(self) -> dict:
        """Check available disk space"""
        try:
            disk_usage = psutil.disk_usage('/')
            free_gb = disk_usage.free / (1024**3)
            total_gb = disk_usage.total / (1024**3)
            used_percent = (disk_usage.used / disk_usage.total) * 100
            
            return {
                "free_gb": round(free_gb, 2),
                "total_gb": round(total_gb, 2),
                "used_percent": round(used_percent, 2),
                "available": free_gb > self.config["maintenance"]["min_disk_space_gb"]
            }
            
        except Exception as e:
            self.logger.error(f"Error checking disk space: {e}")
            return {"free_gb": 0, "available": False}
    
    def optimize_ffmpeg_settings(self):
        """Optimize FFmpeg settings based on system capabilities"""
        try:
            # Get system information
            cpu_count = os.cpu_count()
            memory_gb = psutil.virtual_memory().total / (1024**3)
            
            # Adjust settings based on available resources
            optimized_settings = {}
            
            if cpu_count >= 4:
                optimized_settings["ffmpeg_threads"] = str(min(cpu_count, 8))
                optimized_settings["ffmpeg_preset"] = "slow"  # Better compression
            else:
                optimized_settings["ffmpeg_threads"] = "2"
                optimized_settings["ffmpeg_preset"] = "fast"
            
            if memory_gb >= 8:
                optimized_settings["buffer_size"] = "24000k"
            elif memory_gb >= 4:
                optimized_settings["buffer_size"] = "12000k"
            else:
                optimized_settings["buffer_size"] = "6000k"
            
            # Update config with optimized settings
            if "performance" not in self.config:
                self.config["performance"] = {}
            
            self.config["performance"].update(optimized_settings)
            
            self.logger.info(f"Optimized settings for {cpu_count} CPU cores, {memory_gb:.1f}GB RAM")
            
            # Save updated config
            with open("config.json", 'w') as f:
                json.dump(self.config, f, indent=4)
            
            return optimized_settings
            
        except Exception as e:
            self.logger.error(f"Error optimizing FFmpeg settings: {e}")
            return {}
    
    def backup_configuration(self):
        """Backup configuration files"""
        try:
            backup_dir = Path("backups")
            backup_dir.mkdir(exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            files_to_backup = [
                "config.json",
                "youtube_stream_bot.py",
                "ffmpeg_builder.py",
                "system_monitor.py"
            ]
            
            for file_path in files_to_backup:
                if os.path.exists(file_path):
                    backup_file = backup_dir / f"{file_path}_{timestamp}"
                    shutil.copy2(file_path, backup_file)
                    self.logger.info(f"Backed up: {file_path} -> {backup_file}")
            
            # Cleanup old backups (keep last 10)
            self.cleanup_old_backups()
            
        except Exception as e:
            self.logger.error(f"Error backing up configuration: {e}")
    
    def cleanup_old_backups(self, keep_count: int = 10):
        """Clean up old backup files"""
        backup_dir = Path("backups")
        if not backup_dir.exists():
            return
        
        try:
            backup_files = list(backup_dir.glob("*"))
            backup_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
            
            for old_backup in backup_files[keep_count:]:
                old_backup.unlink()
                self.logger.info(f"Deleted old backup: {old_backup.name}")
                
        except Exception as e:
            self.logger.error(f"Error cleaning old backups: {e}")
    
    def check_system_dependencies(self):
        """Check if all system dependencies are available"""
        dependencies = {
            "ffmpeg": ["ffmpeg", "-version"],
            "python3": ["python3", "--version"],
            "git": ["git", "--version"]
        }
        
        available_deps = {}
        
        for dep_name, cmd in dependencies.items():
            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    available_deps[dep_name] = True
                    self.logger.info(f"✅ {dep_name} is available")
                else:
                    available_deps[dep_name] = False
                    self.logger.warning(f"⚠️ {dep_name} returned error: {result.stderr}")
            except (subprocess.TimeoutExpired, FileNotFoundError):
                available_deps[dep_name] = False
                self.logger.error(f"❌ {dep_name} is not available")
        
        return available_deps
    
    def run_system_diagnostics(self):
        """Run system diagnostics and health checks"""
        self.logger.info("Running system diagnostics...")
        
        diagnostics = {
            "timestamp": datetime.now().isoformat(),
            "system_info": {},
            "dependencies": self.check_system_dependencies(),
            "disk_space": self.check_disk_space(),
            "config_valid": False
        }
        
        try:
            # System information
            diagnostics["system_info"] = {
                "platform": sys.platform,
                "python_version": sys.version,
                "cpu_count": os.cpu_count(),
                "memory_gb": round(psutil.virtual_memory().total / (1024**3), 2)
            }
            
            # Check config validity
            try:
                with open("config.json", 'r') as f:
                    json.load(f)
                diagnostics["config_valid"] = True
            except:
                diagnostics["config_valid"] = False
            
            # Log diagnostic results
            if diagnostics["config_valid"]:
                self.logger.info("✅ Configuration file is valid")
            else:
                self.logger.warning("⚠️ Configuration file has issues")
            
            deps_ok = all(diagnostics["dependencies"].values())
            if deps_ok:
                self.logger.info("✅ All dependencies are available")
            else:
                self.logger.warning("⚠️ Some dependencies are missing")
            
            if diagnostics["disk_space"]["available"]:
                self.logger.info("✅ Sufficient disk space available")
            else:
                self.logger.warning("⚠️ Low disk space")
            
            return diagnostics
            
        except Exception as e:
            self.logger.error(f"Error running diagnostics: {e}")
            return {"error": str(e)}
    
    def perform_full_maintenance(self):
        """Perform complete maintenance routine"""
        self.logger.info("Starting full system maintenance...")
        
        start_time = time.time()
        
        try:
            # Run diagnostics first
            diagnostics = self.run_system_diagnostics()
            
            # Perform cleanup tasks
            self.cleanup_log_files()
            self.rotate_large_logs()
            self.cleanup_temp_files()
            self.cleanup_video_cache()
            
            # Optimize system
            self.optimize_ffmpeg_settings()
            
            # Backup configuration
            if self.config["maintenance"].get("backup_config", True):
                self.backup_configuration()
            
            # Final disk space check
            disk_space = self.check_disk_space()
            
            elapsed_time = time.time() - start_time
            
            self.logger.info(f"Maintenance completed in {elapsed_time:.2f} seconds")
            self.logger.info(f"Disk space available: {disk_space['free_gb']} GB")
            
            return {
                "success": True,
                "elapsed_time": elapsed_time,
                "diagnostics": diagnostics,
                "disk_space": disk_space
            }
            
        except Exception as e:
            self.logger.error(f"Maintenance failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def quick_cleanup(self):
        """Perform quick cleanup (temp files and logs only)"""
        self.logger.info("Starting quick cleanup...")
        
        try:
            self.cleanup_temp_files()
            self.cleanup_log_files()
            
            disk_space = self.check_disk_space()
            self.logger.info(f"Quick cleanup completed. Disk space: {disk_space['free_gb']} GB")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Quick cleanup failed: {e}")
            return False

def main():
    """Command line interface for maintenance"""
    parser = argparse.ArgumentParser(description="YouTube Livestream System Maintenance")
    parser.add_argument("--config", default="config.json", help="Configuration file path")
    parser.add_argument("--full", action="store_true", help="Perform full maintenance")
    parser.add_argument("--quick", action="store_true", help="Perform quick cleanup")
    parser.add_argument("--diagnostics", action="store_true", help="Run diagnostics only")
    parser.add_argument("--cleanup-logs", action="store_true", help="Clean up log files only")
    parser.add_argument("--cleanup-temp", action="store_true", help="Clean up temp files only")
    parser.add_argument("--backup", action="store_true", help="Backup configuration only")
    parser.add_argument("--optimize", action="store_true", help="Optimize system settings only")
    
    args = parser.parse_args()
    
    maintenance = SystemMaintenance(args.config)
    
    if args.diagnostics:
        result = maintenance.run_system_diagnostics()
        print(json.dumps(result, indent=2))
    
    elif args.cleanup_logs:
        maintenance.cleanup_log_files()
        maintenance.rotate_large_logs()
    
    elif args.cleanup_temp:
        maintenance.cleanup_temp_files()
    
    elif args.backup:
        maintenance.backup_configuration()
    
    elif args.optimize:
        settings = maintenance.optimize_ffmpeg_settings()
        print("Optimized settings:")
        print(json.dumps(settings, indent=2))
    
    elif args.quick:
        maintenance.quick_cleanup()
    
    elif args.full:
        result = maintenance.perform_full_maintenance()
        print("Maintenance result:")
        print(json.dumps(result, indent=2))
    
    else:
        # Default: quick cleanup
        maintenance.quick_cleanup()

if __name__ == "__main__":
    main()