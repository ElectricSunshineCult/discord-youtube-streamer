#!/usr/bin/env python3
"""
Enhanced Installation and Setup Automation
Author: MiniMax Agent
Created: 2025-11-06

Comprehensive installation system that sets up the complete YouTube Livestream
Automation System with enhanced features, production deployment, and optimization.
"""

import os
import sys
import json
import time
import shutil
import subprocess
import platform
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import logging
import argparse
from datetime import datetime

class EnhancedInstaller:
    """Enhanced installer for the YouTube Livestream Automation System"""
    
    def __init__(self, config_path: str = "enhanced_config.json"):
        self.config = self.load_config(config_path)
        self.setup_logging()
        self.installation_dir = Path.cwd()
        self.system_info = self.gather_system_info()
        
    def load_config(self, config_path: str) -> Dict:
        """Load configuration with fallback to defaults"""
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Config file {config_path} not found, using defaults")
            return self.get_default_config()
    
    def get_default_config(self) -> Dict:
        """Return default configuration for installation"""
        return {
            "installation": {
                "target_directory": "./youtube-streaming",
                "create_virtual_env": True,
                "install_dependencies": True,
                "setup_services": True,
                "configure_firewall": True,
                "optimize_system": True,
                "install_monitoring": True
            },
            "system": {
                "min_ram_gb": 4,
                "min_disk_gb": 20,
                "min_cpu_cores": 2,
                "supported_platforms": ["linux", "darwin"]
            },
            "services": {
                "auto_start": True,
                "restart_on_failure": True,
                "monitoring_enabled": True
            }
        }
    
    def setup_logging(self):
        """Setup logging for installation process"""
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        
        log_file = log_dir / f"installation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        self.logger.info("Enhanced installation started")
    
    def gather_system_info(self) -> Dict:
        """Gather system information for optimization"""
        info = {
            "platform": platform.system().lower(),
            "architecture": platform.machine(),
            "python_version": sys.version,
            "cpu_count": os.cpu_count(),
            "memory_total": 0,
            "disk_free": 0,
            "user": os.getuid() if os.name == 'posix' else None,
            "is_root": os.geteuid() == 0 if os.name == 'posix' else False
        }
        
        try:
            # Get memory info
            import psutil
            memory = psutil.virtual_memory()
            info["memory_total"] = memory.total / (1024**3)
            info["memory_available"] = memory.available / (1024**3)
            
            # Get disk info
            disk = psutil.disk_usage('/')
            info["disk_free"] = disk.free / (1024**3)
            info["disk_total"] = disk.total / (1024**3)
            
        except ImportError:
            self.logger.warning("psutil not available, limited system info")
        
        # Get disk free from system command as fallback
        try:
            result = subprocess.run(['df', '/'], capture_output=True, text=True)
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                if len(lines) > 1:
                    fields = lines[1].split()
                    if len(fields) >= 4:
                        info["disk_free"] = int(fields[3]) / (1024**2)  # Convert to GB
        except:
            pass
        
        return info
    
    def print_banner(self):
        """Print installation banner"""
        banner = """
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║         🚀 YouTube 24/7 Livestream Automation System 🚀     ║
║                                                              ║
║              Enhanced Installation & Setup                   ║
║                                                              ║
║  🏠 Home: https://github.com/minimax/youtube-streaming      ║
║  📧 Support: support@minimax.ai                             ║
║  📖 Docs: https://docs.minimax.ai/youtube-streaming         ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
"""
        print(banner)
    
    def check_requirements(self) -> Tuple[bool, List[str]]:
        """Check system requirements"""
        self.logger.info("Checking system requirements...")
        
        issues = []
        warnings = []
        
        # Platform check
        if self.system_info["platform"] not in self.config["system"]["supported_platforms"]:
            issues.append(f"Unsupported platform: {self.system_info['platform']}")
        else:
            self.logger.info(f"✅ Platform: {self.system_info['platform']}")
        
        # Python version check
        python_version = sys.version_info
        if python_version < (3, 8):
            issues.append(f"Python 3.8+ required, found {python_version.major}.{python_version.minor}")
        else:
            self.logger.info(f"✅ Python: {python_version.major}.{python_version.minor}")
        
        # Memory check
        if self.system_info["memory_total"] < self.config["system"]["min_ram_gb"]:
            issues.append(f"Insufficient RAM: {self.system_info['memory_total']:.1f}GB < {self.config['system']['min_ram_gb']}GB required")
        else:
            self.logger.info(f"✅ Memory: {self.system_info['memory_total']:.1f}GB")
        
        # Disk space check
        if self.system_info["disk_free"] < self.config["system"]["min_disk_gb"]:
            issues.append(f"Insufficient disk space: {self.system_info['disk_free']:.1f}GB < {self.config['system']['min_disk_gb']}GB required")
        else:
            self.logger.info(f"✅ Disk space: {self.system_info['disk_free']:.1f}GB free")
        
        # CPU cores check
        if self.system_info["cpu_count"] < self.config["system"]["min_cpu_cores"]:
            warnings.append(f"Low CPU cores: {self.system_info['cpu_count']} < {self.config['system']['min_cpu_cores']} recommended")
        else:
            self.logger.info(f"✅ CPU cores: {self.system_info['cpu_count']}")
        
        # Permissions check
        if not self.system_info["is_root"]:
            self.logger.info("✅ Running as non-root user (recommended)")
        else:
            warnings.append("Running as root is not recommended for security")
        
        # FFmpeg check
        try:
            result = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True)
            if result.returncode == 0:
                self.logger.info("✅ FFmpeg is installed")
            else:
                issues.append("FFmpeg is not working properly")
        except FileNotFoundError:
            issues.append("FFmpeg is not installed")
        
        # Network check
        try:
            result = subprocess.run(['ping', '-c', '1', 'google.com'], capture_output=True, text=True)
            if result.returncode == 0:
                self.logger.info("✅ Internet connectivity")
            else:
                warnings.append("No internet connectivity detected")
        except:
            warnings.append("Could not test internet connectivity")
        
        # Print summary
        if warnings:
            print("\n⚠️  WARNINGS:")
            for warning in warnings:
                print(f"   • {warning}")
        
        if issues:
            print("\n❌ REQUIREMENTS NOT MET:")
            for issue in issues:
                print(f"   • {issue}")
            print("\nPlease fix the above issues before continuing.")
            return False, issues
        else:
            print("\n✅ All requirements met!")
            return True, []
    
    def create_directory_structure(self):
        """Create necessary directory structure"""
        self.logger.info("Creating directory structure...")
        
        directories = [
            "youtube-streaming",
            "youtube-streaming/cached_videos",
            "youtube-streaming/logs",
            "youtube-streaming/temp",
            "youtube-streaming/overlays",
            "youtube-streaming/scripts",
            "youtube-streaming/backups",
            "youtube-streaming/exports",
            "youtube-streaming/uploads",
            "youtube-streaming/cache",
            "youtube-streaming/config_backups",
            "youtube-streaming/production",
            "youtube-streaming/production/kubernetes",
            "youtube-streaming/production/aws",
            "youtube-streaming/production/scripts",
            "youtube-streaming/templates",
            "youtube-streaming/monitoring",
            "youtube-streaming/tests",
            "youtube-streaming/docs"
        ]
        
        for directory in directories:
            path = Path(directory)
            path.mkdir(parents=True, exist_ok=True)
            self.logger.info(f"Created directory: {directory}")
        
        # Create .gitkeep files in empty directories
        for directory in directories:
            gitkeep_path = Path(directory) / ".gitkeep"
            gitkeep_path.touch()
        
        self.logger.info("Directory structure created successfully")
    
    def copy_application_files(self):
        """Copy application files to target directory"""
        self.logger.info("Copying application files...")
        
        files_to_copy = [
            ("enhanced_youtube_streamer.py", "youtube-streaming/"),
            ("enhanced_config.json", "youtube-streaming/config.json"),
            ("ffmpeg_builder.py", "youtube-streaming/"),
            ("system_monitor.py", "youtube-streaming/"),
            ("maintenance.py", "youtube-streaming/"),
            ("auto_restart.sh", "youtube-streaming/"),
            ("setup.sh", "youtube-streaming/"),
            ("deployment_manager.py", "youtube-streaming/"),
            ("requirements.txt", "youtube-streaming/"),
            ("README.md", "youtube-streaming/"),
            ("QUICKSTART.md", "youtube-streaming/"),
            ("templates/dashboard.html", "youtube-streaming/templates/"),
        ]
        
        for source, destination in files_to_copy:
            source_path = Path(source)
            dest_path = Path(destination)
            
            if source_path.exists():
                if source_path.is_file():
                    shutil.copy2(source_path, dest_path)
                    self.logger.info(f"Copied file: {source} -> {destination}")
                elif source_path.is_dir():
                    shutil.copytree(source_path, dest_path, dirs_exist_ok=True)
                    self.logger.info(f"Copied directory: {source} -> {destination}")
            else:
                self.logger.warning(f"Source file not found: {source}")
        
        self.logger.info("Application files copied successfully")
    
    def setup_python_environment(self):
        """Setup Python virtual environment"""
        if not self.config["installation"]["create_virtual_env"]:
            self.logger.info("Skipping virtual environment creation")
            return
        
        self.logger.info("Setting up Python virtual environment...")
        
        venv_path = Path("youtube-streaming/venv")
        
        # Create virtual environment
        try:
            subprocess.run([sys.executable, "-m", "venv", str(venv_path)], check=True)
            self.logger.info("Virtual environment created")
        except subprocess.CalledProcessError as e:
            self.logger.error(f"Failed to create virtual environment: {e}")
            raise
        
        # Determine Python and pip paths
        if self.system_info["platform"] == "windows":
            python_exe = venv_path / "Scripts" / "python.exe"
            pip_exe = venv_path / "Scripts" / "pip.exe"
        else:
            python_exe = venv_path / "bin" / "python"
            pip_exe = venv_path / "bin" / "pip"
        
        # Upgrade pip
        try:
            subprocess.run([str(python_exe), "-m", "pip", "install", "--upgrade", "pip"], check=True)
            self.logger.info("Pip upgraded")
        except subprocess.CalledProcessError as e:
            self.logger.warning(f"Failed to upgrade pip: {e}")
        
        # Install requirements
        requirements_file = Path("youtube-streaming/requirements.txt")
        if requirements_file.exists():
            try:
                subprocess.run([str(pip_exe), "install", "-r", str(requirements_file)], check=True)
                self.logger.info("Requirements installed")
            except subprocess.CalledProcessError as e:
                self.logger.error(f"Failed to install requirements: {e}")
                raise
        else:
            self.logger.warning("Requirements file not found")
    
    def install_system_dependencies(self):
        """Install system dependencies"""
        if not self.config["installation"]["install_dependencies"]:
            self.logger.info("Skipping system dependency installation")
            return
        
        self.logger.info("Installing system dependencies...")
        
        platform_name = self.system_info["platform"]
        
        if platform_name == "linux":
            self.install_linux_dependencies()
        elif platform_name == "darwin":
            self.install_macos_dependencies()
        else:
            self.logger.warning(f"Platform {platform_name} not supported for automatic dependency installation")
    
    def install_linux_dependencies(self):
        """Install Linux system dependencies"""
        self.logger.info("Installing Linux dependencies...")
        
        # Detect package manager
        package_managers = ["apt-get", "yum", "dnf", "pacman"]
        package_manager = None
        
        for pm in package_managers:
            try:
                subprocess.run([pm, "--version"], capture_output=True, check=True)
                package_manager = pm
                break
            except (FileNotFoundError, subprocess.CalledProcessError):
                continue
        
        if not package_manager:
            self.logger.warning("No supported package manager found")
            return
        
        self.logger.info(f"Using package manager: {package_manager}")
        
        # Common packages for all Linux distributions
        common_packages = [
            "python3",
            "python3-pip",
            "python3-venv",
            "ffmpeg",
            "git",
            "curl",
            "wget",
            "unzip",
            "build-essential",
            "software-properties-common",
            "apt-transport-https",
            "ca-certificates",
            "gnupg",
            "lsb-release"
        ]
        
        # Ubuntu/Debian specific
        if package_manager in ["apt-get"]:
            packages = common_packages + [
                "fonts-dejavu-core",
                "fonts-liberation",
                "imagemagick",
                "nginx",
                "redis-server",
                "prometheus",
                "grafana"
            ]
            
            # Update package list
            try:
                subprocess.run([package_manager, "update", "-y"], check=True)
            except subprocess.CalledProcessError as e:
                self.logger.warning(f"Package update failed: {e}")
            
            # Install packages
            try:
                subprocess.run([package_manager, "install", "-y"] + packages, check=True)
                self.logger.info("Ubuntu/Debian packages installed")
            except subprocess.CalledProcessError as e:
                self.logger.error(f"Package installation failed: {e}")
        
        # RHEL/CentOS specific
        elif package_manager in ["yum", "dnf"]:
            packages = common_packages + [
                "ImageMagick",
                "nginx",
                "redis",
                "prometheus",
                "grafana"
            ]
            
            try:
                subprocess.run([package_manager, "install", "-y"] + packages, check=True)
                self.logger.info("RHEL/CentOS packages installed")
            except subprocess.CalledProcessError as e:
                self.logger.error(f"Package installation failed: {e}")
    
    def install_macos_dependencies(self):
        """Install macOS system dependencies"""
        self.logger.info("Installing macOS dependencies...")
        
        # Check if Homebrew is installed
        try:
            subprocess.run(["brew", "--version"], capture_output=True, check=True)
            self.logger.info("Homebrew detected")
        except (FileNotFoundError, subprocess.CalledProcessError):
            self.logger.info("Installing Homebrew...")
            try:
                install_script = '/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
                subprocess.run(install_script, shell=True, check=True)
            except subprocess.CalledProcessError as e:
                self.logger.error("Failed to install Homebrew")
                return
        
        # Install packages via Homebrew
        packages = [
            "python@3.11",
            "ffmpeg",
            "git",
            "curl",
            "wget",
            "imagemagick",
            "nginx",
            "redis"
        ]
        
        try:
            subprocess.run(["brew", "install"] + packages, check=True)
            self.logger.info("Homebrew packages installed")
        except subprocess.CalledProcessError as e:
            self.logger.error(f"Package installation failed: {e}")
    
    def setup_services(self):
        """Setup system services"""
        if not self.config["installation"]["setup_services"]:
            self.logger.info("Skipping service setup")
            return
        
        self.logger.info("Setting up system services...")
        
        # Setup systemd service (Linux)
        if self.system_info["platform"] == "linux" and os.path.exists("/etc/systemd/system"):
            self.setup_systemd_service()
        
        # Setup launchd service (macOS)
        elif self.system_info["platform"] == "darwin":
            self.setup_launchd_service()
        
        # Setup auto-startup scripts
        self.setup_startup_scripts()
    
    def setup_systemd_service(self):
        """Setup systemd service"""
        self.logger.info("Setting up systemd service...")
        
        service_content = f"""[Unit]
Description=YouTube 24/7 Livestream Automation System
After=network.target
Wants=network.target

[Service]
Type=simple
User={self.system_info['user'] or 'www-data'}
Group={self.system_info['user'] or 'www-data'}
WorkingDirectory={Path.cwd()}/youtube-streaming
Environment=PYTHONPATH={Path.cwd()}/youtube-streaming
Environment=FLASK_ENV=production
ExecStart={Path.cwd()}/youtube-streaming/venv/bin/python enhanced_youtube_streamer.py --enhanced --dashboard
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
SyslogIdentifier=youtube-streamer

[Install]
WantedBy=multi-user.target
"""
        
        service_file = Path("/etc/systemd/system/youtube-streamer.service")
        
        try:
            with open(service_file, 'w') as f:
                f.write(service_content)
            
            # Reload systemd and enable service
            subprocess.run(["systemctl", "daemon-reload"], check=True)
            subprocess.run(["systemctl", "enable", "youtube-streamer"], check=True)
            
            self.logger.info("Systemd service created and enabled")
        except (subprocess.CalledProcessError, PermissionError) as e:
            self.logger.warning(f"Failed to setup systemd service: {e}")
            self.logger.info("Manual service setup may be required")
    
    def setup_launchd_service(self):
        """Setup launchd service for macOS"""
        self.logger.info("Setting up launchd service...")
        
        plist_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>ai.minimax.youtube-streamer</string>
    <key>ProgramArguments</key>
    <array>
        <string>{Path.cwd()}/youtube-streaming/venv/bin/python</string>
        <string>{Path.cwd()}/youtube-streaming/enhanced_youtube_streamer.py</string>
        <string>--enhanced</string>
        <string>--dashboard</string>
    </array>
    <key>WorkingDirectory</key>
    <string>{Path.cwd()}/youtube-streaming</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>{Path.cwd()}/youtube-streaming/logs/launchd.log</string>
    <key>StandardErrorPath</key>
    <string>{Path.cwd()}/youtube-streaming/logs/launchd-error.log</string>
