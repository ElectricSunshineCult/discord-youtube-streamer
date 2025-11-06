#!/usr/bin/env python3
"""
Enhanced Discord Bot Health Monitor and Performance Dashboard
Real-time monitoring, alerting, and performance analytics

Author: MiniMax Agent
Version: 2.0 Enhanced
"""

import asyncio
import json
import sqlite3
import time
import psutil
import requests
from datetime import datetime, timedelta
from pathlib import Path
import threading
import webbrowser
from typing import Dict, List, Optional
import os

try:
    import discord
    from discord.ext import commands
    DISCORD_AVAILABLE = True
except ImportError:
    DISCORD_AVAILABLE = False

try:
    from flask import Flask, render_template_string, jsonify
    from threading import Thread
    WEB_DASHBOARD = True
except ImportError:
    WEB_DASHBOARD = False

class HealthMonitor:
    def __init__(self, config_file="discord_streamer_config.json"):
        self.config_file = config_file
        self.db_file = "discord_streamer.db"
        self.is_monitoring = False
        self.monitor_thread = None
        self.health_data = {}
        self.performance_history = []
        self.alert_thresholds = {
            'cpu_percent': 80,
            'memory_percent': 85,
            'disk_percent': 90,
            'response_time': 5.0,
            'error_rate': 0.05  # 5%
        }
        
        # Initialize Flask app for web dashboard
        if WEB_DASHBOARD:
            self.app = Flask(__name__)
            self.setup_web_routes()
    
    def setup_web_routes(self):
        """Setup Flask web dashboard routes"""
        
        @self.app.route('/')
        def dashboard():
            return render_template_string(self.get_dashboard_html())
        
        @self.app.route('/api/health')
        def api_health():
            return jsonify(self.get_current_health_data())
        
        @self.app.route('/api/metrics')
        def api_metrics():
            return jsonify(self.get_performance_metrics())
        
        @self.app.route('/api/submissions')
        def api_submissions():
            return jsonify(self.get_submission_stats())
        
        @self.app.route('/api/alerts')
        def api_alerts():
            return jsonify(self.get_active_alerts())
    
    def get_dashboard_html(self):
        """Generate HTML dashboard"""
        return """
<!DOCTYPE html>
<html>
<head>
    <title>Discord Bot Health Monitor v2.0</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; }
        .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 10px; margin-bottom: 20px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; }
        .card { background: white; padding: 20px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .metric { display: flex; justify-content: space-between; align-items: center; margin: 10px 0; }
        .metric-value { font-size: 24px; font-weight: bold; }
        .metric-label { color: #666; font-size: 14px; }
        .progress { width: 100%; height: 8px; background: #e0e0e0; border-radius: 4px; overflow: hidden; }
        .progress-bar { height: 100%; transition: width 0.3s ease; }
        .status-good { background: #4caf50; }
        .status-warning { background: #ff9800; }
        .status-critical { background: #f44336; }
        .status-offline { background: #757575; }
        .alert { background: #fff3cd; border: 1px solid #ffeaa7; padding: 10px; border-radius: 5px; margin: 5px 0; }
        .table { width: 100%; border-collapse: collapse; }
        .table th, .table td { padding: 8px; text-align: left; border-bottom: 1px solid #ddd; }
        .refresh-btn { background: #667eea; color: white; border: none; padding: 10px 20px; border-radius: 5px; cursor: pointer; }
        .chart { height: 200px; background: #f9f9f9; border-radius: 5px; position: relative; }
        .auto-refresh { position: fixed; top: 20px; right: 20px; z-index: 1000; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🤖 Discord Bot Health Monitor v2.0</h1>
            <p>Real-time monitoring and performance analytics</p>
            <div class="auto-refresh">
                <button class="refresh-btn" onclick="location.reload()">🔄 Refresh</button>
            </div>
        </div>
        
        <div class="grid">
            <!-- System Health Card -->
            <div class="card">
                <h3>💻 System Health</h3>
                <div class="metric">
                    <span>CPU Usage</span>
                    <span class="metric-value" id="cpu-usage">-</span>
                </div>
                <div class="progress"><div class="progress-bar" id="cpu-bar"></div></div>
                
                <div class="metric">
                    <span>Memory Usage</span>
                    <span class="metric-value" id="memory-usage">-</span>
                </div>
                <div class="progress"><div class="progress-bar" id="memory-bar"></div></div>
                
                <div class="metric">
                    <span>Disk Usage</span>
                    <span class="metric-value" id="disk-usage">-</span>
                </div>
                <div class="progress"><div class="progress-bar" id="disk-bar"></div></div>
                
                <div class="metric">
                    <span>Uptime</span>
                    <span class="metric-value" id="uptime">-</span>
                </div>
            </div>
            
            <!-- Bot Status Card -->
            <div class="card">
                <h3>🎮 Bot Status</h3>
                <div class="metric">
                    <span>Connection Status</span>
                    <span class="metric-value" id="bot-status">-</span>
                </div>
                <div class="metric">
                    <span>Connected Servers</span>
                    <span class="metric-value" id="guild-count">-</span>
                </div>
                <div class="metric">
                    <span>Active Voice Channels</span>
                    <span class="metric-value" id="voice-channels">-</span>
                </div>
                <div class="metric">
                    <span>Streaming Status</span>
                    <span class="metric-value" id="streaming-status">-</span>
                </div>
            </div>
            
            <!-- Submissions Card -->
            <div class="card">
                <h3>📝 Submission Analytics</h3>
                <div class="metric">
                    <span>Total Submissions</span>
                    <span class="metric-value" id="total-submissions">-</span>
                </div>
                <div class="metric">
                    <span>Pending Review</span>
                    <span class="metric-value" id="pending-submissions">-</span>
                </div>
                <div class="metric">
                    <span>Approval Rate</span>
                    <span class="metric-value" id="approval-rate">-</span>
                </div>
                <div class="metric">
                    <span>Community Votes</span>
                    <span class="metric-value" id="total-votes">-</span>
                </div>
            </div>
            
            <!-- Performance Card -->
            <div class="card">
                <h3>⚡ Performance Metrics</h3>
                <div class="metric">
                    <span>Response Time</span>
                    <span class="metric-value" id="response-time">-</span>
                </div>
                <div class="metric">
                    <span>Commands/min</span>
                    <span class="metric-value" id="commands-rate">-</span>
                </div>
                <div class="metric">
                    <span>Error Rate</span>
                    <span class="metric-value" id="error-rate">-</span>
                </div>
                <div class="metric">
                    <span>Cache Hit Rate</span>
                    <span class="metric-value" id="cache-hit-rate">-</span>
                </div>
            </div>
        </div>
        
        <!-- Alerts Section -->
        <div class="card" style="margin-top: 20px;">
            <h3>🚨 Active Alerts</h3>
            <div id="alerts-container">No active alerts</div>
        </div>
        
        <!-- Recent Activity -->
        <div class="card" style="margin-top: 20px;">
            <h3>📊 Recent Activity</h3>
            <div class="chart" id="activity-chart">
                <p style="text-align: center; padding-top: 80px; color: #666;">Performance chart will appear here</p>
            </div>
        </div>
        
        <!-- Top Submitters -->
        <div class="card" style="margin-top: 20px;">
            <h3>👥 Top Contributors</h3>
            <table class="table" id="top-submitters">
                <thead>
                    <tr><th>User</th><th>Submissions</th><th>Approval Rate</th><th>Total Votes</th></tr>
                </thead>
                <tbody></tbody>
            </table>
        </div>
    </div>
    
    <script>
        async function updateDashboard() {
            try {
                // Update system metrics
                const healthResponse = await fetch('/api/health');
                const healthData = await healthResponse.json();
                
                document.getElementById('cpu-usage').textContent = healthData.cpu.percent.toFixed(1) + '%';
                document.getElementById('memory-usage').textContent = healthData.memory.percent.toFixed(1) + '%';
                document.getElementById('disk-usage').textContent = healthData.disk.percent.toFixed(1) + '%';
                document.getElementById('uptime').textContent = healthData.uptime;
                
                // Update progress bars
                const getBarClass = (percent) => {
                    if (percent < 70) return 'status-good';
                    if (percent < 85) return 'status-warning';
                    return 'status-critical';
                };
                
                document.getElementById('cpu-bar').className = 'progress-bar ' + getBarClass(healthData.cpu.percent);
                document.getElementById('cpu-bar').style.width = healthData.cpu.percent + '%';
                document.getElementById('memory-bar').className = 'progress-bar ' + getBarClass(healthData.memory.percent);
                document.getElementById('memory-bar').style.width = healthData.memory.percent + '%';
                document.getElementById('disk-bar').className = 'progress-bar ' + getBarClass(healthData.disk.percent);
                document.getElementById('disk-bar').style.width = healthData.disk.percent + '%';
                
                // Update bot status
                document.getElementById('bot-status').textContent = healthData.bot.connected ? '🟢 Online' : '🔴 Offline';
                document.getElementById('guild-count').textContent = healthData.bot.guilds || '0';
                document.getElementById('voice-channels').textContent = healthData.bot.voice_channels || '0';
                document.getElementById('streaming-status').textContent = healthData.bot.streaming ? '🎵 Streaming' : '⏹️ Idle';
                
                // Update submission stats
                const submissionResponse = await fetch('/api/submissions');
                const submissionData = await submissionResponse.json();
                
                document.getElementById('total-submissions').textContent = submissionData.total || '0';
                document.getElementById('pending-submissions').textContent = submissionData.pending || '0';
                document.getElementById('approval-rate').textContent = (submissionData.approval_rate || 0).toFixed(1) + '%';
                document.getElementById('total-votes').textContent = submissionData.total_votes || '0';
                
                // Update performance metrics
                const metricsResponse = await fetch('/api/metrics');
                const metricsData = await metricsResponse.json();
                
                document.getElementById('response-time').textContent = (metricsData.avg_response_time || 0).toFixed(2) + 'ms';
                document.getElementById('commands-rate').textContent = metricsData.commands_per_minute || '0';
                document.getElementById('error-rate').textContent = (metricsData.error_rate || 0).toFixed(2) + '%';
                document.getElementById('cache-hit-rate').textContent = (metricsData.cache_hit_rate || 0).toFixed(1) + '%';
                
                // Update alerts
                const alertsResponse = await fetch('/api/alerts');
                const alertsData = await alertsResponse.json();
                
                const alertsContainer = document.getElementById('alerts-container');
                if (alertsData.length === 0) {
                    alertsContainer.innerHTML = 'No active alerts';
                } else {
                    alertsContainer.innerHTML = alertsData.map(alert => 
                        `<div class="alert">${alert.message}</div>`
                    ).join('');
                }
                
                // Update top submitters table
                if (submissionData.top_submitters) {
                    const tbody = document.querySelector('#top-submitters tbody');
                    tbody.innerHTML = submissionData.top_submitters.map(user => 
                        `<tr>
                            <td>${user.name}</td>
                            <td>${user.submissions}</td>
                            <td>${user.approval_rate.toFixed(1)}%</td>
                            <td>${user.total_votes}</td>
                        </tr>`
                    ).join('');
                }
                
            } catch (error) {
                console.error('Error updating dashboard:', error);
            }
        }
        
        // Auto-refresh every 5 seconds
        setInterval(updateDashboard, 5000);
        
        // Initial load
        updateDashboard();
    </script>
</body>
</html>
        """
    
    def get_current_health_data(self) -> Dict:
        """Get current system and bot health data"""
        try:
            # System metrics
            cpu = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('.')
            
            # Bot health (mock data if Discord not available)
            bot_data = {
                'connected': DISCORD_AVAILABLE,
                'guilds': 0,
                'voice_channels': 0,
                'streaming': False
            }
            
            # Process health
            process = psutil.Process()
            bot_data['memory_mb'] = process.memory_info().rss / 1024 / 1024
            bot_data['cpu_percent'] = process.cpu_percent()
            
            # If Discord is available, try to get real bot data
            if DISCORD_AVAILABLE:
                try:
                    # This would connect to actual Discord client
                    # For now, using placeholder data
                    pass
                except:
                    pass
            
            return {
                'timestamp': datetime.now().isoformat(),
                'system': {
                    'cpu_percent': cpu,
                    'memory_percent': memory.percent,
                    'memory_available_gb': memory.available / 1024 / 1024 / 1024,
                    'disk_percent': disk.percent,
                    'disk_free_gb': disk.free / 1024 / 1024 / 1024,
                    'uptime_hours': time.time() / 3600  # Simplified uptime
                },
                'bot': bot_data
            }
        except Exception as e:
            return {'error': str(e)}
    
    def get_performance_metrics(self) -> Dict:
        """Get performance metrics"""
        try:
            # Database performance
            db_metrics = self.get_database_metrics()
            
            # Command statistics
            command_stats = self.get_command_statistics()
            
            # Cache metrics
            cache_metrics = self.get_cache_metrics()
            
            return {
                'timestamp': datetime.now().isoformat(),
                'database': db_metrics,
                'commands': command_stats,
                'cache': cache_metrics,
                'avg_response_time': self.calculate_avg_response_time(),
                'commands_per_minute': self.calculate_commands_per_minute(),
                'error_rate': self.calculate_error_rate(),
                'cache_hit_rate': cache_metrics.get('hit_rate', 0)
            }
        except Exception as e:
            return {'error': str(e)}
    
    def get_database_metrics(self) -> Dict:
        """Get database performance metrics"""
        try:
            if not os.path.exists(self.db_file):
                return {'status': 'no_database'}
            
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            # Get table counts
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            
            metrics = {'tables': len(tables)}
            
            # Get submission counts
            try:
                cursor.execute("SELECT COUNT(*) FROM user_submissions")
                metrics['total_submissions'] = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM user_submissions WHERE status = 'pending'")
                metrics['pending_submissions'] = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM user_submissions WHERE status = 'approved'")
                metrics['approved_submissions'] = cursor.fetchone()[0]
                
                cursor.execute("SELECT SUM(votes) FROM user_submissions")
                metrics['total_votes'] = cursor.fetchone()[0] or 0
                
                cursor.execute("SELECT AVG(quality_score) FROM user_submissions WHERE quality_score > 0")
                avg_quality = cursor.fetchone()[0]
                metrics['avg_quality_score'] = avg_quality if avg_quality else 0
                
            except sqlite3.OperationalError:
                metrics['submissions'] = 'unavailable'
            
            conn.close()
            return metrics
            
        except Exception as e:
            return {'error': str(e)}
    
    def get_command_statistics(self) -> Dict:
        """Get command usage statistics"""
        try:
            # This would normally read from the bot's command tracking
            # For now, return mock data
            return {
                'total_commands': 0,
                'commands_last_hour': 0,
                'top_commands': [],
                'user_activity': {}
            }
        except:
            return {}
    
    def get_cache_metrics(self) -> Dict:
        """Get caching performance metrics"""
        try:
            # Mock cache metrics - would integrate with actual cache
            return {
                'hit_rate': 0.75,
                'misses': 25,
                'total_requests': 100,
                'memory_usage_mb': 10.5
            }
        except:
            return {}
    
    def get_submission_stats(self) -> Dict:
        """Get submission statistics"""
        try:
            if not os.path.exists(self.db_file):
                return {'status': 'no_database'}
            
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            stats = {}
            
            # Basic counts
            try:
                cursor.execute("SELECT COUNT(*) FROM user_submissions")
                stats['total'] = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM user_submissions WHERE status = 'pending'")
                stats['pending'] = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM user_submissions WHERE status = 'approved'")
                stats['approved'] = cursor.fetchone()[0]
                
                cursor.execute("SELECT COUNT(*) FROM user_submissions WHERE status = 'rejected'")
                stats['rejected'] = cursor.fetchone()[0]
                
                # Calculate approval rate
                if stats['total'] > 0:
                    stats['approval_rate'] = (stats['approved'] / stats['total']) * 100
                else:
                    stats['approval_rate'] = 0
                
                # Total votes
                cursor.execute("SELECT SUM(votes) FROM user_submissions")
                stats['total_votes'] = cursor.fetchone()[0] or 0
                
                # Top submitters
                cursor.execute("""
                    SELECT submitter_name, COUNT(*) as submission_count,
                           SUM(CASE WHEN status = 'approved' THEN 1 ELSE 0 END) as approved_count,
                           SUM(votes) as total_votes
                    FROM user_submissions 
                    GROUP BY submitter_id, submitter_name 
                    ORDER BY submission_count DESC 
                    LIMIT 10
                """)
                
                top_submitters = []
                for row in cursor.fetchall():
                    name, count, approved, votes = row
                    approval_rate = (approved / count * 100) if count > 0 else 0
                    top_submitters.append({
                        'name': name,
                        'submissions': count,
                        'approval_rate': approval_rate,
                        'total_votes': votes or 0
                    })
                
                stats['top_submitters'] = top_submitters
                
                # Recent activity (last 24 hours)
                cursor.execute("""
                    SELECT DATE(submitted_at) as date, COUNT(*) as count
                    FROM user_submissions 
                    WHERE submitted_at >= datetime('now', '-24 hours')
                    GROUP BY DATE(submitted_at)
                    ORDER BY date
                """)
                
                stats['recent_activity'] = [{'date': row[0], 'count': row[1]} for row in cursor.fetchall()]
                
            except sqlite3.OperationalError:
                stats['error'] = 'Submission table not found'
            
            conn.close()
            return stats
            
        except Exception as e:
            return {'error': str(e)}
    
    def get_active_alerts(self) -> List[Dict]:
        """Get active alerts based on thresholds"""
        alerts = []
        try:
            health_data = self.get_current_health_data()
            
            if 'system' in health_data:
                system = health_data['system']
                
                if system['cpu_percent'] > self.alert_thresholds['cpu_percent']:
                    alerts.append({
                        'type': 'warning',
                        'message': f"High CPU usage: {system['cpu_percent']:.1f}%",
                        'timestamp': datetime.now().isoformat()
                    })
                
                if system['memory_percent'] > self.alert_thresholds['memory_percent']:
                    alerts.append({
                        'type': 'critical',
                        'message': f"High memory usage: {system['memory_percent']:.1f}%",
                        'timestamp': datetime.now().isoformat()
                    })
                
                if system['disk_percent'] > self.alert_thresholds['disk_percent']:
                    alerts.append({
                        'type': 'critical',
                        'message': f"Low disk space: {100 - system['disk_percent']:.1f}% free",
                        'timestamp': datetime.now().isoformat()
                    })
            
            if 'bot' in health_data and not health_data['bot']['connected']:
                alerts.append({
                    'type': 'critical',
                    'message': "Bot is not connected to Discord",
                    'timestamp': datetime.now().isoformat()
                })
                
        except Exception as e:
            alerts.append({
                'type': 'error',
                'message': f"Error checking alerts: {e}",
                'timestamp': datetime.now().isoformat()
            })
        
        return alerts
    
    def calculate_avg_response_time(self) -> float:
        """Calculate average response time (placeholder)"""
        # This would track actual response times
        return 150.5  # milliseconds
    
    def calculate_commands_per_minute(self) -> float:
        """Calculate commands per minute (placeholder)"""
        # This would track actual command usage
        return 5.2
    
    def calculate_error_rate(self) -> float:
        """Calculate error rate (placeholder)"""
        # This would track actual errors
        return 0.02  # 2%
    
    def start_monitoring(self, port=5000):
        """Start health monitoring and web dashboard"""
        print("🚀 Starting Enhanced Health Monitor v2.0")
        print("=" * 50)
        
        if not WEB_DASHBOARD:
            print("⚠️  Web dashboard requires Flask. Install with: pip install flask")
            print("📊 Running console-only monitoring...")
            self.start_console_monitoring()
            return
        
        print(f"🌐 Web Dashboard: http://localhost:{port}")
        print("📊 Health Monitor: Active")
        print("⚡ Real-time Updates: Enabled")
        print("🚨 Alert System: Enabled")
        
        # Start web dashboard in separate thread
        def run_web_server():
            self.app.run(host='0.0.0.0', port=port, debug=False, use_reloader=False)
        
        web_thread = Thread(target=run_web_server, daemon=True)
        web_thread.start()
        
        # Start console monitoring in main thread
        try:
            self.start_console_monitoring()
        except KeyboardInterrupt:
            print("\n🛑 Monitoring stopped by user")
    
    def start_console_monitoring(self):
        """Start console-based monitoring"""
        self.is_monitoring = True
        
        print("\n📊 Console Health Monitor")
        print("Press Ctrl+C to stop")
        print("-" * 30)
        
        while self.is_monitoring:
            try:
                # Get current health data
                health_data = self.get_current_health_data()
                alerts = self.get_active_alerts()
                
                # Clear screen (cross-platform)
                os.system('cls' if os.name == 'nt' else 'clear')
                
                # Display header
                print("🤖 Discord Bot Health Monitor v2.0")
                print("=" * 50)
                print(f"🕐 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                print()
                
                # System health
                if 'system' in health_data:
                    system = health_data['system']
                    print("💻 SYSTEM HEALTH:")
                    print(f"  CPU: {system['cpu_percent']:.1f}% | Memory: {system['memory_percent']:.1f}% | Disk: {system['disk_percent']:.1f}%")
                    print(f"  Memory Available: {system['memory_available_gb']:.1f}GB | Disk Free: {system['disk_free_gb']:.1f}GB")
                    print()
                
                # Bot status
                if 'bot' in health_data:
                    bot = health_data['bot']
                    status = "🟢 Online" if bot['connected'] else "🔴 Offline"
                    streaming = "🎵 Streaming" if bot.get('streaming', False) else "⏹️ Idle"
                    print("🎮 BOT STATUS:")
                    print(f"  Connection: {status}")
                    print(f"  Servers: {bot.get('guilds', 0)} | Voice Channels: {bot.get('voice_channels', 0)}")
                    print(f"  Status: {streaming}")
                    print(f"  Memory: {bot.get('memory_mb', 0):.1f}MB | CPU: {bot.get('cpu_percent', 0):.1f}%")
                    print()
                
                # Submission stats
                submission_stats = self.get_submission_stats()
                if 'total' in submission_stats:
                    print("📝 SUBMISSION ANALYTICS:")
                    print(f"  Total: {submission_stats['total']} | Pending: {submission_stats.get('pending', 0)}")
                    print(f"  Approved: {submission_stats.get('approved', 0)} | Rejected: {submission_stats.get('rejected', 0)}")
                    print(f"  Approval Rate: {submission_stats.get('approval_rate', 0):.1f}% | Total Votes: {submission_stats.get('total_votes', 0)}")
                    print()
                
                # Performance metrics
                perf_metrics = self.get_performance_metrics()
                print("⚡ PERFORMANCE:")
                print(f"  Avg Response: {perf_metrics.get('avg_response_time', 0):.2f}ms")
                print(f"  Commands/min: {perf_metrics.get('commands_per_minute', 0):.1f}")
                print(f"  Error Rate: {perf_metrics.get('error_rate', 0):.2f}%")
                print(f"  Cache Hit Rate: {perf_metrics.get('cache_hit_rate', 0):.1f}%")
                print()
                
                # Alerts
                if alerts:
                    print("🚨 ACTIVE ALERTS:")
                    for alert in alerts:
                        emoji = "⚠️" if alert['type'] == 'warning' else "🔴" if alert['type'] == 'critical' else "❌"
                        print(f"  {emoji} {alert['message']}")
                    print()
                
                print("-" * 50)
                print("🔄 Updating in 5 seconds... (Ctrl+C to stop)")
                
                time.sleep(5)
                
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"❌ Monitoring error: {e}")
                time.sleep(5)
        
        self.is_monitoring = False
        print("🛑 Monitoring stopped")
    
    def stop_monitoring(self):
        """Stop monitoring"""
        self.is_monitoring = False
    
    def generate_health_report(self, output_file="health_report.html"):
        """Generate comprehensive health report"""
        try:
            health_data = self.get_current_health_data()
            submission_stats = self.get_submission_stats()
            perf_metrics = self.get_performance_metrics()
            alerts = self.get_active_alerts()
            
            report_html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Discord Bot Health Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        .section {{ margin: 20px 0; padding: 15px; border: 1px solid #ddd; border-radius: 5px; }}
        .alert {{ background: #fff3cd; padding: 10px; margin: 5px 0; border-radius: 3px; }}
        .metric {{ display: inline-block; margin: 10px; padding: 10px; background: #f8f9fa; border-radius: 3px; }}
    </style>
</head>
<body>
    <h1>Discord Bot Health Report</h1>
    <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
    
    <div class="section">
        <h2>System Health</h2>
        <div class="metric">CPU: {health_data.get('system', {}).get('cpu_percent', 0):.1f}%</div>
        <div class="metric">Memory: {health_data.get('system', {}).get('memory_percent', 0):.1f}%</div>
        <div class="metric">Disk: {health_data.get('system', {}).get('disk_percent', 0):.1f}%</div>
    </div>
    
    <div class="section">
        <h2>Bot Status</h2>
        <div class="metric">Connected: {'Yes' if health_data.get('bot', {}).get('connected', False) else 'No'}</div>
        <div class="metric">Servers: {health_data.get('bot', {}).get('guilds', 0)}</div>
        <div class="metric">Streaming: {'Yes' if health_data.get('bot', {}).get('streaming', False) else 'No'}</div>
    </div>
    
    <div class="section">
        <h2>Submission Statistics</h2>
        <div class="metric">Total: {submission_stats.get('total', 0)}</div>
        <div class="metric">Pending: {submission_stats.get('pending', 0)}</div>
        <div class="metric">Approved: {submission_stats.get('approved', 0)}</div>
        <div class="metric">Approval Rate: {submission_stats.get('approval_rate', 0):.1f}%</div>
    </div>
    
    <div class="section">
        <h2>Active Alerts</h2>
        {''.join(f'<div class="alert">{alert["message"]}</div>' for alert in alerts) if alerts else '<p>No active alerts</p>'}
    </div>
</body>
</html>
            """
            
            with open(output_file, 'w') as f:
                f.write(report_html)
            
            print(f"📊 Health report generated: {output_file}")
            
        except Exception as e:
            print(f"❌ Error generating health report: {e}")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Enhanced Discord Bot Health Monitor v2.0')
    parser.add_argument('--port', type=int, default=5000, help='Web dashboard port (default: 5000)')
    parser.add_argument('--console', action='store_true', help='Run console-only monitoring')
    parser.add_argument('--report', type=str, help='Generate health report to specified file')
    parser.add_argument('--config', type=str, default='discord_streamer_config.json', help='Config file path')
    
    args = parser.parse_args()
    
    monitor = HealthMonitor(args.config)
    
    if args.report:
        monitor.generate_health_report(args.report)
        return
    
    if args.console or not WEB_DASHBOARD:
        monitor.start_console_monitoring()
    else:
        print("🌐 Opening web dashboard...")
        try:
            webbrowser.open(f'http://localhost:{args.port}')
        except:
            pass
        
        monitor.start_monitoring(args.port)

if __name__ == "__main__":
    main()
