#!/usr/bin/env python3
"""
System Monitor for YouTube Livestream Automation
Author: MiniMax Agent
Created: 2025-11-05

Real-time monitoring and alerting for the livestream system
with Discord notifications and health checks.
"""

import json
import time
import logging
import psutil
import requests
import smtplib
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path
import threading
import signal
import sys

class SystemMonitor:
    """Monitor system health and livestream status"""
    
    def __init__(self, config_path: str = "config.json"):
        self.config = self.load_config(config_path)
        self.setup_logging()
        self.running = False
        self.monitor_thread = None
        
    def load_config(self, config_path: str) -> dict:
        """Load configuration from JSON file"""
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading config: {e}")
            return self.get_default_config()
    
    def get_default_config(self) -> dict:
        """Return default monitoring configuration"""
        return {
            "monitoring": {
                "discord_webhook": "",
                "email_smtp_server": "smtp.gmail.com",
                "email_smtp_port": 587,
                "email_username": "",
                "email_password": "",
                "email_recipients": [],
                "health_check_interval": 60,
                "disk_space_threshold": 10,  # GB
                "memory_threshold": 90,  # %
                "cpu_threshold": 90,  # %
                "stream_check_interval": 30,  # seconds
                "alert_cooldown": 300,  # seconds
                "max_alerts_per_hour": 10
            },
            "paths": {
                "logs_dir": "./logs"
            }
        }
    
    def setup_logging(self):
        """Setup logging for the monitor"""
        log_dir = Path(self.config["paths"]["logs_dir"])
        log_dir.mkdir(exist_ok=True)
        
        log_file = log_dir / f"monitor_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        # Track alert frequency
        self.alert_history = []
        
    def check_disk_space(self) -> dict:
        """Check available disk space"""
        disk_usage = psutil.disk_usage('/')
        free_gb = disk_usage.free / (1024**3)
        used_percent = disk_usage.used / (1024**3) / (disk_usage.total / (1024**3)) * 100
        
        return {
            "free_gb": round(free_gb, 2),
            "used_percent": round(used_percent, 2),
            "status": "ok" if free_gb > self.config["monitoring"]["disk_space_threshold"] else "warning"
        }
    
    def check_memory(self) -> dict:
        """Check system memory usage"""
        memory = psutil.virtual_memory()
        return {
            "used_percent": memory.percent,
            "available_gb": round(memory.available / (1024**3), 2),
            "total_gb": round(memory.total / (1024**3), 2),
            "status": "ok" if memory.percent < self.config["monitoring"]["memory_threshold"] else "warning"
        }
    
    def check_cpu(self) -> dict:
        """Check CPU usage"""
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count()
        
        return {
            "usage_percent": cpu_percent,
            "core_count": cpu_count,
            "status": "ok" if cpu_percent < self.config["monitoring"]["cpu_threshold"] else "warning"
        }
    
    def check_youtube_processes(self) -> dict:
        """Check if YouTube streaming processes are running"""
        try:
            # Look for youtube_stream_bot.py process
            bot_processes = []
            ffmpeg_processes = []
            
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    if proc.info['name'] == 'python3' and proc.info['cmdline']:
                        cmdline = ' '.join(proc.info['cmdline'])
                        if 'youtube_stream_bot.py' in cmdline:
                            bot_processes.append(proc)
                        elif 'ffmpeg' in cmdline:
                            ffmpeg_processes.append(proc)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            bot_running = len(bot_processes) > 0
            ffmpeg_running = len(ffmpeg_processes) > 0
            
            return {
                "bot_running": bot_running,
                "ffmpeg_running": ffmpeg_running,
                "bot_processes": len(bot_processes),
                "ffmpeg_processes": len(ffmpeg_processes),
                "status": "ok" if (bot_running and ffmpeg_running) else "warning"
            }
            
        except Exception as e:
            self.logger.error(f"Error checking processes: {e}")
            return {"status": "error", "error": str(e)}
    
    def check_network_connectivity(self) -> dict:
        """Check network connectivity to YouTube"""
        try:
            import urllib.request
            response = urllib.request.urlopen('https://www.youtube.com', timeout=10)
            return {"status": "ok", "response_code": response.getcode()}
        except Exception as e:
            return {"status": "error", "error": str(e)}
    
    def check_log_files(self) -> dict:
        """Check recent log files for errors"""
        log_dir = Path(self.config["paths"]["logs_dir"])
        if not log_dir.exists():
            return {"status": "error", "message": "Log directory not found"}
        
        error_count = 0
        recent_errors = []
        
        try:
            # Check log files from last 24 hours
            cutoff_time = datetime.now() - timedelta(hours=24)
            
            for log_file in log_dir.glob("*.log"):
                if log_file.stat().st_mtime > cutoff_time.timestamp():
                    with open(log_file, 'r') as f:
                        lines = f.readlines()
                        for line in lines[-100:]:  # Check last 100 lines
                            if 'ERROR' in line or 'CRITICAL' in line:
                                error_count += 1
                                if len(recent_errors) < 5:  # Keep only 5 recent errors
                                    recent_errors.append(line.strip())
            
            return {
                "error_count_24h": error_count,
                "recent_errors": recent_errors,
                "status": "ok" if error_count < 10 else "warning"
            }
            
        except Exception as e:
            return {"status": "error", "error": str(e)}
    
    def send_discord_alert(self, title: str, description: str, color: int = 0xff0000, 
                          fields: list = None) -> bool:
        """Send alert to Discord webhook"""
        try:
            webhook_url = self.config["monitoring"]["discord_webhook"]
            if not webhook_url:
                self.logger.warning("Discord webhook not configured")
                return False
            
            embed = {
                "title": title,
                "description": description,
                "color": color,
                "timestamp": datetime.now().isoformat(),
                "fields": fields or []
            }
            
            payload = {"embeds": [embed]}
            response = requests.post(webhook_url, json=payload, timeout=10)
            
            if response.status_code == 204:
                self.logger.info("Discord alert sent successfully")
                return True
            else:
                self.logger.error(f"Discord alert failed: {response.status_code}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error sending Discord alert: {e}")
            return False
    
    def send_email_alert(self, subject: str, body: str) -> bool:
        """Send alert via email"""
        try:
            smtp_config = self.config["monitoring"]
            if not all([smtp_config.get("email_username"), 
                       smtp_config.get("email_password"),
                       smtp_config.get("email_recipients")]):
                self.logger.warning("Email configuration incomplete")
                return False
            
            msg = MIMEMultipart()
            msg['From'] = smtp_config["email_username"]
            msg['To'] = ", ".join(smtp_config["email_recipients"])
            msg['Subject'] = subject
            
            msg.attach(MIMEText(body, 'plain'))
            
            server = smtplib.SMTP(smtp_config["email_smtp_server"], smtp_config["email_smtp_port"])
            server.starttls()
            server.login(smtp_config["email_username"], smtp_config["email_password"])
            server.send_message(msg)
            server.quit()
            
            self.logger.info("Email alert sent successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Error sending email alert: {e}")
            return False
    
    def check_alert_rate_limit(self, alert_type: str) -> bool:
        """Check if alert should be sent based on rate limiting"""
        now = time.time()
        
        # Clean old alerts (older than 1 hour)
        self.alert_history = [
            (timestamp, alert) for timestamp, alert in self.alert_history 
            if now - timestamp < 3600
        ]
        
        # Count alerts of this type in the last hour
        recent_alerts = len([
            timestamp for timestamp, alert in self.alert_history 
            if alert == alert_type and now - timestamp < 3600
        ])
        
        max_alerts = self.config["monitoring"].get("max_alerts_per_hour", 10)
        
        if recent_alerts >= max_alerts:
            self.logger.warning(f"Alert rate limit exceeded for {alert_type}")
            return False
        
        # Record this alert
        self.alert_history.append((now, alert_type))
        return True
    
    def perform_health_check(self) -> dict:
        """Perform comprehensive health check"""
        health = {
            "timestamp": datetime.now().isoformat(),
            "overall_status": "healthy",
            "checks": {},
            "alerts_sent": []
        }
        
        # Check all system components
        checks = {
            "disk_space": self.check_disk_space(),
            "memory": self.check_memory(),
            "cpu": self.check_cpu(),
            "processes": self.check_youtube_processes(),
            "network": self.check_network_connectivity(),
            "logs": self.check_log_files()
        }
        
        health["checks"] = checks
        
        # Determine overall status
        critical_checks = [name for name, check in checks.items() 
                          if check.get("status") == "error"]
        warning_checks = [name for name, check in checks.items() 
                         if check.get("status") == "warning"]
        
        if critical_checks:
            health["overall_status"] = "critical"
        elif warning_checks:
            health["overall_status"] = "warning"
        
        # Send alerts for issues
        if health["overall_status"] in ["critical", "warning"]:
            if self.check_alert_rate_limit("health_check"):
                self.send_health_alerts(health)
                health["alerts_sent"].append("health_check")
        
        # Log health status
        if health["overall_status"] != "healthy":
            self.logger.warning(f"Health check: {health['overall_status']} - {critical_checks + warning_checks}")
        
        return health
    
    def send_health_alerts(self, health: dict):
        """Send alerts based on health check results"""
        status = health["overall_status"]
        color = 0xff0000 if status == "critical" else 0xffaa00
        
        # Prepare alert details
        problem_checks = []
        for check_name, check_data in health["checks"].items():
            if check_data.get("status") in ["error", "warning"]:
                problem_checks.append({
                    "name": check_name.replace("_", " ").title(),
                    "value": f"Status: {check_data['status']}",
                    "inline": True
                })
        
        if problem_checks:
            fields = problem_checks[:10]  # Limit to 10 fields
            
            # Send Discord alert
            title = f"🚨 System Health Alert - {status.title()}"
            description = f"System health check at {health['timestamp']}"
            
            self.send_discord_alert(title, description, color, fields)
            
            # Send email alert
            email_body = f"""System Health Alert
            
Status: {status.title()}
Timestamp: {health['timestamp']}

Affected Components:
"""
            for check_name, check_data in health["checks"].items():
                if check_data.get("status") in ["error", "warning"]:
                    email_body += f"- {check_name.replace('_', ' ').title()}: {check_data['status']}\n"
            
            self.send_email_alert(f"System Health Alert - {status.title()}", email_body)
    
    def monitor_loop(self):
        """Main monitoring loop"""
        self.logger.info("Starting system monitoring...")
        
        while self.running:
            try:
                # Perform health check
                health = self.perform_health_check()
                
                # Log periodic status updates
                if health["overall_status"] == "healthy":
                    self.logger.debug(f"Health check OK - {health['timestamp']}")
                
                # Sleep until next check
                interval = self.config["monitoring"]["health_check_interval"]
                for _ in range(interval):
                    if not self.running:
                        break
                    time.sleep(1)
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                self.logger.error(f"Monitoring loop error: {e}")
                time.sleep(60)  # Wait longer on error
    
    def start_monitoring(self):
        """Start the monitoring system"""
        if self.running:
            self.logger.warning("Monitoring already running")
            return
        
        self.running = True
        self.monitor_thread = threading.Thread(target=self.monitor_loop)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()
        
        self.logger.info("System monitoring started")
    
    def stop_monitoring(self):
        """Stop the monitoring system"""
        self.running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)
        
        self.logger.info("System monitoring stopped")
    
    def get_system_stats(self) -> dict:
        """Get current system statistics"""
        return {
            "cpu": self.check_cpu(),
            "memory": self.check_memory(),
            "disk": self.check_disk_space(),
            "processes": self.check_youtube_processes(),
            "network": self.check_network_connectivity(),
            "timestamp": datetime.now().isoformat()
        }

