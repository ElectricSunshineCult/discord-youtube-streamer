#!/bin/bash
# YouTube 24-Hour Livestream Automation System Setup Script
# Author: MiniMax Agent
# Created: 2025-11-05

set -e

echo "🚀 Setting up YouTube 24-Hour Livestream Automation System..."
echo "================================================"

# Check if running as root for system packages
if [ "$EUID" -eq 0 ]; then 
    echo "⚠️  Running as root. Consider running as regular user for better security."
fi

# Install system dependencies
echo "📦 Installing system dependencies..."
apt-get update
apt-get install -y \
    ffmpeg \
    python3 \
    python3-pip \
    python3-venv \
    git \
    curl \
    wget \
    unzip \
    fonts-dejavu-core \
    imagemagick \
    vcgencmd

# Check FFmpeg installation
if ! command -v ffmpeg &> /dev/null; then
    echo "❌ FFmpeg installation failed!"
    exit 1
fi

FFMPEG_VERSION=$(ffmpeg -version | head -n1)
echo "✅ FFmpeg installed: $FFMPEG_VERSION"

# Create Python virtual environment
echo "🐍 Setting up Python virtual environment..."
python3 -m venv youtube_stream_env
source youtube_stream_env/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install Python dependencies
echo "📚 Installing Python dependencies..."
pip install -r requirements.txt

# Create necessary directories
echo "📁 Creating directory structure..."
mkdir -p cached_videos
mkdir -p logs
mkdir -p temp
mkdir -p overlays
mkdir -p scripts

# Download sample logo if not exists
if [ ! -f "overlays/logo.png" ]; then
    echo "🎨 Creating sample logo overlay..."
    # Create a simple sample logo using ImageMagick
    convert -size 200x100 xc:blue \
        -pointsize 30 \
        -fill white \
        -gravity center \
        -annotate +0+0 "STREAM" \
        overlays/logo.png
fi

# Set permissions
chmod +x *.py
chmod +x scripts/*.sh

# Create startup script
cat > start_streamer.sh << 'EOF'
#!/bin/bash
# Start the YouTube livestream automation system

echo "🎬 Starting YouTube 24-Hour Livestream Automation System..."
echo "================================================"

# Activate virtual environment
source youtube_stream_env/bin/activate

# Check if config is configured
if grep -q "YOUR_YOUTUBE_STREAM_KEY_HERE" config.json; then
    echo "⚠️  Please configure your YouTube stream key in config.json before starting!"
    exit 1
fi

if grep -q "YOUR_TELEGRAM_BOT_TOKEN_HERE" config.json; then
    echo "⚠️  Please configure your Telegram bot token in config.json for bot control!"
    echo "   You can still run without the bot, but control features will be limited."
fi

# Start the streamer
python youtube_stream_bot.py
EOF

chmod +x start_streamer.sh

# Create stop script
cat > stop_streamer.sh << 'EOF'
#!/bin/bash
# Stop the YouTube livestream automation system

echo "🛑 Stopping YouTube Livestream Automation System..."

# Kill any running Python processes related to the streamer
pkill -f "youtube_stream_bot.py" || true

# Kill FFmpeg processes
pkill -f "ffmpeg" || true

echo "✅ System stopped"
EOF

chmod +x stop_streamer.sh

# Create system service file (optional)
cat > youtube-streamer.service << 'EOF'
[Unit]
Description=YouTube 24-Hour Livestream Automation System
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/your/streamer
ExecStart=/path/to/your/streamer/start_streamer.sh
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

# Create setup verification script
cat > verify_setup.sh << 'EOF'
#!/bin/bash
# Verify system setup

echo "🔍 Verifying YouTube Livestream System Setup..."
echo "============================================="

# Check Python version
python3 --version

# Check virtual environment
if [ -d "youtube_stream_env" ]; then
    echo "✅ Virtual environment exists"
else
    echo "❌ Virtual environment missing"
fi

# Check FFmpeg
if command -v ffmpeg &> /dev/null; then
    echo "✅ FFmpeg is installed"
else
    echo "❌ FFmpeg is missing"
fi

# Check Python dependencies
echo "📦 Checking Python dependencies..."
python3 -c "
try:
    import telegram
    import yt_dlp
    import psutil
    import requests
    print('✅ All Python dependencies are installed')
except ImportError as e:
    print(f'❌ Missing dependency: {e}')
"

# Check directories
echo "📁 Checking directories..."
for dir in cached_videos logs temp overlays scripts; do
    if [ -d "$dir" ]; then
        echo "✅ Directory $dir exists"
    else
        echo "❌ Directory $dir missing"
    fi
done

# Check configuration
echo "⚙️  Checking configuration..."
if [ -f "config.json" ]; then
    echo "✅ Configuration file exists"
    if grep -q "YOUR_YOUTUBE_STREAM_KEY_HERE" config.json; then
        echo "⚠️  YouTube stream key not configured"
    else
        echo "✅ YouTube stream key configured"
    fi
    
    if grep -q "YOUR_TELEGRAM_BOT_TOKEN_HERE" config.json; then
        echo "⚠️  Telegram bot token not configured"
    else
        echo "✅ Telegram bot token configured"
    fi
else
    echo "❌ Configuration file missing"
fi

echo ""
echo "🎯 Setup verification complete!"
echo ""
echo "Next steps:"
echo "1. Configure your YouTube stream key in config.json"
echo "2. (Optional) Set up Telegram bot and add token to config.json"
echo "3. Run: ./start_streamer.sh"
echo ""
echo "For help, see README.md or run: python youtube_stream_bot.py --help"
EOF

chmod +x verify_setup.sh

echo "✅ Setup complete!"
echo ""
echo "📋 System Information:"
echo "   - FFmpeg: $(ffmpeg -version | head -n1)"
echo "   - Python: $(python3 --version)"
echo "   - Virtual environment: youtube_stream_env/"
echo ""
echo "🎯 Next Steps:"
echo "1. Edit config.json and add your YouTube stream key"
echo "2. (Optional) Set up a Telegram bot and add the token"
echo "3. Run: ./verify_setup.sh to check everything"
echo "4. Run: ./start_streamer.sh to start streaming"
echo ""
echo "📖 Documentation:"
echo "   - See README.md for detailed instructions"
echo "   - Run: python youtube_stream_bot.py --help for help"
echo ""
echo "🎬 Happy Streaming! 🚀"