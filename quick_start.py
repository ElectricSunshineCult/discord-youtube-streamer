#!/usr/bin/env python3
"""
Enhanced Discord Bot - Quick Start Script
One-command setup and launch for the complete system

Author: MiniMax Agent
Version: 2.0 Enhanced
"""

import os
import sys
import subprocess
import time
from pathlib import Path

def print_banner():
    """Print welcome banner"""
    print("🚀" + "=" * 58 + "🚀")
    print("    ENHANCED DISCORD BOT SYSTEM v2.0")
    print("    " + "─" * 56)
    print("    ✨ Interactive UI & Community Features")
    print("    🛡️  Advanced Moderation & Security")
    print("    ⚡ Performance Optimization")
    print("    📊 Real-time Health Monitoring")
    print("    🔧 Automated Maintenance")
    print("🚀" + "=" * 58 + "🚀")
    print()

def check_requirements():
    """Check if all required files exist"""
    required_files = [
        "discord_streamer.py",
        "discord_streamer_config.json",
        "discord_requirements.txt"
    ]
    
    missing_files = []
    for file_path in required_files:
        if not os.path.exists(file_path):
            missing_files.append(file_path)
    
    if missing_files:
        print("❌ Missing required files:")
        for file_path in missing_files:
            print(f"   • {file_path}")
        print("\n🔧 Running installer to create missing files...")
        
        if os.path.exists("enhanced_discord_installer.py"):
            subprocess.run([sys.executable, "enhanced_discord_installer.py"], check=True)
        else:
            print("❌ Enhanced installer not found!")
            return False
    
    return True

def validate_configuration():
    """Validate bot configuration"""
    print("🔍 Validating configuration...")
    
    if not os.path.exists("validate_discord_config.py"):
        print("⚠️  Configuration validator not found - skipping validation")
        return True
    
    try:
        result = subprocess.run([sys.executable, "validate_discord_config.py"], 
                              capture_output=True, text=True, timeout=30)
        
        if "All validations passed" in result.stdout:
            print("✅ Configuration validation passed")
            return True
        else:
            print("⚠️  Configuration issues detected:")
            print(result.stdout)
            return False
            
    except subprocess.TimeoutExpired:
        print("⚠️  Configuration validation timed out")
        return False
    except Exception as e:
        print(f"⚠️  Configuration validation error: {e}")
        return False

def test_system():
    """Run quick system tests"""
    print("🧪 Running quick system tests...")
    
    if not os.path.exists("test_discord_setup.py"):
        print("⚠️  Test suite not found - skipping tests")
        return True
    
    try:
        result = subprocess.run([sys.executable, "test_discord_setup.py"], 
                              capture_output=True, text=True, timeout=60)
        
        # Check if tests passed
        if "All tests passed" in result.stdout:
            print("✅ System tests passed")
            return True
        else:
            print("⚠️  Some tests failed:")
            # Show just the summary
            lines = result.stdout.split('\n')
            for line in lines:
                if 'Overall:' in line or 'passed' in line.lower():
                    print(f"   {line}")
            return False
            
    except subprocess.TimeoutExpired:
        print("⚠️  System tests timed out")
        return False
    except Exception as e:
        print(f"⚠️  System test error: {e}")
        return False

def start_services():
    """Start bot and monitoring services"""
    print("\n🚀 Starting Enhanced Discord Bot System...")
    
    # Check if bot is already running
    print("🔍 Checking for existing processes...")
    
    # Start the Discord bot
    print("🎮 Starting Discord bot...")
    print("   • Interactive submission system")
    print("   • Community voting features")
    print("   • Advanced moderation tools")
    
    try:
        # Run the enhanced bot
        subprocess.run([sys.executable, "discord_streamer.py"])
    except KeyboardInterrupt:
        print("\n🛑 Bot stopped by user")
    except Exception as e:
        print(f"❌ Error starting bot: {e}")

def show_menu():
    """Show interactive menu"""
    while True:
        print("\n🎯 ENHANCED DISCORD BOT SYSTEM v2.0")
        print("=" * 45)
        print("1. 🚀 Start Discord Bot (Interactive Mode)")
        print("2. 📊 Start Health Monitor Dashboard")
        print("3. 🧪 Run System Tests")
        print("4. 🔧 Run Installation/Setup")
        print("5. 🛠️  Run Maintenance")
        print("6. 📖 Show Documentation")
        print("7. 🚪 Exit")
        
        try:
            choice = input("\nChoose an option (1-7): ").strip()
            
            if choice == '1':
                start_bot_interactive()
            elif choice == '2':
                start_health_monitor()
            elif choice == '3':
                run_tests()
            elif choice == '4':
                run_installer()
            elif choice == '5':
                run_maintenance()
            elif choice == '6':
                show_documentation()
            elif choice == '7':
                print("👋 Goodbye!")
                break
            else:
                print("❌ Invalid choice. Please enter 1-7.")
                
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}")

def start_bot_interactive():
    """Start bot with interactive features"""
    print("\n🎮 Starting Enhanced Discord Bot...")
    print("Features enabled:")
    print("   ✨ Interactive submission modals")
    print("   👥 Community voting system")
    print("   🛡️  Advanced moderation tools")
    print("   ⚡ Performance optimization")
    print("   📊 Real-time health monitoring")
    print()
    print("Press Ctrl+C to stop")
    print("-" * 40)
    
    try:
        subprocess.run([sys.executable, "discord_streamer.py"])
    except KeyboardInterrupt:
        print("\n🛑 Bot stopped")
    except Exception as e:
        print(f"❌ Error starting bot: {e}")