def main():
    """Command line interface for system monitor"""
    import argparse
    
    parser = argparse.ArgumentParser(description="YouTube Livestream System Monitor")
    parser.add_argument("--config", default="config.json", help="Configuration file path")
    parser.add_argument("--daemon", action="store_true", help="Run as daemon")
    parser.add_argument("--once", action="store_true", help="Run health check once")
    parser.add_argument("--stats", action="store_true", help="Show current stats")
    
    args = parser.parse_args()
    
    monitor = SystemMonitor(args.config)
    
    if args.stats:
        stats = monitor.get_system_stats()
        print(json.dumps(stats, indent=2))
        return
    
    if args.once:
        health = monitor.perform_health_check()
        print(f"Overall Status: {health['overall_status']}")
        for check_name, check_data in health['checks'].items():
            print(f"{check_name}: {check_data.get('status', 'unknown')}")
        return
    
    if args.daemon:
        # Setup signal handlers for graceful shutdown
        def signal_handler(sig, frame):
            print("Shutting down...")
            monitor.stop_monitoring()
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        try:
            monitor.start_monitoring()
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            monitor.stop_monitoring()
    else:
        # Interactive mode
        try:
            monitor.start_monitoring()
            print("Monitoring started. Press Ctrl+C to stop...")
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            monitor.stop_monitoring()
            print("Monitoring stopped.")

if __name__ == "__main__":
    main()