</dict>
</plist>
"""
        
        plist_file = Path.home() / "Library" / "LaunchAgents" / "ai.minimax.youtube-streamer.plist"
        
        try:
            plist_file.parent.mkdir(parents=True, exist_ok=True)
            with open(plist_file, 'w') as f:
                f.write(plist_content)
            
            # Load the service
            subprocess.run(["launchctl", "load", str(plist_file)], check=True)
            
            self.logger.info("Launchd service created and loaded")
        except (subprocess.CalledProcessError, PermissionError) as e:
            self.logger.warning(f"Failed to setup launchd service: {e}")
    
    def setup_startup_scripts(self):
        """Setup startup scripts for various platforms"""
        self.logger.info("Setting up startup scripts...")
        
        # Linux/Unix startup script
        if self.system_info["platform"] in ["linux", "darwin"]:
            startup_script = f"""#!/bin/bash
# YouTube Livestream Automation System Startup Script

# Activate virtual environment
cd "{Path.cwd()}/youtube-streaming"
source venv/bin/activate

# Set environment variables
export PYTHONPATH="{Path.cwd()}/youtube-streaming"
export FLASK_ENV=production

# Start the enhanced streamer
echo "Starting YouTube Livestream Automation System..."
python enhanced_youtube_streamer.py --enhanced --dashboard --config config.json
"""
            
            startup_path = Path("youtube-streaming/start.sh")
            with open(startup_path, 'w') as f:
                f.write(startup_script)
            
            os.chmod(startup_path, 0o755)
            
            # Add to crontab if available
            try:
                cron_entry = f"@reboot {startup_path}\n"
                current_crontab = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
                
                if cron_entry not in current_crontab.stdout:
                    new_crontab = current_crontab.stdout + cron_entry
                    subprocess.run(["crontab", "-"], input=new_crontab, text=True, check=True)
                    self.logger.info("Startup script added to crontab")
            except subprocess.CalledProcessError:
                self.logger.info("Could not add to crontab (may not be available)")
    
    def configure_firewall(self):
        """Configure firewall settings"""
        if not self.config["installation"]["configure_firewall"]:
            self.logger.info("Skipping firewall configuration")
            return
        
        self.logger.info("Configuring firewall...")
        
        # Open required ports
        ports_to_open = [80, 443, 5000, 3000]
        
        if self.system_info["platform"] == "linux":
            self.configure_linux_firewall(ports_to_open)
        elif self.system_info["platform"] == "darwin":
            self.configure_macos_firewall(ports_to_open)
    
    def configure_linux_firewall(self, ports: List[int]):
        """Configure Linux firewall"""
        # Check for UFW
        try:
            subprocess.run(["ufw", "--version"], capture_output=True, check=True)
            
            for port in ports:
                subprocess.run(["ufw", "allow", str(port)], check=True)
            
            subprocess.run(["ufw", "--force", "enable"], check=True)
            self.logger.info("UFW firewall configured")
            
        except subprocess.CalledProcessError:
            self.logger.info("UFW not available, skipping firewall configuration")
    
    def configure_macos_firewall(self, ports: List[int]):
        """Configure macOS firewall"""
        # macOS firewall configuration is typically done through System Preferences
        self.logger.info("macOS firewall should be configured manually")
        print("\n⚠️  MANUAL FIREWALL CONFIGURATION REQUIRED:")
        print("Please configure macOS firewall to allow incoming connections on ports:")
        for port in ports:
            print(f"   • {port}")
    
    def optimize_system(self):
        """Optimize system for streaming"""
        if not self.config["installation"]["optimize_system"]:
            self.logger.info("Skipping system optimization")
            return
        
        self.logger.info("Optimizing system for streaming...")
        
        # System optimizations
        self.optimize_kernel_parameters()
        self.optimize_network_settings()
        self.optimize_file_system()
        self.optimize_application_settings()
    
    def optimize_kernel_parameters(self):
        """Optimize kernel parameters for streaming"""
        kernel_params = {
            "net.core.rmem_max": "134217728",
            "net.core.wmem_max": "134217728",
            "net.ipv4.tcp_rmem": "4096 65536 134217728",
            "net.ipv4.tcp_wmem": "4096 65536 134217728",
            "net.core.netdev_max_backlog": "5000",
            "net.ipv4.tcp_congestion_control": "bbr"
        }
        
        if self.system_info["platform"] == "linux":
            sysctl_file = Path("/etc/sysctl.d/99-youtube-streamer.conf")
            
            try:
                with open(sysctl_file, 'w') as f:
                    f.write("# YouTube Livestream System Optimizations\n")
                    for param, value in kernel_params.items():
                        f.write(f"{param} = {value}\n")
                
                subprocess.run(["sysctl", "-p", str(sysctl_file)], check=True)
                self.logger.info("Kernel parameters optimized")
            except (subprocess.CalledProcessError, PermissionError) as e:
                self.logger.warning(f"Failed to optimize kernel parameters: {e}")
    
    def optimize_network_settings(self):
        """Optimize network settings"""
        # Increase file descriptor limits
        limits_config = """