def start_health_monitor():
    """Start health monitoring dashboard"""
    print("\n📊 Starting Health Monitor Dashboard...")
    
    if not os.path.exists("enhanced_health_monitor.py"):
        print("❌ Health monitor not found!")
        return
    
    try:
        print("🌐 Web dashboard will be available at:")
        print("   http://localhost:5000")
        print("📊 Console monitoring enabled")
        print()
        print("Press Ctrl+C to stop")
        print("-" * 40)
        
        subprocess.run([sys.executable, "enhanced_health_monitor.py"])
    except KeyboardInterrupt:
        print("\n🛑 Health monitor stopped")
    except Exception as e:
        print(f"❌ Error starting health monitor: {e}")

def run_tests():
    """Run comprehensive tests"""
    print("\n🧪 Running System Tests...")
    
    if not os.path.exists("enhanced_test_suite.py"):
        print("❌ Test suite not found!")
        return
    
    try:
        subprocess.run([sys.executable, "enhanced_test_suite.py"])
    except Exception as e:
        print(f"❌ Error running tests: {e}")

def run_installer():
    """Run enhanced installer"""
    print("\n🔧 Running Enhanced Installer...")
    
    if not os.path.exists("enhanced_discord_installer.py"):
        print("❌ Installer not found!")
        return
    
    try:
        subprocess.run([sys.executable, "enhanced_discord_installer.py"])
    except Exception as e:
        print(f"❌ Error running installer: {e}")

def run_maintenance():
    """Run maintenance menu"""
    print("\n🛠️  Maintenance Options:")
    print("1. Create backup")
    print("2. Optimize database")
    print("3. Run health check")
    print("4. Full maintenance")
    print("5. Back to main menu")
    
    try:
        choice = input("Choose option (1-5): ").strip()
        
        if choice == '1':
            if os.path.exists("enhanced_maintenance.py"):
                subprocess.run([sys.executable, "enhanced_maintenance.py", "--backup"])
            else:
                print("❌ Maintenance script not found!")
        elif choice == '2':
            if os.path.exists("enhanced_maintenance.py"):
                subprocess.run([sys.executable, "enhanced_maintenance.py", "--optimize"])
            else:
                print("❌ Maintenance script not found!")
        elif choice == '3':
            if os.path.exists("enhanced_maintenance.py"):
                subprocess.run([sys.executable, "enhanced_maintenance.py", "--health"])
            else:
                print("❌ Maintenance script not found!")
        elif choice == '4':
            if os.path.exists("enhanced_maintenance.py"):
                subprocess.run([sys.executable, "enhanced_maintenance.py", "--full"])
            else:
                print("❌ Maintenance script not found!")
        elif choice == '5':
            return
        else:
            print("❌ Invalid choice")
            
    except Exception as e:
        print(f"❌ Error: {e}")

def show_documentation():
    """Show documentation menu"""
    print("\n📖 Available Documentation:")
    
    docs = [
        ("ENHANCEMENT_SUMMARY.md", "Enhancement Summary v2.0"),
        ("ENHANCED_QUICKSTART.md", "Enhanced Quick Start Guide"),
        ("DISCORD_LINK_SUBMISSION_SETUP.md", "Link Submission Setup"),
        ("DISCORD_COMMANDS_REFERENCE.md", "Command Reference")
    ]
    
    for i, (filename, title) in enumerate(docs, 1):
        if os.path.exists(filename):
            print(f"{i}. {title}")
        else:
            print(f"{i}. {title} (not found)")
    
    print("5. Back to main menu")
    
    try:
        choice = input("Choose documentation (1-5): ").strip()
        
        if choice == '5':
            return
        
        choice_idx = int(choice) - 1
        if 0 <= choice_idx < len(docs):
            filename, title = docs[choice_idx]
            if os.path.exists(filename):
                print(f"\n📄 Opening {title}...")
                try:
                    # Try to open in default viewer
                    if sys.platform == "win32":
                        os.startfile(filename)
                    elif sys.platform == "darwin":
                        subprocess.run(["open", filename])
                    else:
                        subprocess.run(["xdg-open", filename])
                except:
                    print(f"Please open manually: {filename}")
            else:
                print("❌ Documentation file not found!")
        else:
            print("❌ Invalid choice")
            
    except ValueError:
        print("❌ Invalid choice")
    except Exception as e:
        print(f"❌ Error: {e}")

def main():
    """Main entry point"""
    print_banner()
    
    # Check for command line arguments
    if len(sys.argv) > 1:
        if sys.argv[1] == "--install":
            print("🔧 Running installation...")
            run_installer()
            return
        elif sys.argv[1] == "--test":
            print("🧪 Running tests...")
            run_tests()
            return
        elif sys.argv[1] == "--monitor":
            print("📊 Starting health monitor...")
            start_health_monitor()
            return
        elif sys.argv[1] == "--start":
            print("🚀 Starting bot...")
            start_bot_interactive()
            return
        elif sys.argv[1] == "--help":
            print("Enhanced Discord Bot System v2.0")
            print()
            print("Usage: python quick_start.py [option]")
            print()
            print("Options:")
            print("  --install    Run installation/setup")
            print("  --test       Run system tests")
            print("  --monitor    Start health monitor")
            print("  --start      Start Discord bot")
            print("  --help       Show this help")
            return
    
    # Interactive mode
    if not check_requirements():
        print("❌ Setup incomplete. Please run installation first.")
        return
    
    # Show quick status
    print("✅ System ready!")
    print()
    
    # Offer to start immediately
    start_now = input("🚀 Start Discord bot now? (Y/n): ").lower().strip()
    
    if start_now == 'n':
        show_menu()
    else:
        start_bot_interactive()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        print("Please check the documentation or run the installer.")
