#!/bin/bash
# Auto-Restart Service for YouTube Livestream Automation
# Author: MiniMax Agent
# Created: 2025-11-05

# Configuration
PID_FILE="/tmp/youtube_streamer.pid"
LOG_FILE="./logs/auto_restart.log"
CONFIG_FILE="config.json"
MAX_RESTARTS=5
RESTART_DELAY=30
HEALTH_CHECK_INTERVAL=60

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging function
log() {
    echo -e "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1" | tee -a "$LOG_FILE"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1" | tee -a "$LOG_FILE"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1" | tee -a "$LOG_FILE"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1" | tee -a "$LOG_FILE"
}

# Check if config file exists
check_config() {
    if [ ! -f "$CONFIG_FILE" ]; then
        log_error "Configuration file $CONFIG_FILE not found!"
        exit 1
    fi
    
    # Check if stream key is configured
    if grep -q "YOUR_YOUTUBE_STREAM_KEY_HERE" "$CONFIG_FILE"; then
        log_warning "YouTube stream key not configured in $CONFIG_FILE"
        log_warning "Please configure your stream key before starting"
        return 1
    fi
    
    return 0
}

# Create log directory
create_log_directory() {
    mkdir -p "$(dirname "$LOG_FILE")"
}

# Check if Python script is running
is_streamer_running() {
    if [ -f "$PID_FILE" ]; then
        local pid=$(cat "$PID_FILE")
        if kill -0 "$pid" 2>/dev/null; then
            return 0
        else
            # PID file exists but process is not running
            rm -f "$PID_FILE"
            return 1
        fi
    fi
    return 1
}

# Start the streamer
start_streamer() {
    log_info "Starting YouTube livestream automation system..."
    
    # Check dependencies
    if ! command -v python3 &> /dev/null; then
        log_error "Python3 not found!"
        exit 1
    fi
    
    if ! command -v ffmpeg &> /dev/null; then
        log_error "FFmpeg not found!"
        exit 1
    fi
    
    # Check if already running
    if is_streamer_running; then
        log_warning "Streamer is already running (PID: $(cat "$PID_FILE"))"
        return 0
    fi
    
    # Start the Python script
    python3 youtube_stream_bot.py &
    local pid=$!
    echo $pid > "$PID_FILE"
    
    # Wait a moment and check if it's still running
    sleep 5
    if kill -0 "$pid" 2>/dev/null; then
        log_success "Streamer started successfully (PID: $pid)"
        return 0
    else
        log_error "Failed to start streamer"
        rm -f "$PID_FILE"
        return 1
    fi
}

# Stop the streamer
stop_streamer() {
    log_info "Stopping YouTube livestream automation system..."
    
    if [ -f "$PID_FILE" ]; then
        local pid=$(cat "$PID_FILE")
        if kill -0 "$pid" 2>/dev/null; then
            log_info "Sending termination signal to process $pid"
            kill "$pid"
            
            # Wait for graceful shutdown
            local count=0
            while kill -0 "$pid" 2>/dev/null && [ $count -lt 10 ]; do
                sleep 1
                count=$((count + 1))
            done
            
            # Force kill if still running
            if kill -0 "$pid" 2>/dev/null; then
                log_warning "Force killing process $pid"
                kill -9 "$pid"
            fi
        fi
        rm -f "$PID_FILE"
    fi
    
    # Kill any remaining ffmpeg processes
    pkill -f "ffmpeg" 2>/dev/null || true
    
    log_success "Streamer stopped"
}

# Health check
health_check() {
    local health_status="unknown"
    local issues=()
    
    # Check if streamer process is running
    if ! is_streamer_running; then
        issues+=("Streamer process not running")
        health_status="down"
    fi
    
    # Check disk space
    local disk_usage=$(df / | awk 'NR==2 {print $5}' | sed 's/%//')
    if [ "$disk_usage" -gt 90 ]; then
        issues+=("Low disk space: ${disk_usage}% used")
        health_status="warning"
    fi
    
    # Check memory usage
    local memory_usage=$(free | awk 'FNR == 2 {printf "%.0f", $3/($3+$4)*100}')
    if [ "$memory_usage" -gt 90 ]; then
        issues+=("High memory usage: ${memory_usage}%")
        health_status="warning"
    fi
    
    # Check if FFmpeg is running
    if ! pgrep -f "ffmpeg" > /dev/null; then
        issues+=("FFmpeg process not running")
        health_status="down"
    fi
    
    # Check log file size
    if [ -f "$LOG_FILE" ]; then
        local log_size=$(stat -f%z "$LOG_FILE" 2>/dev/null || stat -c%s "$LOG_FILE" 2>/dev/null || echo 0)
        if [ "$log_size" -gt 104857600 ]; then  # 100MB
            issues+=("Large log file: $(echo "$log_size" | awk '{printf "%.1f MB", $1/1048576}')")
        fi
    fi
    
    # Return health status
    if [ "$health_status" = "unknown" ]; then
        health_status="ok"
    fi
    
    echo "$health_status"
    for issue in "${issues[@]}"; do
        log_warning "Health issue: $issue"
    done
}

