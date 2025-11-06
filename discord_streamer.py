#!/usr/bin/env python3
"""
Discord Multi-Playlist YouTube Streamer Bot
Streams YouTube content to Discord voice channels with multi-playlist support

Author: MiniMax Agent
"""

import asyncio
import discord
from discord.ext import commands, tasks
import discord.ui
import json
import logging
import os
import re
import time
import aiohttp
import yt_dlp
import random
from pathlib import Path
import subprocess
import threading
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
import sqlite3
from concurrent.futures import ThreadPoolExecutor
import psutil

# YouTube and API packages
import googleapiclient.discovery
import googleapiclient.errors

# Database
from sqlalchemy import create_engine, Column, String, Integer, Float, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('discord_streamer.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Database Models
Base = declarative_base()

class DiscordStreamSession(Base):
    __tablename__ = 'discord_stream_sessions'
    
    id = Column(String, primary_key=True)
    guild_id = Column(String, index=True)
    channel_id = Column(String)
    voice_channel_id = Column(String)
    start_time = Column(DateTime, default=datetime.utcnow)
    end_time = Column(DateTime)
    current_video = Column(String)
    status = Column(String, default='streaming')  # streaming, stopped, error
    total_videos_played = Column(Integer, default=0)
    discord_members = Column(Integer, default=0)

class VideoItem(Base):
    __tablename__ = 'video_items'
    
    id = Column(String, primary_key=True)
    title = Column(String)
    duration = Column(Integer)
    url = Column(String)
    thumbnail = Column(String)
    content_type = Column(String, default='regular')
    playlist_id = Column(String, index=True)
    priority = Column(Integer, default=5)
    last_played = Column(DateTime)
    play_count = Column(Integer, default=0)

class UserSubmission(Base):
    __tablename__ = 'user_submissions'
    
    id = Column(String, primary_key=True)
    guild_id = Column(String, index=True)
    submitter_id = Column(String)
    submitter_name = Column(String)
    url = Column(String)
    title = Column(String)
    duration = Column(Integer)
    thumbnail = Column(String)
    status = Column(String, default='pending')  # pending, approved, rejected
    submitted_at = Column(DateTime, default=datetime.utcnow)
    reviewed_at = Column(DateTime)
    reviewed_by = Column(String)
    review_notes = Column(Text)
    approved_for_playlist = Column(String)  # playlist name or ID

@dataclass
class DiscordPlaylistConfig:
    """Discord-specific playlist configuration"""
    name: str
    playlist_id: str
    content_type: str
    priority: int = 5
    min_interval_minutes: int = 0
    max_consecutive: int = 5
    weight: float = 1.0
    enabled: bool = True
    voice_channel_id: Optional[str] = None
    auto_join: bool = False

@dataclass
class DiscordVoiceConfig:
    """Discord voice channel configuration"""
    channel_id: str
    guild_id: str
    quality: str = "high"  # low, medium, high
    bitrate: int = 128000  # Discord's default
    voice_region: str = "auto"  # auto, us-west, eu-central, etc.
    deafen_bot: bool = True
    mute_bot: bool = False

class DiscordStreamPlayer(discord.PCMVolumeTransformer):
    """Custom audio player for Discord streaming"""
    
    def __init__(self, source, *, discord_sink=None, volume=0.5):
        super().__init__(source, volume)
        self.discord_sink = discord_sink
    
    def read(self):
        data = super().read()
        if self.discord_sink and data:
            # Send audio data to Discord voice server
            self.discord_sink.write(data)
        return data

class DiscordMultiPlaylistStreamer:
    """Enhanced Discord bot with multi-playlist YouTube streaming"""
    
    def __init__(self, config_path: str = "discord_streamer_config.json"):
        self.config_path = config_path
        self.config = self.load_config()
        self.current_players = {}  # guild_id -> player
        self.current_voice_clients = {}  # guild_id -> voice client
        self.content_queues = {}  # content type -> videos
        self.last_content_play = {}  # content type -> last played time
        self.consecutive_count = {}  # content type -> consecutive count
        
        # User submissions
        self.pending_submissions = {}  # guild_id -> list of submissions
        self.submission_rates = {}  # user_id -> last submission time
        self.submission_cooldown = 300  # 5 minutes cooldown between submissions
        
        # Database
        self.db_engine = create_engine("sqlite:///discord_streamer.db")
        Base.metadata.create_all(self.db_engine)
        self.Session = sessionmaker(bind=self.db_engine)
        
        # Initialize Discord bot
        intents = discord.Intents.default()
        intents.message_content = True
        intents.voice_states = True
        
        self.bot = commands.Bot(
            command_prefix="!",
            intents=intents,
            description="Multi-Playlist YouTube Streamer for Discord",
            case_insensitive=True
        )
        
        self.setup_bot_events()
        self.setup_bot_commands()
    
    def load_config(self) -> Dict:
        """Load Discord bot configuration"""
        default_config = {
            "discord": {
                "token": "",
                "application_id": "",
                "status": "online",
                "activity": "🎬 Streaming YouTube Content",
                "voice_settings": {
                    "auto_join": True,
                    "auto_leave": True,
                    "quality": "high",
                    "deafen": True,
                    "mute": False,
                    "region": "auto"
                }
            },
            "youtube": {
                "api_key": "",
                "stream_key": "",
                "playlist_configs": [
                    {
                        "name": "Main Content",
                        "playlist_id": "PLnAweRQQBs3zcLjIfFUfWSc-_uslTbeBL",
                        "content_type": "regular",
                        "priority": 5,
                        "min_interval_minutes": 0,
                        "max_consecutive": 5,
                        "weight": 3.0,
                        "enabled": True,
                        "voice_channel_id": "",  # Discord voice channel ID
                        "auto_join": False
                    },
                    {
                        "name": "Advertisements",
                        "playlist_id": "",
                        "content_type": "advertisement",
                        "priority": 8,
                        "min_interval_minutes": 15,
                        "max_consecutive": 1,
                        "weight": 0.5,
                        "enabled": True,
                        "voice_channel_id": "",
                        "auto_join": False
                    },
                    {
                        "name": "Promotional Content",
                        "playlist_id": "",
                        "content_type": "promo",
                        "priority": 6,
                        "min_interval_minutes": 45,
                        "max_consecutive": 1,
                        "weight": 0.3,
                        "enabled": True,
                        "voice_channel_id": "",
                        "auto_join": False
                    }
                ]
            },
            "streaming": {
                "ffmpeg_path": "ffmpeg",
                "audio_format": "pcm",
                "audio_bitrate": "128k",
                "sample_rate": 48000,
                "channels": 2,
                "frame_duration": 20  # Discord default
            },
            "scheduler": {
                "auto_start": False,
                "pre_roll_ad": True,
                "mid_roll_frequency": 4,
                "post_roll_ad": True,
                "min_gap_between_ads_minutes": 10,
                "adaptive_scheduling": True
            },
            "features": {
                "rich_presence": True,
                "now_playing": True,
                "queue_display": True,
                "member_notifications": True,
                "auto_retry": True,
                "quality_selection": True
            },
            "moderation": {
                "required_roles": [],
                "whitelist_users": [],
                "blacklist_users": [],
                "rate_limit": 10,  # commands per minute
                "require_in_voice": True
            },
            "submissions": {
                "enabled": True,
                "cooldown_minutes": 5,
                "max_pending_per_user": 3,
                "auto_approve": False,
                "required_roles_for_approval": [],
                "allow_url_submission": True,
                "allow_search_submission": True,
                "max_title_length": 100,
                "require_title_for_url": True
            }
        }
        
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    config = json.load(f)
                # Merge with defaults
                for key, value in default_config.items():
                    if key not in config:
                        config[key] = value
                    elif isinstance(value, dict):
                        for subkey, subvalue in value.items():
                            if subkey not in config[key]:
                                config[key][subkey] = subvalue
                return config
            else:
                # Save default config
                with open(self.config_path, 'w') as f:
                    json.dump(default_config, f, indent=2)
                logger.info(f"Created default Discord config at {self.config_path}")
                return default_config
        except Exception as e:
            logger.error(f"Error loading Discord config: {e}")
            return default_config
    
    def setup_bot_events(self):
        """Setup Discord bot event handlers"""
        
        @self.bot.event
        async def on_ready():
            logger.info(f"Discord bot logged in as {self.bot.user}")
            await self.bot.change_presence(
                activity=discord.Activity(
                    type=discord.ActivityType.watching,
                    name=self.config['discord'].get('activity', 'Streaming YouTube Content')
                ),
                status=discord.Status.online
            )
            
            # Auto-start streaming if configured
            if self.config['scheduler'].get('auto_start', False):
                await self.auto_start_streaming()
        
        @self.bot.event
        async def on_voice_state_update(member, before, after):
            """Handle voice state changes"""
            # Auto-join voice channels if configured
            if after.channel and before.channel != after.channel:
                await self.handle_voice_join(member, after.channel)
            
            # Handle voice leave
            if before.channel and after.channel != before.channel:
                await self.handle_voice_leave(member, before.channel)
        
        @self.bot.event
        async def on_message(message):
            """Handle messages (for rate limiting and command processing)"""
            if message.author == self.bot.user:
                return
            
            # Check if user is blacklisted
            if message.author.id in self.config['moderation'].get('blacklist_users', []):
                return
            
            await self.bot.process_commands(message)
    
    def setup_bot_commands(self):
        """Setup Discord bot commands"""
        
        @self.bot.command(name="join", aliases=["j"])
        @commands.has_permissions(connect=True, speak=True)
        async def join_voice(ctx, channel: Optional[discord.VoiceChannel] = None):
            """Join a voice channel and start streaming"""
            try:
                # Get target voice channel
                if channel:
                    voice_channel = channel
                elif ctx.author.voice:
                    voice_channel = ctx.author.voice.channel
                else:
                    await ctx.send("❌ You need to be in a voice channel or specify one!")
                    return
                
                # Check if already connected
                if ctx.guild.id in self.current_voice_clients:
                    client = self.current_voice_clients[ctx.guild.id]
                    if client.is_connected():
                        await ctx.send("🤖 Already connected to a voice channel!")
                        return
                
                # Connect to voice channel
                voice_client = await voice_channel.connect()
                
                # Configure voice client
                voice_client.deafen = self.config['discord']['voice_settings'].get('deafen', True)
                voice_client.mute = self.config['discord']['voice_settings'].get('mute', False)
                
                self.current_voice_clients[ctx.guild.id] = voice_client
                
                await ctx.send(f"🎬 Connected to {voice_channel.name}! Starting stream...")
                
                # Start streaming for this guild
                await self.start_guild_streaming(ctx.guild.id, voice_client)
                
            except discord.Forbidden:
                await ctx.send("❌ Missing permissions to join voice channels!")
            except Exception as e:
                logger.error(f"Error joining voice: {e}")
                await ctx.send(f"❌ Failed to join voice channel: {e}")
        
        @self.bot.command(name="leave", aliases=["l"])
        @commands.has_permissions(connect=True, speak=True)
        async def leave_voice(ctx):
            """Leave voice channel and stop streaming"""
            try:
                guild_id = ctx.guild.id
                
                if guild_id not in self.current_voice_clients:
                    await ctx.send("❌ Not connected to any voice channel!")
                    return
                
                # Stop streaming
                await self.stop_guild_streaming(guild_id)
                
                # Disconnect from voice
                voice_client = self.current_voice_clients[guild_id]
                await voice_client.disconnect()
                del self.current_voice_clients[guild_id]
                
                await ctx.send("👋 Disconnected from voice channel!")
                
            except Exception as e:
                logger.error(f"Error leaving voice: {e}")
                await ctx.send(f"❌ Failed to leave voice channel: {e}")
        
        @self.bot.command(name="play", aliases=["p"])
        @commands.has_permissions(connect=True, speak=True)
        async def play_command(ctx, *, query: str):
            """Play a specific YouTube video or URL"""
            try:
                if ctx.guild.id not in self.current_voice_clients:
                    await ctx.send("❌ Bot must be in a voice channel first! Use !join")
                    return
                
                # Search for video
                video_info = await self.search_youtube_video(query)
                if not video_info:
                    await ctx.send("❌ Could not find that video!")
                    return
                
                # Create audio source
                audio_source = await self.create_audio_source(video_info)
                if not audio_source:
                    await ctx.send("❌ Could not create audio source!")
                    return
                
                # Play in voice
                voice_client = self.current_voice_clients[ctx.guild.id]
                voice_client.play(audio_source, after=lambda e: logger.error(f"Playback error: {e}") if e else None)
                
                # Send now playing embed
                embed = discord.Embed(
                    title="🎵 Now Playing",
                    description=video_info['title'],
                    color=discord.Color.blue()
                )
                embed.add_field(name="Duration", value=f"{video_info['duration']//60}:{video_info['duration']%60:02d}")
                embed.add_field(name="Requested by", value=ctx.author.mention)
                if video_info.get('thumbnail'):
                    embed.set_thumbnail(url=video_info['thumbnail'])
                
                await ctx.send(embed=embed)
                
            except Exception as e:
                logger.error(f"Error in play command: {e}")
                await ctx.send(f"❌ Failed to play video: {e}")
        
        @self.bot.command(name="stop", aliases=["s"])
        @commands.has_permissions(connect=True, speak=True)
        async def stop_stream(ctx):
            """Stop current stream"""
            try:
                if ctx.guild.id not in self.current_voice_clients:
                    await ctx.send("❌ Not currently streaming!")
                    return
                
                voice_client = self.current_voice_clients[ctx.guild.id]
                voice_client.stop()
                
                await ctx.send("⏹️ Stopped streaming!")
                
            except Exception as e:
                logger.error(f"Error stopping stream: {e}")
                await ctx.send(f"❌ Failed to stop stream: {e}")
        
        @self.bot.command(name="pause", aliases=["pa"])
        @commands.has_permissions(connect=True, speak=True)
        async def pause_stream(ctx):
            """Pause current stream"""
            try:
                if ctx.guild.id not in self.current_voice_clients:
                    await ctx.send("❌ Not currently streaming!")
                    return
                
                voice_client = self.current_voice_clients[ctx.guild.id]
                if voice_client.is_playing():
                    voice_client.pause()
                    await ctx.send("⏸️ Paused streaming!")
                else:
                    await ctx.send("❌ Nothing is currently playing!")
                    
            except Exception as e:
                logger.error(f"Error pausing stream: {e}")
                await ctx.send(f"❌ Failed to pause stream: {e}")
        
        @self.bot.command(name="resume", aliases=["r"])
        @commands.has_permissions(connect=True, speak=True)
        async def resume_stream(ctx):
            """Resume paused stream"""
            try:
                if ctx.guild.id not in self.current_voice_clients:
                    await ctx.send("❌ Not currently streaming!")
                    return
                
                voice_client = self.current_voice_clients[ctx.guild.id]
                if voice_client.is_paused():
                    voice_client.resume()
                    await ctx.send("▶️ Resumed streaming!")
                else:
                    await ctx.send("❌ Stream is not paused!")
                    
            except Exception as e:
                logger.error(f"Error resuming stream: {e}")
                await ctx.send(f"❌ Failed to resume stream: {e}")
        
        @self.bot.command(name="volume", aliases=["v"])
        @commands.has_permissions(connect=True, speak=True)
        async def set_volume(ctx, volume: int):
            """Set volume (0-100)"""
            try:
                if ctx.guild.id not in self.current_voice_clients:
                    await ctx.send("❌ Not currently streaming!")
                    return
                
                if not 0 <= volume <= 100:
                    await ctx.send("❌ Volume must be between 0 and 100!")
                    return
                
                voice_client = self.current_voice_clients[ctx.guild.id]
                voice_client.source.volume = volume / 100
                
                await ctx.send(f"🔊 Volume set to {volume}%")
                
            except Exception as e:
                logger.error(f"Error setting volume: {e}")
                await ctx.send(f"❌ Failed to set volume: {e}")
        
        @self.bot.command(name="status", aliases=["st"])
        @commands.has_permissions(connect=True, speak=True)
        async def status_command(ctx):
            """Show current streaming status"""
            try:
                guild_id = ctx.guild.id
                status_embed = discord.Embed(
                    title="🎬 Discord Streamer Status",
                    color=discord.Color.blue()
                )
                
                if guild_id in self.current_voice_clients:
                    voice_client = self.current_voice_clients[guild_id]
                    if voice_client.is_connected():
                        channel = voice_client.channel
                        status_embed.add_field(
                            name="Status", 
                            value="🟢 Streaming", 
                            inline=True
                        )
                        status_embed.add_field(
                            name="Voice Channel", 
                            value=channel.name, 
                            inline=True
                        )
                        status_embed.add_field(
                            name="Members", 
                            value=str(len(channel.members)), 
                            inline=True
                        )
                        if voice_client.is_playing():
                            current = voice_client.source
                            if hasattr(current, 'title'):
                                status_embed.add_field(
                                    name="Current Song", 
                                    value=current.title[:50] + "..." if len(current.title) > 50 else current.title, 
                                    inline=False
                                )
                    else:
                        status_embed.add_field(name="Status", value="🔴 Disconnected", inline=True)
                else:
                    status_embed.add_field(name="Status", value="⚫ Not Connected", inline=True)
                
                # Show configured playlists
                playlists = self.config['youtube'].get('playlist_configs', [])
                enabled_playlists = [p for p in playlists if p.get('enabled', True)]
                
                if enabled_playlists:
                    playlist_text = "\n".join([f"• {p['name']} ({p['content_type']})" for p in enabled_playlists[:5]])
                    if len(enabled_playlists) > 5:
                        playlist_text += f"\n... and {len(enabled_playlists) - 5} more"
                    status_embed.add_field(name="Configured Playlists", value=playlist_text, inline=False)
                
                await ctx.send(embed=status_embed)
                
            except Exception as e:
                logger.error(f"Error showing status: {e}")
                await ctx.send(f"❌ Failed to show status: {e}")
        
        @self.bot.command(name="playlists", aliases=["pl"])
        @commands.has_permissions(manage_guild=True)
        async def list_playlists(ctx):
            """List all configured playlists"""
            try:
                playlists = self.config['youtube'].get('playlist_configs', [])
                
                embed = discord.Embed(
                    title="📋 Configured Playlists",
                    color=discord.Color.green()
                )
                
                for playlist in playlists:
                    status = "✅ Enabled" if playlist.get('enabled', True) else "❌ Disabled"
                    embed.add_field(
                        name=f"{playlist['name']}",
                        value=f"Type: {playlist['content_type']}\n"
                              f"Priority: {playlist['priority']}\n"
                              f"Status: {status}",
                        inline=True
                    )
                
                await ctx.send(embed=embed)
                
            except Exception as e:
                logger.error(f"Error listing playlists: {e}")
                await ctx.send(f"❌ Failed to list playlists: {e}")
        
        @self.bot.command(name="addplaylist", aliases=["ap"])
        @commands.has_permissions(manage_guild=True)
        async def add_playlist(ctx, name: str, playlist_id: str, content_type: str = "regular", 
                             priority: int = 5, weight: float = 1.0):
            """Add a new playlist configuration"""
            try:
                new_playlist = {
                    "name": name,
                    "playlist_id": playlist_id,
                    "content_type": content_type,
                    "priority": priority,
                    "weight": weight,
                    "min_interval_minutes": 0,
                    "max_consecutive": 5,
                    "enabled": True,
                    "voice_channel_id": "",
                    "auto_join": False
                }
                
                self.config['youtube']['playlist_configs'].append(new_playlist)
                
                # Save config
                with open(self.config_path, 'w') as f:
                    json.dump(self.config, f, indent=2)
                
                await ctx.send(f"✅ Added playlist: {name}")
                
            except Exception as e:
                logger.error(f"Error adding playlist: {e}")
                await ctx.send(f"❌ Failed to add playlist: {e}")
        
        @self.bot.command(name="help", aliases=["h"])
        async def help_command(ctx):
            """Show help information"""
            help_embed = discord.Embed(
                title="🎬 Discord YouTube Streamer",
                description="Commands for controlling the streaming bot",
                color=discord.Color.blue()
            )
            
            help_embed.add_field(
                name="🎵 Music Controls",
                value="`!join [channel]` - Join voice channel\n"
                      "`!leave` - Leave voice channel\n"
                      "`!play <search/url>` - Play YouTube video\n"
                      "`!stop` - Stop streaming\n"
                      "`!pause` - Pause stream\n"
                      "`!resume` - Resume stream\n"
                      "`!volume <0-100>` - Set volume",
                inline=False
            )
            
            help_embed.add_field(
                name="📋 Playlist Management",
                value="`!status` - Show streaming status\n"
                      "`!playlists` - List configured playlists\n"
                      "`!addplaylist <name> <id> <type> [priority] [weight]` - Add playlist",
                inline=False
            )
            
            help_embed.add_field(
                name="ℹ️ Information",
                value="`!help` - Show this help",
                inline=False
            )
            
            help_embed.add_field(
                name="📝 Link Submissions",
                value="`!submit <url/search>` - Submit YouTube link or search\n"
                      "`!requests` - View your pending submissions\n"
                      "`!submissions` - View all pending submissions (mod)\n"
                      "`!approve <id> [playlist]` - Approve submission (mod)\n"
                      "`!reject <id> [reason]` - Reject submission (mod)\n"
                      "`!cancel <id>` - Cancel your submission",
                inline=False
            )
            
            await ctx.send(embed=help_embed)
        
        @self.bot.command(name="nowplaying", aliases=["np"])
        @commands.has_permissions(connect=True)
        async def now_playing(ctx):
            """Show current playing video"""
            try:
                if ctx.guild.id not in self.current_voice_clients:
                    await ctx.send("❌ Not currently streaming!")
                    return
                
                voice_client = self.current_voice_clients[ctx.guild.id]
                if not voice_client.is_playing():
                    await ctx.send("❌ Nothing is currently playing!")
                    return
                
                current = voice_client.source
                if hasattr(current, 'title'):
                    embed = discord.Embed(
                        title="🎵 Now Playing",
                        description=current.title,
                        color=discord.Color.green()
                    )
                    embed.add_field(name="Requested by", value=ctx.author.mention)
                    await ctx.send(embed=embed)
                else:
                    await ctx.send("🎵 Currently streaming content...")
                    
            except Exception as e:
                logger.error(f"Error showing now playing: {e}")
                await ctx.send(f"❌ Failed to show now playing: {e}")
        
        @self.bot.command(name="submit", aliases=["add"])
        async def submit_link(ctx, *, query: str):
            """Submit a YouTube link or search term"""
            try:
                # Check if submissions are enabled
                if not self.config['submissions'].get('enabled', True):
                    await ctx.send("❌ Link submissions are currently disabled!")
                    return
                
                # Check cooldown
                user_id = str(ctx.author.id)
                if user_id in self.submission_rates:
                    time_since_last = time.time() - self.submission_rates[user_id]
                    cooldown = self.config['submissions'].get('cooldown_minutes', 5) * 60
                    if time_since_last < cooldown:
                        remaining = int((cooldown - time_since_last) / 60)
                        await ctx.send(f"❌ Please wait {remaining} more minutes before submitting another link!")
                        return
                
                # Check pending submissions limit
                guild_id = str(ctx.guild.id)
                if guild_id not in self.pending_submissions:
                    self.pending_submissions[guild_id] = []
                
                user_pending = [s for s in self.pending_submissions[guild_id] 
                              if s['submitter_id'] == user_id and s['status'] == 'pending']
                max_pending = self.config['submissions'].get('max_pending_per_user', 3)
                
                if len(user_pending) >= max_pending:
                    await ctx.send(f"❌ You can only have {max_pending} pending submissions at once!")
                    return
                
                # Process the submission
                submission_id = str(int(time.time() * 1000))  # timestamp-based ID
                
                # Check if it's a URL or search query
                if 'youtube.com' in query or 'youtu.be' in query:
                    # It's a URL
                    video_info = await self.search_youtube_video(query)
                    if not video_info:
                        await ctx.send("❌ Could not find that video! Please check the URL.")
                        return
                else:
                    # It's a search query
                    if not self.config['submissions'].get('allow_search_submission', True):
                        await ctx.send("❌ Search submissions are not allowed! Please submit a direct YouTube URL.")
                        return
                    
                    video_info = await self.search_youtube_video(query)
                    if not video_info:
                        await ctx.send("❌ Could not find any videos with that search term!")
                        return
                    
                    # Extract just the title for search submissions
                    video_info['url'] = query  # Store original search for later resolution
                
                # Create submission
                submission = {
                    'id': submission_id,
                    'guild_id': guild_id,
                    'submitter_id': user_id,
                    'submitter_name': ctx.author.display_name,
                    'url': video_info['url'],
                    'title': video_info['title'][:self.config['submissions'].get('max_title_length', 100)],
                    'duration': video_info['duration'],
                    'thumbnail': video_info.get('thumbnail', ''),
                    'status': 'pending',
                    'submitted_at': datetime.utcnow(),
                    'approved_for_playlist': None
                }
                
                # Save to database
                db_session = self.Session()
                db_submission = UserSubmission(
                    id=submission_id,
                    guild_id=guild_id,
                    submitter_id=user_id,
                    submitter_name=ctx.author.display_name,
                    url=video_info['url'],
                    title=submission['title'],
                    duration=video_info['duration'],
                    thumbnail=video_info.get('thumbnail', ''),
                    status='pending'
                )
                db_session.add(db_submission)
                db_session.commit()
                db_session.close()
                
                # Add to pending queue
                self.pending_submissions[guild_id].append(submission)
                
                # Update submission rate
                self.submission_rates[user_id] = time.time()
                
                # Send confirmation
                auto_approve = self.config['submissions'].get('auto_approve', False)
                if auto_approve:
                    await self.auto_approve_submission(submission, ctx.guild)
                    await ctx.send(f"✅ Link submitted and auto-approved: {submission['title']}")
                else:
                    await ctx.send(f"✅ Link submitted! **ID: {submission_id}**. Awaiting moderation approval.")
                    
                    # Notify moderators if any are online
                    await self.notify_moderators_of_submission(ctx.guild, submission)
                
            except Exception as e:
                logger.error(f"Error submitting link: {e}")
                await ctx.send(f"❌ Failed to submit link: {e}")
        
        @self.bot.command(name="requests")
        async def view_requests(ctx):
            """View your pending submissions"""
            try:
                user_id = str(ctx.author.id)
                guild_id = str(ctx.guild.id)
                
                if guild_id not in self.pending_submissions:
                    await ctx.send("📝 You have no submissions!")
                    return
                
                user_pending = [s for s in self.pending_submissions[guild_id] 
                              if s['submitter_id'] == user_id and s['status'] == 'pending']
                
                if not user_pending:
                    await ctx.send("📝 You have no pending submissions!")
                    return
                
                embed = discord.Embed(
                    title="📝 Your Pending Submissions",
                    color=discord.Color.blue()
                )
                
                for i, submission in enumerate(user_pending[:10]):  # Show max 10
                    duration_str = f"{submission['duration']//60}:{submission['duration']%60:02d}" if submission['duration'] > 0 else "Unknown"
                    embed.add_field(
                        name=f"#{i+1} - {submission['title']}",
                        value=f"ID: `{submission['id']}`\nDuration: {duration_str}\nStatus: Pending",
                        inline=True
                    )
                
                await ctx.send(embed=embed)
                
            except Exception as e:
                logger.error(f"Error viewing requests: {e}")
                await ctx.send(f"❌ Failed to view requests: {e}")
        
        @self.bot.command(name="submissions")
        @commands.has_permissions(manage_guild=True)
        async def view_all_submissions(ctx):
            """View all pending submissions (moderators only)"""
            try:
                guild_id = str(ctx.guild.id)
                
                if guild_id not in self.pending_submissions:
                    await ctx.send("📝 No pending submissions!")
                    return
                
                pending_submissions = [s for s in self.pending_submissions[guild_id] 
                                     if s['status'] == 'pending']
                
                if not pending_submissions:
                    await ctx.send("📝 No pending submissions!")
                    return
                
                embed = discord.Embed(
                    title="📝 Pending Submissions",
                    color=discord.Color.orange()
                )
                
                for i, submission in enumerate(pending_submissions[:10]):  # Show max 10
                    submitter = submission['submitter_name']
                    duration_str = f"{submission['duration']//60}:{submission['duration']%60:02d}" if submission['duration'] > 0 else "Unknown"
                    embed.add_field(
                        name=f"#{i+1} - {submission['title']}",
                        value=f"ID: `{submission['id']}`\nBy: {submitter}\nDuration: {duration_str}\n"
                              f"Use `!approve {submission['id']}` or `!reject {submission['id']}`",
                        inline=False
                    )
                
                if len(pending_submissions) > 10:
                    embed.set_footer(text=f"... and {len(pending_submissions) - 10} more submissions")
                
                await ctx.send(embed=embed)
                
            except Exception as e:
                logger.error(f"Error viewing submissions: {e}")
                await ctx.send(f"❌ Failed to view submissions: {e}")
        
        @self.bot.command(name="approve")
        @commands.has_permissions(manage_guild=True)
        async def approve_submission(ctx, submission_id: str, playlist_name: str = None):
            """Approve a submission"""
            try:
                guild_id = str(ctx.guild.id)
                
                if guild_id not in self.pending_submissions:
                    await ctx.send("❌ No submissions found!")
                    return
                
                # Find submission
                submission = None
                for sub in self.pending_submissions[guild_id]:
                    if sub['id'] == submission_id and sub['status'] == 'pending':
                        submission = sub
                        break
                
                if not submission:
                    await ctx.send(f"❌ Submission `{submission_id}` not found or already processed!")
                    return
                
                # Update submission
                submission['status'] = 'approved'
                submission['reviewed_at'] = datetime.utcnow()
                submission['reviewed_by'] = ctx.author.display_name
                submission['approved_for_playlist'] = playlist_name or 'default'
                
                # Update database
                db_session = self.Session()
                db_submission = db_session.query(UserSubmission).filter_by(id=submission_id).first()
                if db_submission:
                    db_submission.status = 'approved'
                    db_submission.reviewed_at = datetime.utcnow()
                    db_submission.reviewed_by = ctx.author.display_name
                    db_submission.approved_for_playlist = playlist_name or 'default'
                    db_session.commit()
                db_session.close()
                
                # Add to content queue
                video_info = {
                    'title': submission['title'],
                    'duration': submission['duration'],
                    'url': submission['url'],
                    'thumbnail': submission['thumbnail'],
                    'video_id': f"user_submission_{submission_id}"
                }
                
                playlist_key = submission['approved_for_playlist']
                if playlist_key not in self.content_queues:
                    self.content_queues[playlist_key] = []
                self.content_queues[playlist_key].append(video_info)
                
                # Notify submitter
                submitter = ctx.guild.get_member(int(submission['submitter_id']))
                if submitter:
                    try:
                        await submitter.send(f"🎉 Your submission has been approved and added to the playlist: {submission['title']}")
                    except:
                        pass  # User might have DMs disabled
                
                await ctx.send(f"✅ Approved submission `{submission_id}`: {submission['title']}")
                
            except Exception as e:
                logger.error(f"Error approving submission: {e}")
                await ctx.send(f"❌ Failed to approve submission: {e}")
        
        @self.bot.command(name="reject")
        @commands.has_permissions(manage_guild=True)
        async def reject_submission(ctx, submission_id: str, *, reason: str = "No reason provided"):
            """Reject a submission"""
            try:
                guild_id = str(ctx.guild.id)
                
                if guild_id not in self.pending_submissions:
                    await ctx.send("❌ No submissions found!")
                    return
                
                # Find submission
                submission = None
                for sub in self.pending_submissions[guild_id]:
                    if sub['id'] == submission_id and sub['status'] == 'pending':
                        submission = sub
                        break
                
                if not submission:
                    await ctx.send(f"❌ Submission `{submission_id}` not found or already processed!")
                    return
                
                # Update submission
                submission['status'] = 'rejected'
                submission['reviewed_at'] = datetime.utcnow()
                submission['reviewed_by'] = ctx.author.display_name
                submission['review_notes'] = reason
                
                # Update database
                db_session = self.Session()
                db_submission = db_session.query(UserSubmission).filter_by(id=submission_id).first()
                if db_submission:
                    db_submission.status = 'rejected'
                    db_submission.reviewed_at = datetime.utcnow()
                    db_submission.reviewed_by = ctx.author.display_name
                    db_submission.review_notes = reason
                    db_session.commit()
                db_session.close()
                
                # Notify submitter
                submitter = ctx.guild.get_member(int(submission['submitter_id']))
                if submitter:
                    try:
                        await submitter.send(f"❌ Your submission was rejected: {submission['title']}\nReason: {reason}")
                    except:
                        pass  # User might have DMs disabled
                
                await ctx.send(f"❌ Rejected submission `{submission_id}`: {submission['title']}")
                
            except Exception as e:
                logger.error(f"Error rejecting submission: {e}")
                await ctx.send(f"❌ Failed to reject submission: {e}")
        
        @self.bot.command(name="cancel")
        async def cancel_submission(ctx, submission_id: str):
            """Cancel your own submission"""
            try:
                user_id = str(ctx.author.id)
                guild_id = str(ctx.guild.id)
                
                if guild_id not in self.pending_submissions:
                    await ctx.send("❌ No submissions found!")
                    return
                
                # Find submission
                submission = None
                for i, sub in enumerate(self.pending_submissions[guild_id]):
                    if (sub['id'] == submission_id and 
                        sub['submitter_id'] == user_id and 
                        sub['status'] == 'pending'):
                        submission = sub
                        break
                
                if not submission:
                    await ctx.send(f"❌ Submission `{submission_id}` not found or not yours!")
                    return
                
                # Update submission
                submission['status'] = 'cancelled'
                submission['cancelled_at'] = datetime.utcnow()
                submission['cancelled_by'] = ctx.author.display_name
                
                # Update database
                db_session = self.Session()
                db_submission = db_session.query(UserSubmission).filter_by(id=submission_id).first()
                if db_submission:
                    db_submission.status = 'cancelled'
                    db_session.commit()
                db_session.close()
                
                await ctx.send(f"✅ Cancelled submission `{submission_id}`: {submission['title']}")
                
            except Exception as e:
                logger.error(f"Error cancelling submission: {e}")
                await ctx.send(f"❌ Failed to cancel submission: {e}")
    
    async def handle_voice_join(self, member, channel):
        """Handle member joining voice channel"""
        # Auto-join configured channels
        for playlist_config in self.config['youtube'].get('playlist_configs', []):
            if (playlist_config.get('auto_join', False) and 
                str(channel.id) == playlist_config.get('voice_channel_id', '')):
                
                try:
                    # Don't join if already connected
                    if member.guild.id in self.current_voice_clients:
                        continue
                    
                    # Join the channel
                    voice_client = await channel.connect()
                    voice_client.deafen = self.config['discord']['voice_settings'].get('deafen', True)
                    voice_client.mute = self.config['discord']['voice_settings'].get('mute', False)
                    
                    self.current_voice_clients[member.guild.id] = voice_client
                    
                    # Start streaming
                    await self.start_guild_streaming(member.guild.id, voice_client)
                    
                    logger.info(f"Auto-joined voice channel {channel.name} for guild {member.guild.id}")
                    
                except Exception as e:
                    logger.error(f"Error auto-joining voice: {e}")
    
    async def handle_voice_leave(self, member, channel):
        """Handle member leaving voice channel"""
        # Auto-leave if configured and no members left
        if self.config['discord']['voice_settings'].get('auto_leave', True):
            guild_id = member.guild.id
            
            if guild_id in self.current_voice_clients:
                voice_client = self.current_voice_clients[guild_id]
                if voice_client.channel == channel:
                    # Check if any members left (excluding bot)
                    members_in_channel = [m for m in channel.members if not m.bot]
                    if len(members_in_channel) == 0:
                        # Leave the channel
                        await self.stop_guild_streaming(guild_id)
                        await voice_client.disconnect()
                        del self.current_voice_clients[guild_id]
                        
                        logger.info(f"Auto-left voice channel {channel.name} - no members")
    
    async def start_guild_streaming(self, guild_id: str, voice_client):
        """Start streaming to a guild's voice channel"""
        try:
            # Load playlists
            await self.load_all_playlists()
            
            # Create streaming session
            session = DiscordStreamSession(
                id=str(int(time.time())),
                guild_id=str(guild_id),
                channel_id=str(voice_client.channel.id),
                voice_channel_id=str(voice_client.channel.id),
                status='streaming'
            )
            
            db_session = self.Session()
            db_session.add(session)
            db_session.commit()
            
            # Start streaming loop
            asyncio.create_task(self.streaming_loop(guild_id, voice_client))
            
        except Exception as e:
            logger.error(f"Error starting guild streaming: {e}")
    
    async def stop_guild_streaming(self, guild_id: str):
        """Stop streaming to a guild"""
        try:
            # Stop current player
            if guild_id in self.current_voice_clients:
                voice_client = self.current_voice_clients[guild_id]
                if voice_client.is_playing():
                    voice_client.stop()
            
            # Update database
            db_session = self.Session()
            session = db_session.query(DiscordStreamSession).filter(
                DiscordStreamSession.guild_id == str(guild_id),
                DiscordStreamSession.status == 'streaming'
            ).first()
            
            if session:
                session.status = 'stopped'
                session.end_time = datetime.utcnow()
                db_session.commit()
            
            db_session.close()
            
            # Cancel streaming task
            if guild_id in self.current_players:
                del self.current_players[guild_id]
            
        except Exception as e:
            logger.error(f"Error stopping guild streaming: {e}")
    
    async def search_youtube_video(self, query: str) -> Optional[Dict]:
        """Search for YouTube video"""
        try:
            # Use yt-dlp to search
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': False,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # If it's a URL, extract directly
                if 'youtube.com' in query or 'youtu.be' in query:
                    info = ydl.extract_info(query, download=False)
                else:
                    # Search for videos
                    search_query = f"ytsearch5:{query}"
                    info = ydl.extract_info(search_query, download=False)
                    
                    if 'entries' in info and info['entries']:
                        info = info['entries'][0]  # Take first result
                    else:
                        return None
                
                return {
                    'title': info.get('title', 'Unknown'),
                    'duration': info.get('duration', 0),
                    'url': info.get('webpage_url', query),
                    'thumbnail': info.get('thumbnail', ''),
                    'extractor': info.get('extractor', 'youtube')
                }
        
        except Exception as e:
            logger.error(f"Error searching YouTube: {e}")
            return None
    
    async def create_audio_source(self, video_info: Dict) -> Optional[discord.FFmpegPCMAudio]:
        """Create Discord audio source from video info"""
        try:
            # Download audio with yt-dlp
            output_template = "temp_audio_%(id)s.%(ext)s"
            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': output_template,
                'quiet': True,
                'no_warnings': True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Download the audio
                info = ydl.extract_info(video_info['url'], download=True)
                filename = ydl.prepare_filename(info)
                
                # Convert to Discord-compatible format
                audio_source = discord.FFmpegPCMAudio(filename, method='pipe')
                
                # Add title attribute for tracking
                audio_source.title = video_info['title']
                
                return audio_source
        
        except Exception as e:
            logger.error(f"Error creating audio source: {e}")
            return None
    
    async def load_all_playlists(self):
        """Load all configured playlists"""
        logger.info("Loading Discord playlist configurations...")
        
        for playlist_config_dict in self.config['youtube'].get('playlist_configs', []):
            if not playlist_config_dict.get('enabled', True):
                continue
            
            try:
                config = DiscordPlaylistConfig(**playlist_config_dict)
                
                if config.playlist_id:
                    videos = await self.fetch_playlist_videos(config)
                    self.content_queues[config.content_type] = videos
                    logger.info(f"Loaded {len(videos)} videos for {config.content_type}")
                else:
                    # Generate auto content
                    videos = self.generate_auto_content(config)
                    self.content_queues[config.content_type] = videos
                    logger.info(f"Generated {len(videos)} auto videos for {config.content_type}")
                
                # Initialize tracking
                self.last_content_play[config.content_type] = datetime.min
                self.consecutive_count[config.content_type] = 0
                
            except Exception as e:
                logger.error(f"Error loading playlist {config.name}: {e}")
    
    async def fetch_playlist_videos(self, config: DiscordPlaylistConfig) -> List[Dict]:
        """Fetch videos from YouTube playlist"""
        videos = []
        
        try:
            youtube = googleapiclient.discovery.build(
                'youtube', 'v3',
                developerKey=self.config['youtube'].get('api_key', '')
            )
            
            next_page_token = None
            while True:
                request = youtube.playlistItems().list(
                    part='snippet,contentDetails',
                    playlistId=config.playlist_id,
                    maxResults=50,
                    pageToken=next_page_token
                )
                
                response = request.execute()
                
                for item in response.get('items', []):
                    snippet = item['snippet']
                    video_id = snippet['resourceId']['videoId']
                    
                    # Get video duration
                    video_request = youtube.videos().list(
                        part='contentDetails',
                        id=video_id
                    )
                    video_response = video_request.execute()
                    
                    if video_response['items']:
                        duration_str = video_response['items'][0]['contentDetails']['duration']
                        duration = self.parse_iso8601_duration(duration_str)
                        
                        video_info = {
                            'title': snippet['title'],
                            'duration': duration,
                            'url': f"https://www.youtube.com/watch?v={video_id}",
                            'thumbnail': snippet.get('thumbnails', {}).get('high', {}).get('url', ''),
                            'video_id': video_id
                        }
                        videos.append(video_info)
                
                next_page_token = response.get('nextPageToken')
                if not next_page_token:
                    break
        
        except Exception as e:
            logger.error(f"Error fetching playlist videos: {e}")
        
        return videos
    
    def generate_auto_content(self, config: DiscordPlaylistConfig) -> List[Dict]:
        """Generate automatic content for non-playlist types"""
        videos = []
        
        if config.content_type == 'advertisement':
            auto_ads = [
                {
                    'title': 'Subscribe to our channel!',
                    'duration': 30,
                    'content': 'Don\'t forget to subscribe for more awesome content!'
                },
                {
                    'title': 'Visit our website',
                    'duration': 45,
                    'content': 'Check out our website for exclusive content and merchandise!'
                },
                {
                    'title': 'Follow us on social media',
                    'duration': 20,
                    'content': 'Follow us on social media for behind-the-scenes content!'
                }
            ]
            
            for i, ad in enumerate(auto_ads):
                video_info = {
                    'title': ad['title'],
                    'duration': ad['duration'],
                    'url': f"data:audio/generated_ad_{i}",
                    'thumbnail': '',
                    'video_id': f"generated_ad_{i}"
                }
                videos.append(video_info)
        
        return videos
    
    def parse_iso8601_duration(self, duration_str: str) -> int:
        """Parse ISO 8601 duration to seconds"""
        import re
        
        match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', duration_str)
        if not match:
            return 0
        
        hours = int(match.group(1) or 0)
        minutes = int(match.group(2) or 0)
        seconds = int(match.group(3) or 0)
        
        return hours * 3600 + minutes * 60 + seconds
    
    async def streaming_loop(self, guild_id: str, voice_client):
        """Main streaming loop for a guild"""
        session_id = str(int(time.time()))
        
        try:
            while (guild_id in self.current_voice_clients and 
                   voice_client.is_connected() and
                   voice_client.channel.members):  # Continue while members are in channel
                
                # Select next video
                video = self.select_next_video()
                if not video:
                    logger.warning(f"No videos available for guild {guild_id}")
                    break
                
                # Create audio source
                audio_source = await self.create_audio_source(video)
                if not audio_source:
                    logger.error(f"Failed to create audio source for {video['title']}")
                    continue
                
                # Play in voice
                voice_client.play(audio_source, after=lambda e: logger.error(f"Playback error: {e}") if e else None)
                
                # Update database
                db_session = self.Session()
                session = db_session.query(DiscordStreamSession).filter(
                    DiscordStreamSession.guild_id == str(guild_id),
                    DiscordStreamSession.status == 'streaming'
                ).first()
                
                if session:
                    session.current_video = video['video_id']
                    session.total_videos_played += 1
                    session.discord_members = len(voice_client.channel.members)
                    db_session.commit()
                
                db_session.close()
                
                # Wait for playback to complete
                while voice_client.is_playing():
                    await asyncio.sleep(1)
                
                # Small delay between videos
                await asyncio.sleep(2)
        
        except Exception as e:
            logger.error(f"Error in streaming loop for guild {guild_id}: {e}")
        
        finally:
            # Clean up
            if guild_id in self.current_players:
                del self.current_players[guild_id]
    
    def select_next_video(self) -> Optional[Dict]:
        """Select next video using intelligent scheduling"""
        if not self.content_queues:
            logger.warning("No content loaded")
            return None
        
        candidates = []
        
        # Gather all available videos
        all_videos = []
        for content_type, videos in self.content_queues.items():
            all_videos.extend([(video, content_type) for video in videos])
        
        if not all_videos:
            return None
        
        # Simple random selection with some weighting
        # You can enhance this with more sophisticated scheduling logic
        selected_video, content_type = random.choice(all_videos)
        
        # Update tracking
        self.consecutive_count[content_type] = self.consecutive_count.get(content_type, 0) + 1
        self.last_content_play[content_type] = datetime.now()
        
        # Reset consecutive counts for other types
        for ct in self.consecutive_count:
            if ct != content_type:
                self.consecutive_count[ct] = 0
        
        return selected_video
    
    async def auto_start_streaming(self):
        """Auto-start streaming to configured voice channels"""
        try:
            for playlist_config in self.config['youtube'].get('playlist_configs', []):
                if (playlist_config.get('auto_join', False) and 
                    playlist_config.get('voice_channel_id', '')):
                    
                    # Find the guild and voice channel
                    for guild in self.bot.guilds:
                        voice_channel = guild.get_channel(int(playlist_config['voice_channel_id']))
                        if voice_channel and isinstance(voice_channel, discord.VoiceChannel):
                            try:
                                voice_client = await voice_channel.connect()
                                voice_client.deafen = self.config['discord']['voice_settings'].get('deafen', True)
                                voice_client.mute = self.config['discord']['voice_settings'].get('mute', False)
                                
                                self.current_voice_clients[guild.id] = voice_client
                                
                                # Start streaming
                                await self.start_guild_streaming(guild.id, voice_client)
                                
                                logger.info(f"Auto-started streaming in {voice_channel.name}")
                                
                            except Exception as e:
                                logger.error(f"Error auto-starting stream: {e}")
        
        except Exception as e:
            logger.error(f"Error in auto-start streaming: {e}")
    
    async def auto_approve_submission(self, submission: Dict, guild):
        """Automatically approve a submission"""
        try:
            submission['status'] = 'approved'
            submission['reviewed_at'] = datetime.utcnow()
            submission['reviewed_by'] = 'System'
            submission['approved_for_playlist'] = 'default'
            
            # Add to content queue
            video_info = {
                'title': submission['title'],
                'duration': submission['duration'],
                'url': submission['url'],
                'thumbnail': submission['thumbnail'],
                'video_id': f"auto_approved_{submission['id']}"
            }
            
            playlist_key = 'default'
            if playlist_key not in self.content_queues:
                self.content_queues[playlist_key] = []
            self.content_queues[playlist_key].append(video_info)
            
            # Update database
            db_session = self.Session()
            db_submission = db_session.query(UserSubmission).filter_by(id=submission['id']).first()
            if db_submission:
                db_submission.status = 'approved'
                db_submission.reviewed_at = datetime.utcnow()
                db_submission.reviewed_by = 'System'
                db_submission.approved_for_playlist = 'default'
                db_session.commit()
            db_session.close()
            
        except Exception as e:
            logger.error(f"Error auto-approving submission: {e}")
    
    async def notify_moderators_of_submission(self, guild, submission: Dict):
        """Notify online moderators of new submission"""
        try:
            # Find moderators (users with manage_guild permission)
            moderators = []
            for member in guild.members:
                if member.guild_permissions.manage_guild and not member.bot:
                    moderators.append(member)
            
            if not moderators:
                return
            
            # Create notification embed
            embed = discord.Embed(
                title="📝 New Link Submission",
                description=f"**{submission['title']}**",
                color=discord.Color.blue()
            )
            embed.add_field(name="Submitted by", value=submission['submitter_name'])
            embed.add_field(name="Submission ID", value=f"`{submission['id']}`")
            
            if submission['duration'] > 0:
                duration_str = f"{submission['duration']//60}:{submission['duration']%60:02d}"
                embed.add_field(name="Duration", value=duration_str)
            
            embed.add_field(name="Action", value="Use `!approve` or `!reject` to review")
            
            # Send notifications to online moderators
            for moderator in moderators:
                if moderator.status == discord.Status.online:
                    try:
                        await moderator.send(embed=embed)
                    except:
                        pass  # User might have DMs disabled
                        
        except Exception as e:
            logger.error(f"Error notifying moderators: {e}")
    
    async def cleanup_old_submissions(self):
        """Clean up old submissions (run periodically)"""
        try:
            cutoff_time = datetime.utcnow() - timedelta(days=7)  # Keep for 7 days
            
            db_session = self.Session()
            old_submissions = db_session.query(UserSubmission).filter(
                UserSubmission.submitted_at < cutoff_time,
                UserSubmission.status.in_(['approved', 'rejected', 'cancelled'])
            ).all()
            
            for submission in old_submissions:
                db_session.delete(submission)
            
            db_session.commit()
            db_session.close()
            
            logger.info(f"Cleaned up {len(old_submissions)} old submissions")
            
        except Exception as e:
            logger.error(f"Error cleaning up submissions: {e}")
    
    def run_bot(self):
        """Run the Discord bot"""
        if not self.config['discord']['token']:
            logger.error("Discord bot token not configured!")
            return
        
        try:
            self.bot.run(self.config['discord']['token'])
        except Exception as e:
            logger.error(f"Error running Discord bot: {e}")


def main():
    """Main entry point"""
    streamer = DiscordMultiPlaylistStreamer()
    
    # Create necessary directories
    Path("temp").mkdir(exist_ok=True)
    Path("logs").mkdir(exist_ok=True)
    
    logger.info("Starting Discord Multi-Playlist Streamer...")
    streamer.run_bot()


if __name__ == "__main__":
    main()