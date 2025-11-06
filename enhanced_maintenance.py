#!/usr/bin/env python3
"""
Enhanced Discord Bot Update and Maintenance Script
Comprehensive system maintenance, updates, and optimization

Author: MiniMax Agent
Version: 2.0 Enhanced
"""

import os
import sys
import json
import sqlite3
import shutil
import subprocess
import time
import requests
from datetime import datetime, timedelta
from pathlib import Path
import zipfile
import tempfile

class MaintenanceManager:
    def __init__(self):
        self.config_file = "discord_streamer_config.json"
        self.db_file = "discord_streamer.db"
        self.backup_dir = "backups"
        self.log_file = "maintenance.log"
        
        # Ensure backup directory exists
        Path(self.backup_dir).mkdir(exist_ok=True)
        
        print("🛠️  Enhanced Discord Bot Maintenance Manager v2.0")
        print("=" * 55)
    
    def log(self, message, level="INFO"):
        """Log maintenance actions"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {level}: {message}"
        
        print(f"[{level}] {message}")
        
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(log_entry + "\n")
    
    def create_backup(self, backup_name=None):
        """Create comprehensive backup"""
        if not backup_name:
            backup_name = f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        backup_path = Path(self.backup_dir) / backup_name
        backup_path.mkdir(exist_ok=True)
        
        self.log(f"Creating backup: {backup_name}")
        
        try:
            # Backup database
            if os.path.exists(self.db_file):
                shutil.copy2(self.db_file, backup_path / "discord_streamer.db")
                self.log("Database backed up")
            
            # Backup configuration
            if os.path.exists(self.config_file):
                shutil.copy2(self.config_file, backup_path / "discord_streamer_config.json")
                self.log("Configuration backed up")
            
            # Backup logs
            log_files = ["discord_streamer.log", "maintenance.log"]
            for log_file in log_files:
                if os.path.exists(log_file):
                    shutil.copy2(log_file, backup_path / log_file)
            self.log("Log files backed up")
            
            # Backup custom files
            custom_files = ["start_discord_bot.bat", "start_discord_bot.sh"]
            for file_path in custom_files:
                if os.path.exists(file_path):
                    shutil.copy2(file_path, backup_path / file_path)
            self.log("Startup scripts backed up")
            
            # Create backup info
            backup_info = {
                'name': backup_name,
                'created': datetime.now().isoformat(),
                'version': '2.0',
                'files': [
                    'discord_streamer.db',
                    'discord_streamer_config.json',
                    'discord_streamer.log',
                    'maintenance.log'
                ]
            }
            
            with open(backup_path / "backup_info.json", 'w') as f:
                json.dump(backup_info, f, indent=2)
            
            # Create zip archive
            zip_path = Path(self.backup_dir) / f"{backup_name}.zip"
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file_path in backup_path.iterdir():
                    if file_path.is_file():
                        zipf.write(file_path, file_path.name)
            
            # Clean up directory (keep zip)
            shutil.rmtree(backup_path)
            
            self.log(f"Backup completed: {zip_path}")
            return str(zip_path)
            
        except Exception as e:
            self.log(f"Backup failed: {e}", "ERROR")
            return None
    
    def restore_backup(self, backup_path):
        """Restore from backup"""
        if not os.path.exists(backup_path):
            self.log(f"Backup file not found: {backup_path}", "ERROR")
            return False
        
        self.log(f"Restoring from backup: {backup_path}")
        
        try:
            # Extract backup
            with zipfile.ZipFile(backup_path, 'r') as zipf:
                zipf.extractall(".")
            
            # Create restore backup first
            self.create_backup(f"pre_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
            
            self.log("Backup restored successfully")
            return True
            
        except Exception as e:
            self.log(f"Restore failed: {e}", "ERROR")
            return False
    
    def optimize_database(self):
        """Optimize database performance"""
        self.log("Optimizing database...")
        
        if not os.path.exists(self.db_file):
            self.log("Database file not found", "WARNING")
            return False
        
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            # Get database stats before optimization
            cursor.execute("PRAGMA page_size")
            page_size = cursor.fetchone()[0]
            
            cursor.execute("PRAGMA page_count")
            page_count = cursor.fetchone()[0]
            
            self.log(f"Database stats - Page size: {page_size}, Pages: {page_count}")
            
            # Enable WAL mode for better concurrency
            cursor.execute("PRAGMA journal_mode=WAL")
            self.log("Enabled WAL mode")
            
            # Optimize database
            cursor.execute("VACUUM")
            self.log("Database vacuumed")
            
            cursor.execute("ANALYZE")
            self.log("Database analyzed")
            
            # Optimize indexes
            cursor.execute("PRAGMA optimize")
            self.log("Indexes optimized")
            
            # Get new stats
            cursor.execute("PRAGMA page_count")
            new_page_count = cursor.fetchone()[0]
            
            reduction = ((page_count - new_page_count) / page_count * 100) if page_count > 0 else 0
            self.log(f"Database optimization complete - {reduction:.1f}% space saved")
            
            conn.close()
            return True
            
        except Exception as e:
            self.log(f"Database optimization failed: {e}", "ERROR")
            return False
    
    def clean_old_data(self, days=30):
        """Clean old submissions and logs"""
        self.log(f"Cleaning data older than {days} days...")
        
        if not os.path.exists(self.db_file):
            self.log("Database file not found", "WARNING")
            return False
        
        try:
            conn = sqlite3.connect(self.db_file)
            cursor = conn.cursor()
            
            cutoff_date = datetime.now() - timedelta(days=days)
            
            # Clean old submissions
            cursor.execute("""
                DELETE FROM user_submissions 
                WHERE submitted_at < ? AND status IN ('approved', 'rejected', 'cancelled')
            """, (cutoff_date,))
            
            deleted_submissions = cursor.rowcount
            
            # Clean old votes
            cursor.execute("""
                DELETE FROM submission_votes 
                WHERE voted_at < ?
            """, (cutoff_date,))
            
            deleted_votes = cursor.rowcount
            
            # Clean old health records
            cursor.execute("""
                DELETE FROM bot_health 
                WHERE recorded_at < ?
            """, (cutoff_date,))
            
            deleted_health = cursor.rowcount
            
            conn.commit()
            conn.close()
            
            self.log(f"Cleanup complete - Deleted {deleted_submissions} submissions, {deleted_votes} votes, {deleted_health} health records")
            return True
            
        except Exception as e:
            self.log(f"Data cleanup failed: {e}", "ERROR")
            return False
    
    def update_dependencies(self):
        """Update Python dependencies"""
        self.log("Checking for dependency updates...")
        
        try:
            # Check current versions
            result = subprocess.run([sys.executable, "-m", "pip", "list", "--outdated"], 
                                  capture_output=True, text=True)
            
            if result.returncode == 0:
                outdated_lines = result.stdout.strip().split('\n')[2:]  # Skip header
                if outdated_lines and outdated_lines[0]:
                    self.log("Outdated packages found:")
                    for line in outdated_lines:
                        self.log(f"  {line}")
                    
                    # Ask for confirmation
                    response = input("\nUpdate outdated packages? (y/N): ").lower().strip()
                    if response == 'y':
                        subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "-r", "discord_requirements.txt"])
                        self.log("Dependencies updated")
                    else:
                        self.log("Dependency update skipped")
                else:
                    self.log("All dependencies are up to date")
            else:
                self.log("Could not check for updates", "WARNING")
            
            return True
            
        except Exception as e:
            self.log(f"Dependency update check failed: {e}", "ERROR")
            return False
    
    def run_health_check(self):
        """Run comprehensive health check"""
        self.log("Running comprehensive health check...")
        
        issues = []
        
        # Check disk space
        disk = shutil.disk_usage('.')
        free_gb = disk.free / 1024**3
        if free_gb < 1:
            issues.append(f"Low disk space: {free_gb:.1f}GB free")
        
        # Check memory
        import psutil
        memory = psutil.virtual_memory()
        if memory.percent > 90:
            issues.append(f"High memory usage: {memory.percent:.1f}%")
        
        # Check database
        if os.path.exists(self.db_file):
            try:
                conn = sqlite3.connect(self.db_file)
                cursor = conn.cursor()
                
                # Check for corruption
                cursor.execute("PRAGMA integrity_check")
                result = cursor.fetchone()
                if result[0] != "ok":
                    issues.append(f"Database integrity issue: {result[0]}")
                
                # Check table sizes
                cursor.execute("""
                    SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'
                """)
                tables = cursor.fetchall()
                
                for table in tables:
                    cursor.execute(f"SELECT COUNT(*) FROM {table[0]}")
                    count = cursor.fetchone()[0]
                    if count > 10000:  # Large table
                        issues.append(f"Large table detected: {table[0]} has {count} rows")
                
                conn.close()
                
            except Exception as e:
                issues.append(f"Database check failed: {e}")
        
        # Check configuration
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                
                # Check for required tokens
                discord_token = config.get('discord', {}).get('token', '')
                if not discord_token or discord_token == 'YOUR_BOT_TOKEN_HERE':
                    issues.append("Discord bot token not configured")
                
                # Check for configured voice channels
                voice_channels = sum(1 for p in config.get('youtube', {}).get('playlist_configs', [])
                                   if p.get('voice_channel_id', '') and p.get('voice_channel_id', '') != 'YOUR_VOICE_CHANNEL_ID')
                if voice_channels == 0:
                    issues.append("No voice channels configured")
                
            except Exception as e:
                issues.append(f"Configuration check failed: {e}")
        
        # Report results
        if issues:
            self.log("Health check found issues:")
            for issue in issues:
                self.log(f"  ⚠️  {issue}", "WARNING")
            return False
        else:
            self.log("Health check passed - no issues found")
            return True
    
    def analyze_performance(self):
        """Analyze performance and suggest optimizations"""
        self.log("Analyzing performance...")
        
        suggestions = []
        
        # Database analysis
        if os.path.exists(self.db_file):
            try:
                conn = sqlite3.connect(self.db_file)
                cursor = conn.cursor()
                
                # Check for slow queries
                cursor.execute("""
                    SELECT name FROM sqlite_master WHERE type='table'
                """)
                tables = cursor.fetchall()
                
                for table in tables:
                    table_name = table[0]
                    
                    # Check for missing indexes
                    cursor.execute(f"PRAGMA index_list({table_name})")
                    indexes = cursor.fetchall()
                    
                    if table_name == 'user_submissions' and len(indexes) < 3:
                        suggestions.append("Consider adding more indexes to user_submissions table")
                    
                    # Check table size
                    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                    count = cursor.fetchone()[0]
                    
                    if count > 5000:
                        suggestions.append(f"Large table {table_name} ({count} rows) - consider partitioning")
                
                conn.close()
                
            except Exception as e:
                suggestions.append(f"Database analysis failed: {e}")
        
        # Check log files
        log_files = ["discord_streamer.log"]
        for log_file in log_files:
            if os.path.exists(log_file):
                size_mb = os.path.getsize(log_file) / 1024 / 1024
                if size_mb > 50:
                    suggestions.append(f"Large log file detected: {log_file} ({size_mb:.1f}MB)")
        
        # Memory usage
        import psutil
        memory = psutil.virtual_memory()
        if memory.percent > 70:
            suggestions.append("High memory usage detected - consider optimizing caching")
        
        # Report suggestions
        if suggestions:
            self.log("Performance optimization suggestions:")
            for suggestion in suggestions:
                self.log(f"  💡 {suggestion}")
        else:
            self.log("No performance issues detected")
        
        return len(suggestions) == 0
    
    def generate_maintenance_report(self):
        """Generate comprehensive maintenance report"""
        self.log("Generating maintenance report...")
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'system_info': {
                'python_version': sys.version,
                'platform': sys.platform,
                'disk_usage': shutil.disk_usage('.')._asdict(),
                'memory_usage': psutil.virtual_memory()._asdict(),
                'cpu_usage': psutil.cpu_percent()
            }
        }
        
        # Database stats
        if os.path.exists(self.db_file):
            try:
                conn = sqlite3.connect(self.db_file)
                cursor = conn.cursor()
                
                # Table stats
                cursor.execute("""
                    SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'
                """)
                tables = cursor.fetchall()
                
                table_stats = {}
                for table in tables:
                    table_name = table[0]
                    cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                    count = cursor.fetchone()[0]
                    
                    cursor.execute(f"PRAGMA table_info({table_name})")
                    columns = cursor.fetchall()
                    
                    table_stats[table_name] = {
                        'row_count': count,
                        'columns': len(columns)
                    }
                
                report['database'] = {
                    'file_size_mb': os.path.getsize(self.db_file) / 1024 / 1024,
                    'tables': table_stats
                }
                
                conn.close()
                
            except Exception as e:
                report['database'] = {'error': str(e)}
        
        # Backup info
        backup_files = list(Path(self.backup_dir).glob("*.zip"))
        report['backups'] = {
            'count': len(backup_files),
            'latest': max(backup_files, key=os.path.getctime).name if backup_files else None,
            'total_size_mb': sum(f.stat().st_size for f in backup_files) / 1024 / 1024
        }
        
        # Save report
        report_file = f"maintenance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        self.log(f"Maintenance report saved: {report_file}")
        return report_file
    
    def schedule_maintenance(self, frequency_days=7):
        """Schedule automatic maintenance"""
        self.log(f"Scheduling maintenance every {frequency_days} days")
        
        # Create maintenance script
        script_content = f"""#!/usr/bin/env python3