# Restart the streamer
restart_streamer() {
    local restart_count=0
    
    while [ $restart_count -lt $MAX_RESTARTS ]; do
        log_info "Attempting to restart streamer (attempt $((restart_count + 1))/$MAX_RESTARTS)"
        
        stop_streamer
        sleep $RESTART_DELAY
        
        if start_streamer; then
            log_success "Streamer restarted successfully"
            return 0
        else
            restart_count=$((restart_count + 1))
            if [ $restart_count -lt $MAX_RESTARTS ]; then
                log_warning "Restart failed, waiting ${RESTART_DELAY}s before next attempt"
                sleep $RESTART_DELAY
            fi
        fi
    done
    
    log_error "Failed to restart streamer after $MAX_RESTARTS attempts"
    return 1
}

# Monitor function
monitor() {
    log_info "Starting auto-restart monitor..."
    log_info "Configuration: Max restarts=$MAX_RESTARTS, Restart delay=${RESTART_DELAY}s, Health check interval=${HEALTH_CHECK_INTERVAL}s"
    
    local consecutive_failures=0
    
    while true; do
        local health=$(health_check)
        
        if [ "$health" = "ok" ]; then
            consecutive_failures=0
            log_debug "Health check OK"
        else
            consecutive_failures=$((consecutive_failures + 1))
            log_warning "Health check failed ($consecutive_failures consecutive failures): $health"
            
            # Restart if health is down or too many consecutive failures
            if [ "$health" = "down" ] || [ $consecutive_failures -ge 3 ]; then
                log_error "Health check failed, restarting streamer"
                if restart_streamer; then
                    consecutive_failures=0
                else
                    log_error "Restart failed, waiting longer before next attempt"
                    sleep 300  # Wait 5 minutes before trying again
                fi
            fi
        fi
        
        sleep $HEALTH_CHECK_INTERVAL
    done
}

# Show status
show_status() {
    echo "=== YouTube Livestream Auto-Restart Status ==="
    echo "Timestamp: $(date)"
    echo ""
    
    # Check if running
    if is_streamer_running; then
        local pid=$(cat "$PID_FILE")
        echo "✅ Streamer Status: Running (PID: $pid)"
        
        # Show process info
        if command -v ps &> /dev/null; then
            echo "Process Info:"
            ps -p "$pid" -o pid,ppid,cmd,pcpu,pmem,etime 2>/dev/null || echo "  (Process info not available)"
        fi
    else
        echo "❌ Streamer Status: Not Running"
    fi
    
    echo ""
    
    # Show FFmpeg processes
    echo "FFmpeg Processes:"
    if pgrep -f "ffmpeg" > /dev/null; then
        pgrep -f "ffmpeg" | while read pid; do
            ps -p "$pid" -o pid,cmd,pcpu,pmem,etime 2>/dev/null || echo "  PID: $pid (process info not available)"
        done
    else
        echo "  None"
    fi
    
    echo ""
    
    # System resources
    echo "System Resources:"
    echo "  Disk Usage: $(df / | awk 'NR==2 {print $5}')"
    echo "  Memory Usage: $(free | awk 'FNR==2 {printf "%.1f%%", $3/($3+$4)*100}')"
    echo "  Load Average: $(uptime | awk -F'load average:' '{print $2}')"
    
    echo ""
    
    # Recent logs
    echo "Recent Log Entries:"
    if [ -f "$LOG_FILE" ]; then
        tail -n 10 "$LOG_FILE" | sed 's/^/  /'
    else
        echo "  No log file found"
    fi
}

# Show usage
show_usage() {
    cat << EOF
YouTube Livestream Auto-Restart Service

Usage: $0 [COMMAND]

Commands:
    start       Start the streamer and monitoring
    stop        Stop the streamer and monitoring
    restart     Restart the streamer
    status      Show current status
    health      Perform health check
    monitor     Start monitoring only (if streamer is running)
    logs        Show recent logs
    help        Show this help message

Configuration:
    PID File: $PID_FILE
    Log File: $LOG_FILE
    Config: $CONFIG_FILE
    Max Restarts: $MAX_RESTARTS
    Restart Delay: ${RESTART_DELAY}s
    Health Check Interval: ${HEALTH_CHECK_INTERVAL}s

EOF
}

# Show logs
show_logs() {
    if [ -f "$LOG_FILE" ]; then
        if command -v tail &> /dev/null; then
            tail -f "$LOG_FILE"
        else
            cat "$LOG_FILE"
        fi
    else
        echo "No log file found at $LOG_FILE"
    fi
}

# Cleanup function
cleanup() {
    log_info "Cleaning up..."
    stop_streamer
    exit 0
}

# Trap signals
trap cleanup SIGINT SIGTERM

# Main script logic
main() {
    # Create necessary directories and files
    create_log_directory
    
    # Ensure log file exists
    touch "$LOG_FILE"
    
    # Check configuration
    if ! check_config; then
        log_error "Configuration check failed"
        exit 1
    fi
    
    case "${1:-start}" in
        "start")
            log_info "Starting YouTube livestream automation system..."
            start_streamer
            monitor
            ;;
        "stop")
            stop_streamer
            ;;
        "restart")
            restart_streamer
            ;;
        "status")
            show_status
            ;;
        "health")
            health_check
            ;;
        "monitor")
            if is_streamer_running; then
                monitor
            else
                log_error "Streamer is not running. Start it first with 'start' command."
                exit 1
            fi
            ;;
        "logs")
            show_logs
            ;;
        "help"|"--help"|"-h")
            show_usage
            ;;
        *)
            echo "Unknown command: $1"
            echo "Use '$0 help' for usage information"
            exit 1
            ;;
    esac
}

# Check if running as root for certain operations
if [ "$EUID" -eq 0 ]; then
    log_warning "Running as root. Consider using a non-root user for better security."
fi

# Run main function
main "$@"