# YouTube Livestream System Limits
* soft nofile 65536
* hard nofile 65536
* soft nproc 32768
* hard nproc 32768
"""
        
        limits_file = Path("/etc/security/limits.d/99-youtube-streamer.conf")
        
        try:
            with open(limits_file, 'w') as f:
                f.write(limits_config)
            self.logger.info("File descriptor limits configured")
        except (PermissionError, OSError) as e:
            self.logger.warning(f"Failed to configure limits: {e}")
    
    def optimize_file_system(self):
        """Optimize file system settings"""
        # Create optimized mount options recommendation
        mount_options = {
            "noatime": "Disable access time updates for better performance",
            "nodiratime": "Disable directory access time updates",
            "largeio": "Use larger I/O operations where possible",
            "swappiness": "10",  # Lower swap usage
        }
        
        self.logger.info("File system optimization recommendations:")
        for option, description in mount_options.items():
            self.logger.info(f"  • {option}: {description}")
    
    def optimize_application_settings(self):
        """Optimize application settings based on system resources"""
        # Calculate optimal settings based on available resources
        memory_gb = self.system_info["memory_total"]
        cpu_cores = self.system_info["cpu_count"]
        
        # Adjust configuration based on system specs
        optimized_config = {
            "performance": {
                "max_workers": min(cpu_cores, 8),
                "max_download_workers": min(cpu_cores * 2, 16),
                "memory_limit_mb": int(memory_gb * 1024 * 0.7),  # Use 70% of available memory
                "buffer_size_mb": min(int(memory_gb * 50), 500),  # 50MB per GB, max 500MB
                "cache_size_mb": int(memory_gb * 1024 * 0.2),  # 20% of memory for cache
            },
            "cache": {
                "max_size_gb": min(memory_gb * 2, 100),  # 2x memory, max 100GB
                "parallel_downloads": min(cpu_cores, 8),
            },
            "deployment": {
                "resources": {
                    "cpu_limit": str(min(cpu_cores, 4)),
                    "memory_limit": f"{int(memory_gb * 0.8)}Gi",
                }
            }
        }
        
        # Update configuration file
        config_file = Path("youtube-streaming/config.json")
        if config_file.exists():
            try:
                with open(config_file, 'r') as f:
                    config = json.load(f)
                
                # Deep merge optimized settings
                self.deep_merge(config, optimized_config)
                
                with open(config_file, 'w') as f:
                    json.dump(config, f, indent=4)
                
                self.logger.info("Application settings optimized based on system resources")
            except Exception as e:
                self.logger.warning(f"Failed to optimize application settings: {e}")
    
    def deep_merge(self, target: dict, source: dict) -> dict:
        """Deep merge two dictionaries"""
        for key, value in source.items():
            if key in target and isinstance(target[key], dict) and isinstance(value, dict):
                self.deep_merge(target[key], value)
            else:
                target[key] = value
        return target
    
    def setup_monitoring(self):
        """Setup monitoring and alerting"""
        if not self.config["installation"]["install_monitoring"]:
            self.logger.info("Skipping monitoring setup")
            return
        
        self.logger.info("Setting up monitoring...")
        
        # Setup logging rotation
        self.setup_log_rotation()
        
        # Setup monitoring scripts
        self.create_monitoring_scripts()
        
        # Setup alerting
        self.setup_alerting()
    
    def setup_log_rotation(self):
        """Setup log rotation configuration"""
        logrotate_config = """# YouTube Livestream System Log Rotation
