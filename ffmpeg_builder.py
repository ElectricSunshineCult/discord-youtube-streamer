#!/usr/bin/env python3
"""
FFmpeg Command Builder for YouTube Streaming
Author: MiniMax Agent
Created: 2025-11-05

Utility for building optimized FFmpeg commands for YouTube streaming
with overlays, quality settings, and various encoding options.
"""

import json
import os
import subprocess
from pathlib import Path
from typing import Dict, List, Optional

class FFmpegStreamBuilder:
    """Build FFmpeg commands for different streaming scenarios"""
    
    def __init__(self, config_path: str = "config.json"):
        self.config = self.load_config(config_path)
        
    def load_config(self, config_path: str) -> Dict:
        """Load configuration from JSON file"""
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Config file {config_path} not found. Using defaults.")
            return self.get_default_config()
    
    def get_default_config(self) -> Dict:
        """Return default configuration"""
        return {
            "youtube": {
                "stream_key": "your-stream-key",
                "rtmp_url": "rtmp://a.rtmp.youtube.com/live2/",
                "video_codec": "libx264",
                "audio_codec": "aac",
                "max_bitrate": "6000k",
                "buffer_size": "12000k"
            },
            "stream": {
                "overlay_enabled": True,
                "logo_position": "bottom-right",
                "quality": "1080p60"
            }
        }
    
    def build_basic_stream_cmd(self, input_video: str, stream_key: str) -> List[str]:
        """Build basic streaming command"""
        rtmp_url = f"{self.config['youtube']['rtmp_url']}{stream_key}"
        
        cmd = [
            'ffmpeg',
            '-re',  # Real-time input mode
            '-i', input_video,  # Input file
            '-c:v', 'libx264',  # Video codec
            '-preset', 'fast',  # Encoding preset
            '-crf', '23',  # Constant rate factor
            '-maxrate', self.config['youtube']['max_bitrate'],
            '-bufsize', self.config['youtube']['buffer_size'],
            '-g', '48',  # GOP size
            '-keyint_min', '48',  # Keyframe interval
            '-c:a', 'aac',  # Audio codec
            '-ar', '48000',  # Audio sample rate
            '-b:a', '160k',  # Audio bitrate
            '-ac', '2',  # Stereo audio
            '-f', 'flv',  # Output format
            rtmp_url
        ]
        
        return cmd
    
    def build_overlay_stream_cmd(self, input_video: str, stream_key: str, 
                                logo_path: Optional[str] = None,
                                text_overlay: Optional[str] = None) -> List[str]:
        """Build streaming command with overlays"""
        cmd = [
            'ffmpeg',
            '-re',
            '-i', input_video
        ]
        
        # Add logo input if provided
        filter_complex = []
        if logo_path and os.path.exists(logo_path):
            cmd.extend(['-i', logo_path])
            filter_complex.append('[1:v]scale=iw/5:ih/5[logo_scaled]')
        
        # Build filter complex
        if filter_complex or text_overlay:
            filter_parts = filter_complex.copy()
            
            # Add logo overlay
            if logo_path and os.path.exists(logo_path):
                position = self.config['stream'].get('logo_position', 'bottom-right')
                if position == 'bottom-right':
                    x, y = 'main_w-overlay_w-20', 'main_h-overlay_h-20'
                elif position == 'bottom-left':
                    x, y = '20', 'main_h-overlay_h-20'
                elif position == 'top-right':
                    x, y = 'main_w-overlay_w-20', '20'
                else:  # top-left
                    x, y = '20', '20'
                filter_parts.append(f'[0:v][logo_scaled]overlay={x}:{y}[v1]')
            
            # Add text overlays
            if text_overlay:
                # Timestamp
                filter_parts.append(
                    "drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
                    "text='%{localtime\\:%H\\\\:%M\\\\:%S}':"
                    "fontcolor=white:fontsize=24:"
                    "x=w-tw-50:y=h-th-50:"
                    "box=1:boxcolor=black@0.5:boxborderw=5[v2]"
                )
                
                # Now playing text
                filter_parts.append(
                    f"drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:"
                    f"text='Now Playing: {text_overlay[:50]}...':"
                    f"fontcolor=white:fontsize=20:"
                    f"x=20:y=20:"
                    f"box=1:boxcolor=black@0.5:boxborderw=5[v3]"
                )
                
                # Chain overlays
                if logo_path:
                    filter_parts.append('[v1][v2]overlay=0:0[v4]')
                    filter_parts.append('[v4][v3]overlay=0:0[outv]')
                else:
                    filter_parts.append('[0:v][v2]overlay=0:0[v4]')
                    filter_parts.append('[v4][v3]overlay=0:0[outv]')
            else:
                if logo_path:
                    filter_parts.append('[0:v][logo_scaled]overlay=0:0[outv]')
            
            cmd.extend(['-filter_complex', ';'.join(filter_parts)])
            cmd.extend(['-map', '[outv]'])
        else:
            cmd.extend(['-map', '0:v'])
        
        # Add audio mapping
        cmd.extend(['-map', '0:a'])
        
        # Add encoding parameters
        cmd.extend([
            '-c:v', 'libx264',
            '-preset', 'fast',
            '-crf', '23',
            '-maxrate', self.config['youtube']['max_bitrate'],
            '-bufsize', self.config['youtube']['buffer_size'],
            '-g', '48',
            '-keyint_min', '48',
            '-c:a', 'aac',
            '-ar', '48000',
            '-b:a', '160k',
            '-ac', '2',
            '-f', 'flv',
            f"{self.config['youtube']['rtmp_url']}{stream_key}"
        ])
        
        return cmd
    
    def build_test_stream_cmd(self, test_source: str = "testsrc2") -> List[str]:
        """Build test stream command with built-in test pattern"""
        rtmp_url = f"{self.config['youtube']['rtmp_url']}{self.config['youtube']['stream_key']}"
        
        cmd = [
            'ffmpeg',
            '-f', 'lavfi',
            '-i', f'{test_source}=size=1920x1080:duration=10:rate=30',
            '-c:v', 'libx264',
            '-preset', 'fast',
            '-crf', '23',
            '-g', '30',
            '-keyint_min', '30',
            '-c:a', 'aac',
            '-ar', '48000',
            '-b:a', '128k',
            '-f', 'flv',
            rtmp_url
        ]
        
        return cmd
    
    def build_multiple_input_cmd(self, video1: str, video2: str, 
                                stream_key: str, switch_interval: int = 300) -> List[str]:
        """Build command for switching between multiple videos"""
        rtmp_url = f"{self.config['youtube']['rtmp_url']}{stream_key}"
        
        # Create a filter to switch between videos
        filter_complex = (
            f"[0:v][1:v]concat=n=2:v=1[outv];"
            f"[0:a][1:a]concat=n=2:v=0:a=1[outa]"
        )
        
        cmd = [
            'ffmpeg',
            '-re',
            '-i', video1,
            '-i', video2,
            '-filter_complex', filter_complex,
            '-map', '[outv]',
            '-map', '[outa]',
            '-c:v', 'libx264',
            '-preset', 'fast',
            '-crf', '23',
            '-c:a', 'aac',
            '-ar', '48000',
            '-b:a', '160k',
            '-f', 'flv',
            rtmp_url
        ]
        
        return cmd
    
    def build_transcode_cmd(self, input_video: str, output_video: str,
                           target_resolution: str = "1920x1080",
                           target_fps: int = 30) -> List[str]:
        """Transcode video for optimal streaming"""
        cmd = [
            'ffmpeg',
            '-i', input_video,
            '-vf', f'scale={target_resolution}:force_original_aspect_ratio=decrease,pad={target_resolution}:(ow-iw)/2:(oh-ih)/2,fps={target_fps}',
            '-c:v', 'libx264',
            '-preset', 'medium',
            '-crf', '23',
            '-c:a', 'aac',
            '-ar', '48000',
            '-b:a', '128k',
            '-movflags', '+faststart',
            '-y',  # Overwrite output file
            output_video
        ]
        
        return cmd
    
    def execute_command(self, cmd: List[str], dry_run: bool = False) -> bool:
        """Execute FFmpeg command"""
        if dry_run:
            print("🔧 Command (dry run):")
            print(' '.join(cmd))
            return True
        
        try:
            print("🎬 Executing FFmpeg command...")
            print(' '.join(cmd))
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=3600  # 1 hour timeout
            )
            
            if result.returncode == 0:
                print("✅ Command executed successfully")
                return True
            else:
                print(f"❌ Command failed with code {result.returncode}")
                print(f"Error: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            print("⏰ Command timed out")
            return False
        except Exception as e:
            print(f"💥 Command execution error: {e}")
            return False
    
    def get_stream_status(self, stream_key: str) -> Dict:
        """Get YouTube stream status using yt-dlp"""
        try:
            import yt_dlp
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Note: This is a simplified approach
                # In practice, you'd need YouTube API access
                info = ydl.extract_info(
                    f"https://www.youtube.com/channel/YOUR_CHANNEL", 
                    download=False
                )
                
                return {
                    "status": "unknown",
                    "info": info
                }
        except Exception as e:
            return {"status": "error", "error": str(e)}

def main():
    """Command line interface for FFmpeg builder"""
    import argparse
    
    parser = argparse.ArgumentParser(description="FFmpeg Command Builder for YouTube Streaming")
    parser.add_argument("--config", default="config.json", help="Configuration file path")
    parser.add_argument("--input", help="Input video file")
    parser.add_argument("--logo", help="Logo overlay file")
    parser.add_argument("--text", help="Text overlay")
    parser.add_argument("--stream-key", help="YouTube stream key")
    parser.add_argument("--mode", choices=['basic', 'overlay', 'test', 'transcode'], 
                       default='basic', help="Streaming mode")
    parser.add_argument("--dry-run", action="store_true", help="Show command without executing")
    parser.add_argument("--execute", action="store_true", help="Execute the command")
    
    args = parser.parse_args()
    
    builder = FFmpegStreamBuilder(args.config)
    
    if args.mode == 'test' and not args.stream_key:
        print("❌ Stream key required for test mode")
        return
    
    if args.mode == 'basic':
        if not args.input or not args.stream_key:
            print("❌ Input video and stream key required for basic mode")
            return
        
        cmd = builder.build_basic_stream_cmd(args.input, args.stream_key)
    
    elif args.mode == 'overlay':
        if not args.input or not args.stream_key:
            print("❌ Input video and stream key required for overlay mode")
            return
        
        cmd = builder.build_overlay_stream_cmd(
            args.input, 
            args.stream_key, 
            args.logo, 
            args.text
        )
    
    elif args.mode == 'test':
        cmd = builder.build_test_stream_cmd()
    
    else:
        print("❌ Unknown mode")
        return
    
    builder.execute_command(cmd, args.dry_run)
    
    if not args.dry_run and args.execute:
        print("✅ Command executed")

if __name__ == "__main__":
    main()