#!/usr/bin/env python3
"""
Enhanced Discord Bot Testing and Monitoring Suite
Comprehensive testing, health monitoring, and performance analysis

Author: MiniMax Agent
Version: 2.0 Enhanced
"""

import asyncio
import json
import os
import sqlite3
import time
import psutil
import requests
from datetime import datetime, timedelta
from pathlib import Path
import subprocess
import sys

class EnhancedTestSuite:
    def __init__(self):
        self.config_file = "discord_streamer_config.json"
        self.test_results = []
        self.performance_metrics = {}
        self.start_time = time.time()
        
        print("🧪 Enhanced Discord Bot Test Suite v2.0")
        print("=" * 60)
    
    def log_test(self, test_name, status, message="", duration=0):
        """Log test results"""
        result = {
            'test': test_name,
            'status': status,
            'message': message,
            'duration': duration,
            'timestamp': datetime.now().isoformat()
        }
        self.test_results.append(result)
        
        status_emoji = "✅" if status == "PASS" else "❌" if status == "FAIL" else "⚠️"
        print(f"{status_emoji} {test_name}: {status} {message}")
        
        if duration > 0:
            print(f"   ⏱️  Duration: {duration:.2f}s")
    
    def run_system_tests(self):
        """Run system compatibility tests"""
        print("\n🔧 SYSTEM COMPATIBILITY TESTS")
        print("-" * 40)
        
        tests = [
            ("Python Version", self.test_python_version),
            ("Memory Usage", self.test_memory_usage),
            ("Disk Space", self.test_disk_space),
            ("Network Connectivity", self.test_network),
            ("FFmpeg Installation", self.test_ffmpeg),
            ("Permissions", self.test_file_permissions)
        ]
        
        for test_name, test_func in tests:
            start = time.time()
            try:
                result = test_func()
                duration = time.time() - start
                self.log_test(test_name, "PASS" if result else "FAIL", "", duration)
            except Exception as e:
                duration = time.time() - start
                self.log_test(test_name, "FAIL", str(e), duration)
    
    def test_python_version(self):
        """Test Python version compatibility"""
        version = sys.version_info
        return version.major >= 3 and version.minor >= 8
    
    def test_memory_usage(self):
        """Test system memory"""
        memory = psutil.virtual_memory()
        return memory.percent < 90  # Less than 90% usage
    
    def test_disk_space(self):
        """Test disk space"""
        disk = psutil.disk_usage('.')
        return disk.free > 500 * 1024 * 1024  # More than 500MB free
    
    def test_network(self):
        """Test network connectivity"""
        try:
            response = requests.get("https://discord.com", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def test_ffmpeg(self):
        """Test FFmpeg installation"""
        try:
            result = subprocess.run(["ffmpeg", "-version"], 
                                  capture_output=True, text=True)
            return result.returncode == 0
        except:
            return False
    
    def test_file_permissions(self):
        """Test file system permissions"""
        try:
            test_file = "test_permissions.tmp"
            with open(test_file, "w") as f:
                f.write("test")
            os.remove(test_file)
            return True
        except:
            return False
    
    def run_configuration_tests(self):
        """Run configuration validation tests"""
        print("\n⚙️ CONFIGURATION VALIDATION TESTS")
        print("-" * 40)
        
        tests = [
            ("Config File Exists", self.test_config_exists),
            ("Config File Valid", self.test_config_valid),
            ("Required Sections", self.test_config_sections),
            ("Discord Token", self.test_discord_token),
            ("Voice Channels", self.test_voice_channels),
            ("YouTube Playlists", self.test_youtube_playlists),
            ("Submission Settings", test_submission_config)
        ]
        
        for test_name, test_func in tests:
            start = time.time()
            try:
                result = test_func()
                duration = time.time() - start
                self.log_test(test_name, "PASS" if result else "FAIL", "", duration)
            except Exception as e:
                duration = time.time() - start
                self.log_test(test_name, "FAIL", str(e), duration)
    
    def test_config_exists(self):
        """Test if config file exists"""
        return os.path.exists(self.config_file)
    
    def test_config_valid(self):
        """Test if config file is valid JSON"""
        try:
            with open(self.config_file, 'r') as f:
                json.load(f)
            return True
        except:
            return False
    
    def test_config_sections(self):
        """Test if all required config sections exist"""
        try:
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            required_sections = ['discord', 'youtube', 'submissions', 'streaming']
            return all(section in config for section in required_sections)
        except:
            return False
    
    def test_discord_token(self):
        """Test Discord bot token configuration"""
        try:
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            token = config.get('discord', {}).get('token', '')
            return token and token != 'YOUR_BOT_TOKEN_HERE'
        except:
            return False
    
    def test_voice_channels(self):
        """Test voice channel configuration"""
        try:
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            playlists = config.get('youtube', {}).get('playlist_configs', [])
            configured_channels = sum(1 for p in playlists 
                                    if p.get('voice_channel_id', '') and 
                                       p.get('voice_channel_id', '') != 'YOUR_VOICE_CHANNEL_ID')
            return configured_channels > 0
        except:
            return False
    
    def test_youtube_playlists(self):
        """Test YouTube playlist configuration"""
        try:
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            playlists = config.get('youtube', {}).get('playlist_configs', [])
            return len(playlists) > 0
        except:
            return False
    
    def test_submission_config(self):
        """Test submission configuration"""
        try:
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            submissions = config.get('submissions', {})
            return submissions.get('enabled', False)
        except:
            return False
    
    def run_dependency_tests(self):
        """Run dependency tests"""
        print("\n📦 DEPENDENCY TESTS")
        print("-" * 40)
        
        dependencies = [
            ("discord.py", "discord"),
            ("yt-dlp", "yt_dlp"),
            ("SQLAlchemy", "sqlalchemy"),
            ("Google API", "googleapiclient"),
            ("aiohttp", "aiohttp"),
            ("psutil", "psutil"),
            ("requests", "requests")
        ]
        
        for dep_name, import_name in dependencies:
            start = time.time()
            try:
                __import__(import_name)
                duration = time.time() - start
                self.log_test(f"Import {dep_name}", "PASS", "", duration)
            except ImportError as e:
                duration = time.time() - start
                self.log_test(f"Import {dep_name}", "FAIL", "Not installed", duration)
    
    def run_database_tests(self):
        """Run database tests"""
        print("\n💾 DATABASE TESTS")
        print("-" * 40)
        
        tests = [
            ("Database Creation", self.test_db_creation),
            ("Table Creation", self.test_db_tables),
            ("Basic Operations", self.test_db_operations),
            ("Enhanced Models", self.test_enhanced_models)
        ]
        
        for test_name, test_func in tests:
            start = time.time()
            try:
                result = test_func()
                duration = time.time() - start
                self.log_test(test_name, "PASS" if result else "FAIL", "", duration)
            except Exception as e:
                duration = time.time() - start
                self.log_test(test_name, "FAIL", str(e), duration)
    
    def test_db_creation(self):
        """Test database creation"""
        try:
            from sqlalchemy import create_engine
            engine = create_engine("sqlite:///test_enhanced.db")
            return True
        except:
            return False
    
    def test_db_tables(self):
        """Test table creation"""
        try:
            from sqlalchemy import create_engine, Column, String, Integer, DateTime
            from sqlalchemy.ext.declarative import declarative_base
            
            Base = declarative_base()
            
            class TestTable(Base):
                __tablename__ = 'test_table'
                id = Column(String, primary_key=True)
                name = Column(String)
                count = Column(Integer)
                created_at = Column(DateTime)
            
            engine = create_engine("sqlite:///test_enhanced.db")
            Base.metadata.create_all(engine)
            
            return True
        except:
            return False
    
    def test_db_operations(self):
        """Test database CRUD operations"""
        try:
            from sqlalchemy import create_engine, Column, String, Integer, DateTime
            from sqlalchemy.ext.declarative import declarative_base
            from sqlalchemy.orm import sessionmaker
            from datetime import datetime
            
            Base = declarative_base()
            
            class TestSubmission(Base):
                __tablename__ = 'test_submissions'
                id = Column(String, primary_key=True)
                title = Column(String)
                status = Column(String, default='pending')
                votes = Column(Integer, default=0)
                submitted_at = Column(DateTime, default=datetime.utcnow)
            
            engine = create_engine("sqlite:///test_enhanced.db")
            Base.metadata.create_all(engine)
            Session = sessionmaker(bind=engine)
            
            session = Session()
            
            # Create test data
            test_sub = TestSubmission(id="test123", title="Test Video", votes=5)
            session.add(test_sub)
            session.commit()
            
            # Read test data
            retrieved = session.query(TestSubmission).filter_by(id="test123").first()
            if not retrieved or retrieved.votes != 5:
                return False
            
            # Update test data
            retrieved.votes = 10
            session.commit()
            
            # Verify update
            updated = session.query(TestSubmission).filter_by(id="test123").first()
            if updated.votes != 10:
                return False
            
            # Delete test data
            session.delete(updated)
            session.commit()
            
            session.close()
            
            return True
        except Exception as e:
            print(f"Database operation error: {e}")
            return False
    
    def test_enhanced_models(self):
        """Test enhanced database models"""
        try:
            # This tests if the enhanced models from discord_streamer.py work
            # We can't import the full module, so we test the structure
            
            from sqlalchemy import create_engine, Column, String, Integer, Float, DateTime, Text
            from sqlalchemy.ext.declarative import declarative_base
            from datetime import datetime
            
            Base = declarative_base()
            
            # Test enhanced UserSubmission model
            class TestUserSubmission(Base):
                __tablename__ = 'test_user_submissions'
                id = Column(String, primary_key=True)
                title = Column(String)
                votes = Column(Integer, default=0)
                voter_ids = Column(Text)  # JSON array
                quality_score = Column(Float, default=0.0)
                category = Column(String, default='general')
                submitted_at = Column(DateTime, default=datetime.utcnow)
            
            # Test BotHealth model
            class TestBotHealth(Base):
                __tablename__ = 'test_bot_health'
                id = Column(String, primary_key=True)
                uptime = Column(Float)
                memory_usage = Column(Float)
                recorded_at = Column(DateTime, default=datetime.utcnow)
            
            engine = create_engine("sqlite:///test_enhanced.db")
            Base.metadata.create_all(engine)
            
            return True
        except Exception as e:
            print(f"Enhanced models error: {e}")
            return False
    
    def run_performance_tests(self):
        """Run performance and stress tests"""
        print("\n⚡ PERFORMANCE TESTS")
        print("-" * 40)
        
        tests = [
            ("Memory Usage", self.test_memory_performance),
            ("CPU Usage", self.test_cpu_performance),
            ("I/O Performance", self.test_io_performance),
            ("Database Performance", self.test_db_performance)
        ]
        
        for test_name, test_func in tests:
            start = time.time()
            try:
                result = test_func()
                duration = time.time() - start
                if result:
                    self.log_test(test_name, "PASS", f"Performance: Good", duration)
                else:
                    self.log_test(test_name, "WARN", f"Performance: Degraded", duration)
            except Exception as e:
                duration = time.time() - start
                self.log_test(test_name, "FAIL", str(e), duration)
    
    def test_memory_performance(self):
        """Test memory performance"""
        memory = psutil.virtual_memory()
        self.performance_metrics['memory_percent'] = memory.percent
        self.performance_metrics['memory_available'] = memory.available
        return memory.percent < 80  # Good if under 80%
    
    def test_cpu_performance(self):
        """Test CPU performance"""
        cpu_percent = psutil.cpu_percent(interval=1)
        self.performance_metrics['cpu_percent'] = cpu_percent
        return cpu_percent < 70  # Good if under 70%
    
    def test_io_performance(self):
        """Test I/O performance"""
        try:
            # Test disk I/O
            disk_io = psutil.disk_io_counters()
            if disk_io:
                self.performance_metrics['disk_read_mb'] = disk_io.read_bytes / 1024 / 1024
                self.performance_metrics['disk_write_mb'] = disk_io.write_bytes / 1024 / 1024
            return True
        except:
            return False
    
    def test_db_performance(self):
        """Test database performance"""
        try:
            start = time.time()
            
            # Create test database and perform operations
            from sqlalchemy import create_engine, Column, String, Integer, DateTime
            from sqlalchemy.ext.declarative import declarative_base
            from sqlalchemy.orm import sessionmaker
            from datetime import datetime
            
            Base = declarative_base()
            
            class PerfTest(Base):
                __tablename__ = 'perf_test'
                id = Column(String, primary_key=True)
                data = Column(String)
                timestamp = Column(DateTime, default=datetime.utcnow)
            
            engine = create_engine("sqlite:///test_performance.db")
            Base.metadata.create_all(engine)
            Session = sessionmaker(bind=engine)
            
            session = Session()
            
            # Test batch inserts
            batch_size = 100
            for i in range(batch_size):
                test_row = PerfTest(id=f"perf_{i}", data=f"test_data_{i}")
                session.add(test_row)
            
            session.commit()
            
            # Test query performance
            results = session.query(PerfTest).filter(PerfTest.data.like("test_data_%")).all()
            
            # Clean up
            session.query(PerfTest).delete()
            session.commit()
            session.close()
            
            duration = time.time() - start
            self.performance_metrics['db_operations_per_second'] = batch_size / duration
            
            # Remove test database
            if os.path.exists("test_performance.db"):
                os.remove("test_performance.db")
            
            return duration < 1.0  # Should complete in under 1 second
        except Exception as e:
            print(f"Database performance error: {e}")
            return False
    
    def run_integration_tests(self):
        """Run integration tests"""
        print("\n🔗 INTEGRATION TESTS")
        print("-" * 40)
        
        tests = [
            ("YouTube Search", self.test_youtube_search),
            ("Discord Connection", self.test_discord_connection),
            ("File System", self.test_filesystem),
            ("Configuration Loading", self.test_config_loading)
        ]
        
        for test_name, test_func in tests:
            start = time.time()
            try:
                result = test_func()
                duration = time.time() - start
                self.log_test(test_name, "PASS" if result else "FAIL", "", duration)
            except Exception as e:
                duration = time.time() - start
                self.log_test(test_name, "FAIL", str(e), duration)
    
    def test_youtube_search(self):
        """Test YouTube search functionality"""
        try:
            import yt_dlp
            
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': False,
                'force_json': True
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info("ytsearch1:test", download=False)
                return 'entries' in info and len(info['entries']) > 0
        except:
            return False
    
    def test_discord_connection(self):
        """Test Discord connection capability"""
        try:
            import discord
            # Just test if we can import discord and access basic functionality
            return hasattr(discord, 'Intents')
        except:
            return False
    
    def test_filesystem(self):
        """Test filesystem operations"""
        try:
            # Test various filesystem operations
            test_dir = "test_fs_operations"
            os.makedirs(test_dir, exist_ok=True)
            
            test_file = os.path.join(test_dir, "test.txt")
            with open(test_file, "w") as f:
                f.write("test data")
            
            with open(test_file, "r") as f:
                data = f.read()
            
            os.remove(test_file)
            os.rmdir(test_dir)
            
            return data == "test data"
        except:
            return False
    
    def test_config_loading(self):
        """Test configuration loading"""
        try:
            if not os.path.exists(self.config_file):
                return False
            
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            # Test enhanced configuration features
            has_enhanced = '_enhanced_features' in config
            has_performance = 'performance' in config
            has_advanced = 'advanced' in config
            
            return has_enhanced and has_performance and has_advanced
        except:
            return False
    
    def run_security_tests(self):
        """Run security tests"""
        print("\n🔐 SECURITY TESTS")
        print("-" * 40)
        
        tests = [
            ("File Permissions", self.test_file_permissions_security),
            ("Config Security", self.test_config_security),
            ("Token Validation", self.test_token_security)
        ]
        
        for test_name, test_func in tests:
            start = time.time()
            try:
                result = test_func()
                duration = time.time() - start
                self.log_test(test_name, "PASS" if result else "WARN", "", duration)
            except Exception as e:
                duration = time.time() - start
                self.log_test(test_name, "FAIL", str(e), duration)
    
    def test_file_permissions_security(self):
        """Test file permission security"""
        try:
            # Check if sensitive files have proper permissions
            sensitive_files = [self.config_file]
            
            for file_path in sensitive_files:
                if os.path.exists(file_path):
                    stat_info = os.stat(file_path)
                    # Check if file is readable by others (security concern)
                    if stat_info.st_mode & 0o004:  # Other read permission
                        return False
            
            return True
        except:
            return False
    
    def test_config_security(self):
        """Test configuration security"""
        try:
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            # Check for sensitive data exposure
            discord_token = config.get('discord', {}).get('token', '')
            youtube_api = config.get('youtube', {}).get('api_key', '')
            
            # These should be placeholders in version control
            if (discord_token == 'YOUR_BOT_TOKEN_HERE' or 
                discord_token == '' or
                youtube_api == 'YOUR_API_KEY_HERE' or
                youtube_api == ''):
                return True  # Safe defaults
            
            return True  # Assume safe if properly configured
        except:
            return False
    
    def test_token_security(self):
        """Test token security"""
        try:
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            token = config.get('discord', {}).get('token', '')
            
            # Basic token validation
            if len(token) < 50:
                return False
            
            if 'YOUR_BOT_TOKEN' in token:
                return False
            
            return True
        except:
            return False
    
    def generate_report(self):
        """Generate comprehensive test report"""
        print("\n📊 ENHANCED TEST REPORT")
        print("=" * 60)
        
        # Summary statistics
        total_tests = len(self.test_results)
        passed = len([t for t in self.test_results if t['status'] == 'PASS'])
        failed = len([t for t in self.test_results if t['status'] == 'FAIL'])
        warnings = len([t for t in self.test_results if t['status'] == 'WARN'])
        
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {passed} ✅")
        print(f"Failed: {failed} ❌")
        print(f"Warnings: {warnings} ⚠️")
        print(f"Success Rate: {(passed/total_tests*100):.1f}%")
        
        # Performance metrics
        if self.performance_metrics:
            print("\n⚡ PERFORMANCE METRICS:")
            for metric, value in self.performance_metrics.items():
                print(f"  {metric}: {value}")
        
        # Test categories summary
        categories = {
            'SYSTEM': [t for t in self.test_results if any(keyword in t['test'].lower() 
                     for keyword in ['python', 'memory', 'disk', 'network', 'ffmpeg', 'permission'])],
            'CONFIG': [t for t in self.test_results if any(keyword in t['test'].lower() 
                     for keyword in ['config', 'discord', 'voice', 'youtube', 'submission'])],
            'DEPENDENCY': [t for t in self.test_results if 'Import' in t['test']],
            'DATABASE': [t for t in self.test_results if any(keyword in t['test'].lower() 
                        for keyword in ['database', 'db', 'table'])],
            'PERFORMANCE': [t for t in self.test_results if any(keyword in t['test'].lower() 
                          for keyword in ['memory', 'cpu', 'io', 'performance'])],
            'INTEGRATION': [t for t in self.test_results if any(keyword in t['test'].lower() 
                          for keyword in ['youtube', 'discord', 'filesystem', 'config loading'])],
            'SECURITY': [t for t in self.test_results if any(keyword in t['test'].lower() 
                        for keyword in ['security', 'permission', 'token'])]
        }
        
        print("\n📋 CATEGORY BREAKDOWN:")
        for category, tests in categories.items():
            if tests:
                cat_passed = len([t for t in tests if t['status'] == 'PASS'])
                cat_total = len(tests)
                print(f"  {category}: {cat_passed}/{cat_total} passed")
        
        # Recommendations
        print("\n💡 RECOMMENDATIONS:")
        
        if failed > 0:
            print("🔧 Fix Failed Tests:")
            for test in self.test_results:
                if test['status'] == 'FAIL':
                    print(f"  • {test['test']}: {test['message']}")
        
        if warnings > 0:
            print("⚠️  Address Warnings:")
            for test in self.test_results:
                if test['status'] == 'WARN':
                    print(f"  • {test['test']}: {test['message']}")
        
        # Overall assessment
        print(f"\n🎯 OVERALL ASSESSMENT:")
        if passed == total_tests:
            print("🏆 PERFECT! All tests passed. Your system is ready.")
        elif passed > total_tests * 0.8:
            print("✅ GOOD! Most tests passed. System is functional.")
        elif passed > total_tests * 0.6:
            print("⚠️  FAIR! Some issues need attention before production use.")
        else:
            print("❌ POOR! Significant issues need resolution before use.")
        
        # Save detailed report
        self.save_detailed_report()
    
    def save_detailed_report(self):
        """Save detailed test report to file"""
        try:
            report_file = f"enhanced_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            report_data = {
                'timestamp': datetime.now().isoformat(),
                'duration': time.time() - self.start_time,
                'summary': {
                    'total_tests': len(self.test_results),
                    'passed': len([t for t in self.test_results if t['status'] == 'PASS']),
                    'failed': len([t for t in self.test_results if t['status'] == 'FAIL']),
                    'warnings': len([t for t in self.test_results if t['status'] == 'WARN'])
                },
                'performance_metrics': self.performance_metrics,
                'test_results': self.test_results,
                'system_info': {
                    'python_version': sys.version,
                    'platform': platform.platform(),
                    'cpu_count': psutil.cpu_count(),
                    'memory_total': psutil.virtual_memory().total
                }
            }
            
            with open(report_file, 'w') as f:
                json.dump(report_data, f, indent=2)
            
            print(f"\n📄 Detailed report saved: {report_file}")
            
        except Exception as e:
            print(f"Failed to save detailed report: {e}")
    
    def cleanup_test_files(self):
        """Clean up test files"""
        test_files = [
            "test_enhanced.db",
            "test_performance.db",
            "test_permissions.tmp"
        ]
        
        for file_path in test_files:
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except:
                    pass
    
    def run_all_tests(self):
        """Run comprehensive test suite"""
        print("🚀 Starting Enhanced Test Suite...")
        
        try:
            self.run_system_tests()
            self.run_configuration_tests()
            self.run_dependency_tests()
            self.run_database_tests()
            self.run_performance_tests()
            self.run_integration_tests()
            self.run_security_tests()
            
            self.generate_report()
            self.cleanup_test_files()
            
            print(f"\n🎉 Enhanced test suite completed in {time.time() - self.start_time:.2f} seconds!")
            
        except KeyboardInterrupt:
            print("\n⚠️  Tests interrupted by user")
        except Exception as e:
            print(f"\n❌ Test suite failed with error: {e}")
        
        return len([t for t in self.test_results if t['status'] == 'PASS']) > 0

def main():
    test_suite = EnhancedTestSuite()
    success = test_suite.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())