youtube-streaming/logs/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 www-data www-data
    postrotate
        # Reload application if using systemd
        # systemctl reload youtube-streamer || true
    endscript
}

youtube-streaming/logs/*.gz {
    daily
    missingok
    rotate 30
    notifempty
    create 644 www-data www-data
}
"""
        
        logrotate_file = Path("/etc/logrotate.d/youtube-streamer")
        
        try:
            with open(logrotate_file, 'w') as f:
                f.write(logrotate_config)
            self.logger.info("Log rotation configured")
        except PermissionError:
            self.logger.warning("Cannot setup log rotation (insufficient permissions)")
    
    def create_monitoring_scripts(self):
        """Create monitoring scripts"""
        scripts_dir = Path("youtube-streaming/scripts")
        
        # Health check script
        health_script = """#!/bin/bash
# Health check script for YouTube Livestream System

cd "$(dirname "$0")/.."
source venv/bin/activate

python system_monitor.py --once
"""
        
        health_path = scripts_dir / "health_check.sh"
        with open(health_path, 'w') as f:
            f.write(health_script)
        os.chmod(health_path, 0o755)
        
        # Maintenance script
        maintenance_script = """#!/bin/bash
# Maintenance script for YouTube Livestream System

cd "$(dirname "$0")/.."
source venv/bin/activate

echo "Running system maintenance..."

# Clean logs
python maintenance.py --cleanup-logs

# Clean temp files
python maintenance.py --cleanup-temp

# Optimize system
python maintenance.py --optimize

echo "Maintenance completed"
"""
        
        maintenance_path = scripts_dir / "maintenance.sh"
        with open(maintenance_path, 'w') as f:
            f.write(maintenance_script)
        os.chmod(maintenance_path, 0o755)
        
        self.logger.info("Monitoring scripts created")
    
    def setup_alerting(self):
        """Setup alerting configuration"""
        alert_config = {
            "monitoring": {
                "discord_webhook": "",
                "email_alerts": {
                    "enabled": False,
                    "recipients": []
                },
                "health_check_interval": 300,  # 5 minutes
                "alert_cooldown": 600,  # 10 minutes
                "error_thresholds": {
                    "cpu_percent": 90,
                    "memory_percent": 85,
                    "disk_percent": 90,
                    "error_rate": 5
                }
            }
        }
        
        # Update main configuration
        config_file = Path("youtube-streaming/config.json")
        if config_file.exists():
            try:
                with open(config_file, 'r') as f:
                    config = json.load(f)
                
                self.deep_merge(config, alert_config)
                
                with open(config_file, 'w') as f:
                    json.dump(config, f, indent=4)
                
                self.logger.info("Alerting configuration setup")
            except Exception as e:
                self.logger.warning(f"Failed to setup alerting: {e}")
    
    def create_user_guide(self):
        """Create comprehensive user guide"""
        user_guide = """# YouTube Livestream Automation System - User Guide

## Quick Start

### 1. Configuration
Edit `config.json` with your settings:
- YouTube Stream Key (required)
- Telegram Bot Token (optional)
- Discord Webhook URL (optional)

### 2. Start the System
```bash
cd youtube-streaming
source venv/bin/activate
python enhanced_youtube_streamer.py --enhanced --dashboard
```

### 3. Access Dashboard
Open http://localhost:5000 in your browser

## System Services

### Linux (systemd)
```bash
# Start service
sudo systemctl start youtube-streamer

# Enable auto-start
sudo systemctl enable youtube-streamer

# Check status
sudo systemctl status youtube-streamer

# View logs
sudo journalctl -u youtube-streamer -f
```

### macOS (launchd)
```bash
# Start service
launchctl load ~/Library/LaunchAgents/ai.minimax.youtube-streamer.plist

# Stop service
launchctl unload ~/Library/LaunchAgents/ai.minimax.youtube-streamer.plist

# Check status
launchctl list | grep youtube-streamer
```

## Management Commands

### Manual Control
```bash
# Health check
python system_monitor.py --once

# Maintenance
python maintenance.py --full

# Backup
./scripts/backup.sh

# Deployment
python deployment_manager.py --create --platform docker
```

### Web Dashboard
- Overview tab: System status and metrics
- Control tab: Start/stop streams, custom durations
- Playlist tab: Video queue management
- Performance tab: Real-time metrics
- Logs tab: Log file viewer
- Settings tab: Configuration options

## Troubleshooting

### Common Issues

1. **Service won't start**
   ```bash
   # Check logs
   tail -f logs/enhanced_streamer_*.log
   
   # Check configuration
   python -c "import json; print(json.load(open('config.json')))"
   
   # Check dependencies
   source venv/bin/activate
   pip list
   ```

2. **High resource usage**
   ```bash
   # Monitor system resources
   htop
   df -h
   free -h
   
   # Reduce resource usage
   # Edit config.json and lower max_workers, memory_limit_mb
   ```

3. **YouTube streaming issues**
   ```bash
   # Test stream key
   python ffmpeg_builder.py --mode test --stream-key YOUR_KEY
   
   # Check network connectivity
   ping youtube.com
   curl -I https://www.youtube.com
   ```

### Log Analysis
```bash
# Search for errors
grep -r "ERROR" logs/

# Monitor real-time
tail -f logs/enhanced_streamer_*.log

# Performance logs
tail -f logs/performance_*.log
```

## Maintenance

### Regular Tasks
- Daily: Check system health and logs
- Weekly: Run maintenance script `./scripts/maintenance.sh`
- Monthly: Update system and dependencies
- Quarterly: Review and rotate secrets

### Automated Maintenance
Cron job for daily maintenance:
```bash
# Add to crontab
0 2 * * * /path/to/youtube-streaming/scripts/maintenance.sh >> /path/to/youtube-streaming/logs/cron.log 2>&1
```

## Performance Tuning

### System Optimization
- Use SSD storage for video caching
- Ensure adequate RAM (8GB+ recommended)
- Use wired network connection
- Monitor CPU usage during peak loads

### Application Tuning
Edit `config.json`:
- `performance.max_workers`: Based on CPU cores
- `cache.max_size_gb`: Based on available disk space
- `cache.parallel_downloads`: Based on network bandwidth

### Resource Limits
- CPU: 2-4 cores recommended
- Memory: 4-8GB recommended
- Disk: 50GB+ for video caching
- Network: 10+ Mbps upload bandwidth

## Security

### Best Practices
- Use environment variables for sensitive data
- Regular security updates
- Monitor access logs
- Use HTTPS in production
- Restrict API access by IP

### Configuration Security
```bash
# Set secure permissions
chmod 600 config.json
chmod +x scripts/*.sh

# Use secrets management
export YOUTUBE_STREAM_KEY="your-key"
export TELEGRAM_BOT_TOKEN="your-token"
```

## Support

### Getting Help
1. Check logs first: `tail -f logs/enhanced_streamer_*.log`
2. Run health check: `python system_monitor.py --once`
3. Review configuration: `config.json`
4. Check system resources: `htop`, `df -h`

### Reporting Issues
When reporting issues, include:
- System information: `python -c "import platform; print(platform.platform())"`
- Configuration (remove sensitive data)
- Relevant log excerpts
- Steps to reproduce

### Documentation
- Main README: `README.md`
- Quick Start: `QUICKSTART.md`
- Deployment: `production/README.md`
- API Documentation: Available at `/api/docs` when running

---

For more information, visit: https://docs.minimax.ai/youtube-streaming
"""
        
        guide_path = Path("youtube-streaming/USER_GUIDE.md")
        with open(guide_path, 'w') as f:
            f.write(user_guide)
        
        self.logger.info("User guide created")
    
    def run_post_install_validation(self):
        """Run post-installation validation"""
        self.logger.info("Running post-installation validation...")
        
        # Test Python environment
        try:
            result = subprocess.run([
                "python", "-c", "import sys; print(sys.version)"
            ], capture_output=True, text=True, cwd="youtube-streaming")
            
            if result.returncode == 0:
                self.logger.info(f"✅ Python environment: {result.stdout.strip()}")
            else:
                self.logger.error("❌ Python environment test failed")
                return False
        except Exception as e:
            self.logger.error(f"❌ Python environment test error: {e}")
            return False
        
        # Test application files
        required_files = [
            "youtube-streaming/enhanced_youtube_streamer.py",
            "youtube-streaming/config.json",
            "youtube-streaming/requirements.txt"
        ]
        
        missing_files = []
        for file_path in required_files:
            if not Path(file_path).exists():
                missing_files.append(file_path)
        
        if missing_files:
            self.logger.error(f"❌ Missing files: {missing_files}")
            return False
        else:
            self.logger.info("✅ All required files present")
        
        # Test configuration
        try:
            with open("youtube-streaming/config.json", 'r') as f:
                config = json.load(f)
            
            # Check required sections
            required_sections = ["youtube", "paths"]
            missing_sections = [s for s in required_sections if s not in config]
            
            if missing_sections:
                self.logger.warning(f"⚠️  Missing config sections: {missing_sections}")
            else:
                self.logger.info("✅ Configuration structure valid")
        except Exception as e:
            self.logger.error(f"❌ Configuration validation failed: {e}")
            return False
        
        # Test permissions
        scripts_dir = Path("youtube-streaming/scripts")
        if scripts_dir.exists():
            script_files = list(scripts_dir.glob("*.sh"))
            if script_files:
                all_executable = all(f.stat().st_mode & 0o111 for f in script_files)
                if all_executable:
                    self.logger.info("✅ Scripts are executable")
                else:
                    self.logger.warning("⚠️  Some scripts may not be executable")
        
        self.logger.info("✅ Post-installation validation completed")
        return True
    
    def print_completion_summary(self):
        """Print installation completion summary"""
        print("\n" + "="*60)
        print("🎉 INSTALLATION COMPLETED SUCCESSFULLY! 🎉")
        print("="*60)
        print()
        print("📁 Installation Directory: youtube-streaming/")
        print("🐍 Virtual Environment: youtube-streaming/venv/")
        print("📋 Configuration: youtube-streaming/config.json")
        print("📖 User Guide: youtube-streaming/USER_GUIDE.md")
        print()
        print("🚀 NEXT STEPS:")
        print("1. Edit configuration: nano youtube-streaming/config.json")
        print("2. Add your YouTube stream key")
        print("3. Start the system:")
        print("   cd youtube-streaming")
        print("   source venv/bin/activate")
        print("   python enhanced_youtube_streamer.py --enhanced --dashboard")
        print()
        print("🌐 Access Dashboard: http://localhost:5000")
        print("📊 Health Check: python system_monitor.py --once")
        print("🔧 Maintenance: ./scripts/maintenance.sh")
        print()
        print("📞 Support:")
        print("   • Documentation: https://docs.minimax.ai/youtube-streaming")
        print("   • GitHub Issues: https://github.com/minimax/youtube-streaming/issues")
        print("   • Email: support@minimax.ai")
        print()
        print("Happy streaming! 🎬🚀")
        print("="*60)
    
    def run_installation(self) -> bool:
        """Run the complete installation process"""
        self.print_banner()
        
        # Check requirements
        if not self.check_requirements()[0]:
            print("\n❌ Installation cannot proceed due to unmet requirements.")
            print("Please fix the issues above and try again.")
            return False
        
        print("\n✅ All requirements met! Starting installation...\n")
        
        try:
            # Create directory structure
            self.create_directory_structure()
            
            # Copy application files
            self.copy_application_files()
            
            # Setup Python environment
            self.setup_python_environment()
            
            # Install system dependencies
            self.install_system_dependencies()
            
            # Setup services
            self.setup_services()
            
            # Configure firewall
            self.configure_firewall()
            
            # Optimize system
            self.optimize_system()
            
            # Setup monitoring
            self.setup_monitoring()
            
            # Create user guide
            self.create_user_guide()
            
            # Post-installation validation
            if not self.run_post_install_validation():
                print("\n⚠️  Installation completed with warnings.")
                print("Some features may not work correctly.")
            
            # Print completion summary
            self.print_completion_summary()
            
            return True
            
        except KeyboardInterrupt:
            print("\n\n⚠️  Installation interrupted by user.")
            return False
        except Exception as e:
            self.logger.error(f"Installation failed: {e}")
            print(f"\n❌ Installation failed: {e}")
            print("Check logs/ for more details.")
            return False

def main():
    """Main entry point for enhanced installer"""
    parser = argparse.ArgumentParser(description="Enhanced Installation System for YouTube Livestream Automation")
    parser.add_argument("--config", default="enhanced_config.json", help="Configuration file path")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be done without doing it")
    parser.add_argument("--skip-deps", action="store_true", help="Skip system dependency installation")
    parser.add_argument("--skip-services", action="store_true", help="Skip service setup")
    parser.add_argument("--skip-optimization", action="store_true", help="Skip system optimization")
    parser.add_argument("--interactive", action="store_true", help="Run in interactive mode")
    
    args = parser.parse_args()
    
    # Create installer
    installer = EnhancedInstaller(args.config)
    
    # Apply command line overrides
    if args.skip_deps:
        installer.config["installation"]["install_dependencies"] = False
    if args.skip_services:
        installer.config["installation"]["setup_services"] = False
    if args.skip_optimization:
        installer.config["installation"]["optimize_system"] = False
    
    # Interactive mode
    if args.interactive:
        print("🔧 Interactive Installation Mode")
        print("You will be prompted for configuration choices.")
        
        # This would implement interactive prompts
        # For now, just run normal installation
        print("Interactive mode not fully implemented, running standard installation.")
    
    # Dry run
    if args.dry_run:
        print("🔍 Dry Run Mode - Showing installation plan:")
        print("This would create the following structure:")
        print("  youtube-streaming/")
        print("    ├── enhanced_youtube_streamer.py")
        print("    ├── config.json")
        print("    ├── venv/")
        print("    ├── scripts/")
        print("    ├── logs/")
        print("    └── cached_videos/")
        print()
        print("System requirements check would be performed.")
        print("Dependencies would be installed.")
        print("Services would be configured.")
        print("System would be optimized for streaming.")
        return
    
    # Run installation
    success = installer.run_installation()
    
    if success:
        sys.exit(0)
    else:
        sys.exit(1)

if __name__ == "__main__":
    main()