# Scheduled maintenance script
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from enhanced_maintenance import MaintenanceManager

def run_scheduled_maintenance():
    manager = MaintenanceManager()
    
    # Run maintenance tasks
    manager.log("Starting scheduled maintenance")
    
    # Create backup
    manager.create_backup()
    
    # Optimize database
    manager.optimize_database()
    
    # Clean old data
    manager.clean_old_data()
    
    # Run health check
    manager.run_health_check()
    
    # Generate report
    manager.generate_maintenance_report()
    
    manager.log("Scheduled maintenance completed")

if __name__ == "__main__":
    run_scheduled_maintenance()
"""
        
        script_file = "scheduled_maintenance.py"
        with open(script_file, 'w') as f:
            f.write(script_content)
        
        # Create cron job suggestion
        cron_command = f"0 2 * * * cd {os.getcwd()} && python {script_file}"
        
        print(f"\n📅 To schedule automatic maintenance:")
        print(f"1. Add to crontab: crontab -e")
        print(f"2. Add this line: {cron_command}")
        print(f"3. Or use Task Scheduler on Windows")
        
        return script_file
    
    def run_full_maintenance(self):
        """Run complete maintenance routine"""
        self.log("Starting full maintenance routine")
        
        print("\n🛠️  ENHANCED MAINTENANCE ROUTINE")
        print("=" * 40)
        
        # Create backup first
        print("\n📦 Creating backup...")
        backup_path = self.create_backup()
        if not backup_path:
            print("❌ Backup failed - aborting maintenance")
            return False
        
        # Optimize database
        print("\n🗃️  Optimizing database...")
        if not self.optimize_database():
            print("❌ Database optimization failed")
        
        # Clean old data
        print("\n🧹 Cleaning old data...")
        if not self.clean_old_data():
            print("❌ Data cleanup failed")
        
        # Update dependencies
        print("\n📦 Checking dependencies...")
        if not self.update_dependencies():
            print("❌ Dependency check failed")
        
        # Health check
        print("\n🔍 Running health check...")
        if not self.run_health_check():
            print("❌ Health check failed")
        
        # Performance analysis
        print("\n⚡ Analyzing performance...")
        if not self.analyze_performance():
            print("❌ Performance analysis found issues")
        
        # Generate report
        print("\n📊 Generating report...")
        report_file = self.generate_maintenance_report()
        
        # Schedule maintenance
        print("\n📅 Setting up scheduled maintenance...")
        script_file = self.schedule_maintenance()
        
        print("\n🎉 Full maintenance completed!")
        print(f"📄 Report: {report_file}")
        print(f"🔄 Scheduled script: {script_file}")
        
        return True

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Enhanced Discord Bot Maintenance Manager v2.0')
    parser.add_argument('--backup', action='store_true', help='Create backup')
    parser.add_argument('--restore', type=str, help='Restore from backup file')
    parser.add_argument('--optimize', action='store_true', help='Optimize database')
    parser.add_argument('--clean', type=int, metavar='DAYS', help='Clean data older than DAYS')
    parser.add_argument('--update-deps', action='store_true', help='Update dependencies')
    parser.add_argument('--health', action='store_true', help='Run health check')
    parser.add_argument('--analyze', action='store_true', help='Analyze performance')
    parser.add_argument('--report', action='store_true', help='Generate maintenance report')
    parser.add_argument('--schedule', type=int, metavar='DAYS', help='Schedule maintenance every DAYS')
    parser.add_argument('--full', action='store_true', help='Run full maintenance routine')
    
    args = parser.parse_args()
    
    manager = MaintenanceManager()
    
    # Handle different maintenance actions
    if args.full:
        manager.run_full_maintenance()
    elif args.backup:
        backup_path = manager.create_backup()
        print(f"Backup created: {backup_path}")
    elif args.restore:
        success = manager.restore_backup(args.restore)
        print(f"Restore {'successful' if success else 'failed'}")
    elif args.optimize:
        success = manager.optimize_database()
        print(f"Database optimization {'successful' if success else 'failed'}")
    elif args.clean:
        success = manager.clean_old_data(args.clean)
        print(f"Data cleanup {'successful' if success else 'failed'}")
    elif args.update_deps:
        success = manager.update_dependencies()
        print(f"Dependency update {'successful' if success else 'failed'}")
    elif args.health:
        success = manager.run_health_check()
        print(f"Health check {'passed' if success else 'failed'}")
    elif args.analyze:
        success = manager.analyze_performance()
        print(f"Performance analysis {'completed' if success else 'found issues'}")
    elif args.report:
        report_file = manager.generate_maintenance_report()
        print(f"Maintenance report generated: {report_file}")
    elif args.schedule:
        script_file = manager.schedule_maintenance(args.schedule)
        print(f"Scheduled maintenance script created: {script_file}")
    else:
        # Interactive mode
        print("\n🛠️  Enhanced Maintenance Manager")
        print("Choose an option:")
        print("1. Create backup")
        print("2. Restore from backup")
        print("3. Optimize database")
        print("4. Clean old data")
        print("5. Update dependencies")
        print("6. Run health check")
        print("7. Analyze performance")
        print("8. Generate report")
        print("9. Schedule maintenance")
        print("10. Run full maintenance")
        print("0. Exit")
        
        try:
            choice = input("\nEnter choice (0-10): ").strip()
            
            if choice == '1':
                manager.create_backup()
            elif choice == '2':
                backup_file = input("Enter backup file path: ").strip()
                manager.restore_backup(backup_file)
            elif choice == '3':
                manager.optimize_database()
            elif choice == '4':
                days = int(input("Enter days threshold (default 30): ") or "30")
                manager.clean_old_data(days)
            elif choice == '5':
                manager.update_dependencies()
            elif choice == '6':
                manager.run_health_check()
            elif choice == '7':
                manager.analyze_performance()
            elif choice == '8':
                manager.generate_maintenance_report()
            elif choice == '9':
                days = int(input("Enter frequency in days (default 7): ") or "7")
                manager.schedule_maintenance(days)
            elif choice == '10':
                manager.run_full_maintenance()
            elif choice == '0':
                print("Goodbye!")
            else:
                print("Invalid choice")
                
        except KeyboardInterrupt:
            print("\nMaintenance cancelled")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    # Import psutil for maintenance functions
    try:
        import psutil
    except ImportError:
        print("Warning: psutil not available. Some features may not work.")
        print("Install with: pip install psutil")
    
    main()
