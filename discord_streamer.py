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
    votes = Column(Integer, default=0)  # community voting
    voter_ids = Column(Text)  # JSON array of user IDs who voted
    category = Column(String, default='general')  # submission category
    quality_score = Column(Float, default=0.0)  # AI quality assessment
    moderation_flags = Column(Text)  # JSON flags for moderation

class SubmissionVote(Base):
    __tablename__ = 'submission_votes'
    
    id = Column(String, primary_key=True)
    submission_id = Column(String, index=True)
    voter_id = Column(String)
    voter_name = Column(String)
    vote_type = Column(String)  # upvote, downvote
    voted_at = Column(DateTime, default=datetime.utcnow)

class BotHealth(Base):
    __tablename__ = 'bot_health'
    
    id = Column(String, primary_key=True)
    guild_id = Column(String, index=True)
    uptime = Column(Float)
    total_commands = Column(Integer, default=0)
    total_submissions = Column(Integer, default=0)
    total_videos_streamed = Column(Integer, default=0)
    errors_count = Column(Integer, default=0)
    last_error = Column(Text)
    memory_usage = Column(Float)
    cpu_usage = Column(Float)
    recorded_at = Column(DateTime, default=datetime.utcnow)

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
        
        # Enhanced features
        self.cache = {}  # Simple in-memory cache
        self.command_stats = {}  # command usage statistics
        self.health_monitor = {}  # guild_id -> health data
        self.rate_limiters = {}  # per-user rate limiting
        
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
        self.setup_ui_components()
    
    def setup_ui_components(self):
        """Setup interactive UI components"""
        
        # Submission Modal
        class SubmissionModal(discord.ui.Modal, title="Submit YouTube Link"):
            link_input = discord.ui.TextInput(
                label="YouTube URL or Search",
                placeholder="https://youtube.com/watch?v=... or search terms",
                style=discord.TextStyle.paragraph,
                required=True,
                max_length=500
            )
            
            async def callback(self, interaction: discord.Interaction):
                try:
                    await self.view.process_submission(interaction, self.link_input.value)
                except Exception as e:
                    await interaction.response.send_message(f"❌ Error processing submission: {e}", ephemeral=True)
        
        # Submission Buttons View
        class SubmissionView(discord.ui.View):
            def __init__(self, streamer):
                super().__init__(timeout=300)  # 5 minute timeout
                self.streamer = streamer
            
            @discord.ui.button(label="📝 Submit Link", style=discord.ButtonStyle.primary, emoji="📝")
            async def submit_button(self, interaction: discord.Interaction, button: discord.ui.Button):
                modal = SubmissionModal()
                modal.view = self
                await interaction.response.send_modal(modal)
            
            @discord.ui.button(label="📋 My Requests", style=discord.ButtonStyle.secondary, emoji="📋")
            async def my_requests_button(self, interaction: discord.Interaction, button: discord.ui.Button):
                await self.streamer.show_user_requests(interaction)
            
            @discord.ui.button(label="📊 Stats", style=discord.ButtonStyle.secondary, emoji="📊")
            async def stats_button(self, interaction: discord.Interaction, button: discord.ui.Button):
                await self.streamer.show_submission_stats(interaction)
        
        # Moderation View
        class ModerationView(discord.ui.View):
            def __init__(self, streamer, submissions):
                super().__init__(timeout=600)  # 10 minute timeout
                self.streamer = streamer
                self.submissions = submissions
            
            @discord.ui.select(
                placeholder="Select a submission to moderate...",
                options=[
                    discord.SelectOption(
                        label=f"#{i+1}: {sub['title'][:50]}...",
                        value=sub['id'],
                        description=f"By {sub['submitter_name']} | {sub['status']}"
                    ) for i, sub in enumerate(submissions[:10])
                ]
            )
            async def submission_select(self, interaction: discord.Interaction, select: discord.ui.Select):
                submission_id = select.values[0]
                await self.streamer.show_submission_details(interaction, submission_id)
        
        # Approval Modal
        class ApprovalModal(discord.ui.Modal, title="Approve Submission"):
            playlist_input = discord.ui.TextInput(
                label="Playlist Name",
                placeholder="default, music, etc.",
                required=False,
                max_length=50
            )
            
            async def callback(self, interaction: discord.Interaction):
                try:
                    submission_id = self.view.submission_id
                    playlist = self.playlist_input.value or "default"
                    await self.view.streamer.approve_submission_command(interaction, submission_id, playlist)
                except Exception as e:
                    await interaction.response.send_message(f"❌ Error approving submission: {e}", ephemeral=True)
        
        # Store UI components
        self.ui_components = {
            'SubmissionView': SubmissionView,
            'ModerationView': ModerationView,
            'SubmissionModal': SubmissionModal,
            'ApprovalModal': ApprovalModal
        }
    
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
        async def submit_link(ctx, *, query: str = None):
            """Submit a YouTube link or search term"""
            try:
                # Check if submissions are enabled
                if not self.config['submissions'].get('enabled', True):
                    await ctx.send("❌ Link submissions are currently disabled!")
                    return
                
                # Check rate limiting
                if not self.check_rate_limit(str(ctx.author.id)):
                    remaining = await self.get_rate_limit_remaining(str(ctx.author.id))
                    await ctx.send(f"❌ Rate limit exceeded! Try again in {remaining} seconds.")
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
                
                # If no query provided, show interactive UI
                if not query:
                    view = self.ui_components['SubmissionView'](self)
                    embed = discord.Embed(
                        title="📝 Submit YouTube Link",
                        description="Click the button below to submit a YouTube link or search for content",
                        color=discord.Color.blue()
                    )
                    embed.add_field(
                        name="📋 What you can submit:",
                        value="• Direct YouTube URLs\n• Search terms for video discovery\n• Video titles and artists",
                        inline=False
                    )
                    embed.add_field(
                        name="⏱️ Guidelines:",
                        value="• 5 minute cooldown between submissions\n• Maximum 3 pending submissions\n• All submissions require moderation approval",
                        inline=False
                    )
                    await ctx.send(embed=embed, view=view)
                    return
                
                # Process the submission
                submission_data = await self.enhanced_youtube_search(query)
                if not submission_data:
                    await ctx.send("❌ Could not find that video! Please check the URL or try different search terms.")
                    return
                
                # Create enhanced submission
                submission = await self.create_enhanced_submission(ctx.guild.id, ctx.author, submission_data)
                
                # Update statistics
                await self.update_command_stats(ctx.author.id, "submit")
                
                # Update submission rate
                self.submission_rates[user_id] = time.time()
                
                # Send confirmation with enhanced UI
                auto_approve = self.config['submissions'].get('auto_approve', False)
                if auto_approve:
                    await self.auto_approve_submission(submission, ctx.guild)
                    
                    embed = discord.Embed(
                        title="✅ Link Submitted & Auto-Approved!",
                        description=f"**{submission['title']}**",
                        color=discord.Color.green()
                    )
                    
                    if submission_data.get('thumbnail'):
                        embed.set_thumbnail(url=submission_data['thumbnail'])
                    
                    embed.add_field(name="Status", value="✅ Added to Playlist", inline=True)
                    embed.add_field(name="Category", value=submission.get('category', 'general'), inline=True)
                    embed.add_field(name="Quality Score", value=f"{submission.get('quality_score', 0):.2f}", inline=True)
                    
                else:
                    embed = discord.Embed(
                        title="📝 Link Submitted Successfully!",
                        description=f"**{submission['title']}**",
                        color=discord.Color.blue()
                    )
                    
                    if submission_data.get('thumbnail'):
                        embed.set_thumbnail(url=submission_data['thumbnail'])
                    
                    embed.add_field(name="Submission ID", value=f"`{submission['id']}`", inline=True)
                    embed.add_field(name="Status", value="🟡 Pending Review", inline=True)
                    embed.add_field(name="Category", value=submission.get('category', 'general'), inline=True)
                    embed.add_field(name="Quality Score", value=f"{submission.get('quality_score', 0):.2f}", inline=True)
                    
                    # Create action buttons for moderators
                    if ctx.author.guild_permissions.manage_guild:
                        view = discord.ui.View()
                        view.add_item(discord.ui.Button(
                            label="👀 Review All",
                            style=discord.ButtonStyle.secondary,
                            emoji="👀",
                            custom_id="view_submissions"
                        ))
                        await ctx.send(embed=embed, view=view)
                    else:
                        await ctx.send(embed=embed)
                    
                    # Notify moderators if any are online
                    await self.notify_moderators_enhanced(ctx.guild, submission)
                    return
                
                await ctx.send(embed=embed)
                
            except Exception as e:
                logger.error(f"Error submitting link: {e}")
                await ctx.send(f"❌ Failed to submit link: {e}")
        
        @self.bot.command(name="vote")
        async def vote_submission(ctx, submission_id: str, vote_type: str = "up"):
            """Vote on a submission"""
            try:
                guild_id = str(ctx.guild.id)
                user_id = str(ctx.author.id)
                
                # Validate vote type
                if vote_type.lower() not in ['up', 'down', 'upvote']:
                    await ctx.send("❌ Vote type must be 'up' or 'down'")
                    return
                
                # Check if submission exists
                db_session = self.Session()
                submission = db_session.query(UserSubmission).filter_by(
                    id=submission_id,
                    guild_id=guild_id
                ).first()
                
                if not submission:
                    await ctx.send("❌ Submission not found!")
                    return
                
                # Check if user already voted
                try:
                    voter_ids = json.loads(submission.voter_ids or '[]')
                    if user_id in voter_ids:
                        await ctx.send("❌ You have already voted on this submission!")
                        return
                except:
                    voter_ids = []
                
                # Update vote
                if vote_type.lower() in ['up', 'upvote']:
                    submission.votes += 1
                else:
                    submission.votes -= 1
                
                # Add user to voter list
                voter_ids.append(user_id)
                submission.voter_ids = json.dumps(voter_ids)
                
                db_session.commit()
                db_session.close()
                
                # Update statistics
                await self.update_command_stats(ctx.author.id, "vote")
                
                vote_emoji = "👍" if vote_type.lower() in ['up', 'upvote'] else "👎"
                await ctx.send(f"{vote_emoji} Vote recorded! Submission now has {submission.votes} votes.")
                
            except Exception as e:
                logger.error(f"Error voting on submission: {e}")
                await ctx.send(f"❌ Failed to record vote: {e}")
        
        @self.bot.command(name="health")
        async def bot_health(ctx):
            """Show bot health and statistics"""
            try:
                guild_id = str(ctx.guild.id)
                
                # Get health data
                db_session = self.Session()
                health_data = db_session.query(BotHealth).filter_by(guild_id=guild_id).order_by(
                    BotHealth.recorded_at.desc()
                ).first()
                
                # Get submission stats
                total_submissions = db_session.query(UserSubmission).filter_by(guild_id=guild_id).count()
                pending_submissions = db_session.query(UserSubmission).filter_by(guild_id=guild_id, status='pending').count()
                approved_submissions = db_session.query(UserSubmission).filter_by(guild_id=guild_id, status='approved').count()
                
                # Get system stats
                memory_usage = psutil.virtual_memory().percent
                cpu_usage = psutil.cpu_percent()
                
                embed = discord.Embed(
                    title="🤖 Bot Health Report",
                    color=discord.Color.green()
                )
                
                # Basic stats
                embed.add_field(
                    name="📊 Submission Stats",
                    value=f"Total: {total_submissions}\nPending: {pending_submissions}\nApproved: {approved_submissions}",
                    inline=True
                )
                
                embed.add_field(
                    name="💻 System Stats",
                    value=f"Memory: {memory_usage:.1f}%\nCPU: {cpu_usage:.1f}%",
                    inline=True
                )
                
                # Command usage
                user_commands = self.command_stats.get(str(ctx.author.id), {})
                if user_commands:
                    embed.add_field(
                        name="🎮 Your Activity",
                        value=f"Submits: {user_commands.get('submit', 0)}\nVotes: {user_commands.get('vote', 0)}",
                        inline=True
                    )
                
                # Uptime
                if health_data:
                    uptime_hours = health_data.uptime / 3600
                    embed.add_field(
                        name="⏱️ Uptime",
                        value=f"{uptime_hours:.1f} hours",
                        inline=True
                    )
                
                # Connection status
                is_connected = guild_id in self.current_voice_clients
                if is_connected:
                    voice_client = self.current_voice_clients[guild_id]
                    status = "🟢 Connected" if voice_client.is_connected() else "🔴 Disconnected"
                else:
                    status = "⚫ Not Connected"
                
                embed.add_field(
                    name="🎵 Voice Status",
                    value=status,
                    inline=True
                )
                
                await ctx.send(embed=embed)
                
            except Exception as e:
                logger.error(f"Error showing health: {e}")
                await ctx.send(f"❌ Failed to get health data: {e}")
        
        @self.bot.command(name="backup")
        @commands.has_permissions(manage_guild=True)
        async def backup_data(ctx):
            """Backup bot data"""
            try:
                # Create backup of database
                timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
                backup_filename = f"discord_streamer_backup_{timestamp}.db"
                
                import shutil
                shutil.copy2("discord_streamer.db", backup_filename)
                
                # Get statistics for backup report
                db_session = self.Session()
                total_submissions = db_session.query(UserSubmission).count()
                total_votes = sum(sub.votes for sub in db_session.query(UserSubmission).all())
                
                embed = discord.Embed(
                    title="💾 Backup Complete",
                    description=f"Database backed up successfully",
                    color=discord.Color.green()
                )
                
                embed.add_field(name="Backup File", value=backup_filename, inline=True)
                embed.add_field(name="Submissions", value=str(total_submissions), inline=True)
                embed.add_field(name="Total Votes", value=str(total_votes), inline=True)
                embed.add_field(name="Timestamp", value=timestamp, inline=True)
                
                await ctx.send(embed=embed)
                
            except Exception as e:
                logger.error(f"Error creating backup: {e}")
                await ctx.send(f"❌ Failed to create backup: {e}")
        
        @self.bot.command(name="stats", aliases=["statistics"])
        async def detailed_stats(ctx):
            """Show detailed statistics"""
            try:
                guild_id = str(ctx.guild.id)
                
                db_session = self.Session()
                
                # Submission statistics
                total_submissions = db_session.query(UserSubmission).filter_by(guild_id=guild_id).count()
                pending = db_session.query(UserSubmission).filter_by(guild_id=guild_id, status='pending').count()
                approved = db_session.query(UserSubmission).filter_by(guild_id=guild_id, status='approved').count()
                rejected = db_session.query(UserSubmission).filter_by(guild_id=guild_id, status='rejected').count()
                cancelled = db_session.query(UserSubmission).filter_by(guild_id=guild_id, status='cancelled').count()
                
                # Category breakdown
                categories = {}
                for category in db_session.query(UserSubmission.category).filter_by(guild_id=guild_id).distinct():
                    count = db_session.query(UserSubmission).filter_by(
                        guild_id=guild_id, 
                        category=category[0]
                    ).count()
                    categories[category[0]] = count
                
                # Top submitters
                top_submitters = {}
                for submitter in db_session.query(UserSubmission.submitter_id).filter_by(guild_id=guild_id).distinct():
                    count = db_session.query(UserSubmission).filter_by(
                        guild_id=guild_id,
                        submitter_id=submitter[0]
                    ).count()
                    top_submitters[submitter[0]] = count
                
                embed = discord.Embed(
                    title="📈 Detailed Statistics",
                    color=discord.Color.purple()
                )
                
                # Overall stats
                embed.add_field(
                    name="📊 Overall",
                    value=f"Total: {total_submissions}\n"
                          f"✅ Approved: {approved} ({approved/total_submissions*100:.1f}%)\n"
                          f"🟡 Pending: {pending}\n"
                          f"❌ Rejected: {rejected}\n"
                          f"🗑️ Cancelled: {cancelled}",
                    inline=True
                )
                
                # Category breakdown
                if categories:
                    category_text = "\n".join([f"{cat}: {count}" for cat, count in categories.items()])
                    embed.add_field(
                        name="🏷️ Categories",
                        value=category_text,
                        inline=True
                    )
                
                # Top submitters (limit to 5)
                if top_submitters:
                    sorted_submitters = sorted(top_submitters.items(), key=lambda x: x[1], reverse=True)[:5]
                    submitter_text = "\n".join([f"<@{user_id}>: {count}" for user_id, count in sorted_submitters])
                    embed.add_field(
                        name="👥 Top Submitters",
                        value=submitter_text,
                        inline=False
                    )
                
                # Quality metrics
                quality_scores = [sub.quality_score for sub in db_session.query(UserSubmission).filter_by(guild_id=guild_id).all() if sub.quality_score]
                if quality_scores:
                    avg_quality = sum(quality_scores) / len(quality_scores)
                    embed.add_field(
                        name="⭐ Quality",
                        value=f"Average: {avg_quality:.2f}\n"
                              f"High Quality (>0.7): {sum(1 for q in quality_scores if q > 0.7)}\n"
                              f"Low Quality (<0.3): {sum(1 for q in quality_scores if q < 0.3)}",
                        inline=True
                    )
                
                await ctx.send(embed=embed)
                
            except Exception as e:
                logger.error(f"Error showing detailed stats: {e}")
                await ctx.send(f"❌ Failed to get detailed statistics: {e}")
        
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
    
    async def process_submission(self, interaction, query: str):
        """Process a link submission with enhanced features"""
        try:
            # Rate limiting
            user_id = str(interaction.user.id)
            if not self.check_rate_limit(user_id):
                remaining = await self.get_rate_limit_remaining(user_id)
                await interaction.response.send_message(f"❌ Rate limit exceeded! Try again in {remaining} seconds.", ephemeral=True)
                return
            
            # Enhanced submission processing
            submission_data = await self.enhanced_youtube_search(query)
            if not submission_data:
                await interaction.response.send_message("❌ Could not find that video!", ephemeral=True)
                return
            
            # Create enhanced submission
            submission = await self.create_enhanced_submission(interaction.guild.id, interaction.user, submission_data)
            
            # Update statistics
            await self.update_command_stats(interaction.user.id, "submit")
            
            # Enhanced response with UI
            embed = discord.Embed(
                title="📝 Link Submitted Successfully!",
                description=f"**{submission['title']}**",
                color=discord.Color.green()
            )
            
            if submission_data.get('thumbnail'):
                embed.set_thumbnail(url=submission_data['thumbnail'])
            
            embed.add_field(name="Submission ID", value=f"`{submission['id']}`", inline=True)
            embed.add_field(name="Status", value="🟡 Pending Review", inline=True)
            embed.add_field(name="Votes", value="0 👍", inline=True)
            
            if submission_data.get('duration', 0) > 0:
                duration_str = f"{submission_data['duration']//60}:{submission_data['duration']%60:02d}"
                embed.add_field(name="Duration", value=duration_str, inline=True)
            
            embed.add_field(name="Category", value=submission.get('category', 'general'), inline=True)
            embed.set_footer(text=f"Submitted by {interaction.user.display_name}", icon_url=interaction.user.display_avatar)
            
            await interaction.response.send_message(embed=embed)
            
            # Notify moderators
            await self.notify_moderators_enhanced(interaction.guild, submission)
            
        except Exception as e:
            logger.error(f"Error processing submission: {e}")
            await interaction.response.send_message(f"❌ Error processing submission: {e}", ephemeral=True)
    
    async def show_user_requests(self, interaction):
        """Show user's submissions with enhanced UI"""
        try:
            user_id = str(interaction.user.id)
            guild_id = str(interaction.guild.id)
            
            # Get from database
            db_session = self.Session()
            user_submissions = db_session.query(UserSubmission).filter(
                UserSubmission.guild_id == guild_id,
                UserSubmission.submitter_id == user_id
            ).order_by(UserSubmission.submitted_at.desc()).limit(10).all()
            
            if not user_submissions:
                embed = discord.Embed(
                    title="📝 Your Submissions",
                    description="You haven't submitted any links yet!",
                    color=discord.Color.gray()
                )
                await interaction.response.send_message(embed=embed, ephemeral=True)
                return
            
            # Create embed with enhanced formatting
            embed = discord.Embed(
                title="📝 Your Recent Submissions",
                color=discord.Color.blue()
            )
            
            for i, submission in enumerate(user_submissions):
                status_emoji = {
                    'pending': '🟡',
                    'approved': '✅',
                    'rejected': '❌',
                    'cancelled': '🗑️'
                }.get(submission.status, '❓')
                
                field_value = f"**{status_emoji} {submission.status.title()}**\n"
                field_value += f"ID: `{submission.id}`\n"
                
                if submission.reviewed_at and submission.review_notes:
                    field_value += f"Note: {submission.review_notes}\n"
                
                field_value += f"Votes: {submission.votes} 👍"
                
                embed.add_field(
                    name=f"#{i+1}: {submission.title[:50]}{'...' if len(submission.title) > 50 else ''}",
                    value=field_value,
                    inline=False
                )
            
            embed.set_footer(text=f"Total: {len(user_submissions)} submissions")
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error showing user requests: {e}")
            await interaction.response.send_message(f"❌ Error loading your submissions: {e}", ephemeral=True)
    
    async def show_submission_stats(self, interaction):
        """Show submission statistics"""
        try:
            guild_id = str(interaction.guild.id)
            
            # Get statistics from database
            db_session = self.Session()
            total_submissions = db_session.query(UserSubmission).filter_by(guild_id=guild_id).count()
            pending = db_session.query(UserSubmission).filter_by(guild_id=guild_id, status='pending').count()
            approved = db_session.query(UserSubmission).filter_by(guild_id=guild_id, status='approved').count()
            rejected = db_session.query(UserSubmission).filter_by(guild_id=guild_id, status='rejected').count()
            
            # Get command stats
            user_commands = self.command_stats.get(str(interaction.user.id), {})
            
            embed = discord.Embed(
                title="📊 Submission Statistics",
                color=discord.Color.purple()
            )
            
            embed.add_field(name="📝 Total Submissions", value=str(total_submissions), inline=True)
            embed.add_field(name="🟡 Pending Review", value=str(pending), inline=True)
            embed.add_field(name="✅ Approved", value=str(approved), inline=True)
            embed.add_field(name="❌ Rejected", value=str(rejected), inline=True)
            
            if user_commands:
                embed.add_field(name="🎮 Your Commands", value=f"!submit: {user_commands.get('submit', 0)}", inline=True)
                embed.add_field(name="📈 Your Approvals", value=f"!approve: {user_commands.get('approve', 0)}", inline=True)
            
            approval_rate = (approved / total_submissions * 100) if total_submissions > 0 else 0
            embed.add_field(name="📈 Approval Rate", value=f"{approval_rate:.1f}%", inline=True)
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error showing stats: {e}")
            await interaction.response.send_message(f"❌ Error loading statistics: {e}", ephemeral=True)
    
    async def show_submission_details(self, interaction, submission_id):
        """Show detailed submission information"""
        try:
            guild_id = str(interaction.guild.id)
            
            db_session = self.Session()
            submission = db_session.query(UserSubmission).filter_by(
                id=submission_id,
                guild_id=guild_id
            ).first()
            
            if not submission:
                await interaction.response.send_message("❌ Submission not found!", ephemeral=True)
                return
            
            # Create detailed embed
            embed = discord.Embed(
                title=f"📋 Submission Details",
                description=submission.title,
                color=self.get_status_color(submission.status)
            )
            
            if submission.thumbnail:
                embed.set_thumbnail(url=submission.thumbnail)
            
            embed.add_field(name="ID", value=f"`{submission.id}`", inline=True)
            embed.add_field(name="Status", value=submission.status.title(), inline=True)
            embed.add_field(name="Submitted by", value=submission.submitter_name, inline=True)
            
            if submission.duration > 0:
                duration_str = f"{submission.duration//60}:{submission.duration%60:02d}"
                embed.add_field(name="Duration", value=duration_str, inline=True)
            
            embed.add_field(name="Votes", value=f"{submission.votes} 👍", inline=True)
            embed.add_field(name="Category", value=submission.category, inline=True)
            
            embed.add_field(name="Submitted", value=submission.submitted_at.strftime("%Y-%m-%d %H:%M"), inline=True)
            
            if submission.reviewed_at:
                embed.add_field(name="Reviewed", value=submission.reviewed_at.strftime("%Y-%m-%d %H:%M"), inline=True)
                embed.add_field(name="Reviewed by", value=submission.reviewed_by or "Unknown", inline=True)
            
            if submission.review_notes:
                embed.add_field(name="Review Notes", value=submission.review_notes, inline=False)
            
            # Create action buttons
            view = discord.ui.View()
            
            if interaction.user.guild_permissions.manage_guild:
                view.add_item(discord.ui.Button(
                    label="✅ Approve",
                    style=discord.ButtonStyle.success,
                    emoji="✅",
                    custom_id=f"approve_{submission_id}"
                ))
                view.add_item(discord.ui.Button(
                    label="❌ Reject",
                    style=discord.ButtonStyle.danger,
                    emoji="❌",
                    custom_id=f"reject_{submission_id}"
                ))
            
            view.add_item(discord.ui.Button(
                label="👍 Vote",
                style=discord.ButtonStyle.secondary,
                emoji="👍",
                custom_id=f"vote_{submission_id}"
            ))
            
            await interaction.response.send_message(embed=embed, view=view, ephemeral=True)
            
        except Exception as e:
            logger.error(f"Error showing submission details: {e}")
            await interaction.response.send_message(f"❌ Error loading submission details: {e}", ephemeral=True)
    
    def get_status_color(self, status):
        """Get color for submission status"""
        colors = {
            'pending': discord.Color.orange(),
            'approved': discord.Color.green(),
            'rejected': discord.Color.red(),
            'cancelled': discord.Color.grey()
        }
        return colors.get(status, discord.Color.grey())
    
    async def enhanced_youtube_search(self, query: str) -> Optional[Dict]:
        """Enhanced YouTube search with caching and better error handling"""
        try:
            # Check cache first
            cache_key = f"youtube_{hash(query)}"
            if cache_key in self.cache:
                cached_data = self.cache[cache_key]
                if time.time() - cached_data['timestamp'] < 3600:  # 1 hour cache
                    return cached_data['data']
            
            # Enhanced search with multiple fallbacks
            search_attempts = [
                lambda: self.search_with_ydlp(query),
                lambda: self.search_with_api(query),
                lambda: self.search_fallback(query)
            ]
            
            for attempt in search_attempts:
                try:
                    result = await asyncio.to_thread(attempt)
                    if result:
                        # Cache the result
                        self.cache[cache_key] = {
                            'data': result,
                            'timestamp': time.time()
                        }
                        return result
                except Exception as e:
                    logger.warning(f"Search attempt failed: {e}")
                    continue
            
            return None
            
        except Exception as e:
            logger.error(f"Enhanced YouTube search error: {e}")
            return None
    
    async def search_with_ydlp(self, query: str) -> Optional[Dict]:
        """Primary search method using yt-dlp"""
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
            'force_json': True
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            if 'youtube.com' in query or 'youtu.be' in query:
                info = ydl.extract_info(query, download=False)
            else:
                info = ydl.extract_info(f"ytsearch5:{query}", download=False)
                if 'entries' in info and info['entries']:
                    info = info['entries'][0]
                else:
                    return None
            
            return {
                'title': info.get('title', 'Unknown'),
                'duration': info.get('duration', 0),
                'url': info.get('webpage_url', query),
                'thumbnail': info.get('thumbnail', ''),
                'uploader': info.get('uploader', ''),
                'category': self.categorize_content(info),
                'quality_score': self.calculate_quality_score(info)
            }
    
    def categorize_content(self, info: Dict) -> str:
        """Categorize content based on title and metadata"""
        title = info.get('title', '').lower()
        
        categories = {
            'music': ['music', 'song', 'album', 'artist', 'track', 'audio'],
            'gaming': ['game', 'gaming', 'playthrough', 'review', 'gamer'],
            'education': ['tutorial', 'learn', 'how to', 'education', 'guide'],
            'entertainment': ['funny', 'comedy', 'entertainment', 'fun', 'lol'],
            'news': ['news', 'update', 'breaking', 'report'],
            'technology': ['tech', 'technology', 'coding', 'programming', 'software']
        }
        
        for category, keywords in categories.items():
            if any(keyword in title for keyword in keywords):
                return category
        
        return 'general'
    
    def calculate_quality_score(self, info: Dict) -> float:
        """Calculate quality score based on video metadata"""
        score = 0.0
        
        # Duration bonus (prefer reasonable lengths)
        duration = info.get('duration', 0)
        if 60 <= duration <= 3600:  # 1 minute to 1 hour
            score += 0.3
        elif duration > 0:
            score += 0.1
        
        # Title quality
        title = info.get('title', '')
        if len(title) > 10:
            score += 0.2
        
        # Uploader presence
        if info.get('uploader'):
            score += 0.2
        
        # Thumbnail presence
        if info.get('thumbnail'):
            score += 0.2
        
        # View count (if available)
        view_count = info.get('view_count')
        if view_count:
            score += min(view_count / 1000000, 0.1)  # Cap at 0.1
        
        return min(score, 1.0)
    
    async def create_enhanced_submission(self, guild_id: int, user, submission_data: Dict) -> Dict:
        """Create enhanced submission with voting and moderation features"""
        try:
            submission_id = str(int(time.time() * 1000))
            
            submission = {
                'id': submission_id,
                'guild_id': str(guild_id),
                'submitter_id': str(user.id),
                'submitter_name': user.display_name,
                'url': submission_data['url'],
                'title': submission_data['title'][:self.config['submissions'].get('max_title_length', 100)],
                'duration': submission_data['duration'],
                'thumbnail': submission_data.get('thumbnail', ''),
                'status': 'pending',
                'submitted_at': datetime.utcnow(),
                'category': submission_data.get('category', 'general'),
                'quality_score': submission_data.get('quality_score', 0.0),
                'votes': 0,
                'voter_ids': json.dumps([]),
                'approved_for_playlist': None
            }
            
            # Save to database
            db_session = self.Session()
            db_submission = UserSubmission(
                id=submission_id,
                guild_id=str(guild_id),
                submitter_id=str(user.id),
                submitter_name=user.display_name,
                url=submission_data['url'],
                title=submission['title'],
                duration=submission_data['duration'],
                thumbnail=submission_data.get('thumbnail', ''),
                status='pending',
                category=submission['category'],
                quality_score=submission['quality_score'],
                votes=0,
                voter_ids='[]'
            )
            db_session.add(db_submission)
            db_session.commit()
            db_session.close()
            
            # Add to pending queue
            if str(guild_id) not in self.pending_submissions:
                self.pending_submissions[str(guild_id)] = []
            self.pending_submissions[str(guild_id)].append(submission)
            
            return submission
            
        except Exception as e:
            logger.error(f"Error creating enhanced submission: {e}")
            raise
    
    def check_rate_limit(self, user_id: str) -> bool:
        """Check if user is within rate limits"""
        current_time = time.time()
        
        if user_id not in self.rate_limiters:
            self.rate_limiters[user_id] = {'count': 0, 'reset_time': current_time + 60}
        
        limiter = self.rate_limiters[user_id]
        
        if current_time > limiter['reset_time']:
            limiter['count'] = 0
            limiter['reset_time'] = current_time + 60
        
        max_requests = self.config.get('moderation', {}).get('rate_limit', 10)
        return limiter['count'] < max_requests
    
    async def get_rate_limit_remaining(self, user_id: str) -> int:
        """Get remaining rate limit time"""
        if user_id not in self.rate_limiters:
            return 0
        
        limiter = self.rate_limiters[user_id]
        return int(limiter['reset_time'] - time.time())
    
    async def update_command_stats(self, user_id: str, command: str):
        """Update command usage statistics"""
        user_id = str(user_id)
        
        if user_id not in self.command_stats:
            self.command_stats[user_id] = {}
        
        self.command_stats[user_id][command] = self.command_stats[user_id].get(command, 0) + 1
    
    async def notify_moderators_enhanced(self, guild, submission):
        """Enhanced moderator notification with ping and details"""
        try:
            # Find moderators
            moderators = []
            for member in guild.members:
                if (member.guild_permissions.manage_guild and not member.bot and
                    member.status == discord.Status.online):
                    moderators.append(member)
            
            if not moderators:
                return
            
            # Create enhanced notification
            embed = discord.Embed(
                title="🔔 New Link Submission!",
                description=f"**{submission['title']}**",
                color=discord.Color.blue()
            )
            
            if submission.get('thumbnail'):
                embed.set_thumbnail(url=submission['thumbnail'])
            
            embed.add_field(name="Submitted by", value=submission['submitter_name'], inline=True)
            embed.add_field(name="Category", value=submission.get('category', 'general'), inline=True)
            embed.add_field(name="Quality Score", value=f"{submission.get('quality_score', 0):.2f}", inline=True)
            
            embed.add_field(name="Submission ID", value=f"`{submission['id']}`", inline=True)
            embed.add_field(name="Duration", value=f"{submission['duration']//60 if submission['duration'] > 0 else 0}:{submission['duration']%60:02d if submission['duration'] > 0 else '00'}", inline=True)
            
            # Create action buttons
            view = discord.ui.View()
            view.add_item(discord.ui.Button(
                label="✅ Review",
                style=discord.ButtonStyle.success,
                emoji="👀",
                custom_id=f"review_{submission['id']}"
            ))
            
            # Send notifications
            for moderator in moderators:
                try:
                    await moderator.send(content=f"{moderator.mention} New submission to review!", embed=embed, view=view)
                except:
                    continue
                    
        except Exception as e:
            logger.error(f"Error sending enhanced moderator notifications: {e}")
    
    def search_with_api(self, query: str) -> Optional[Dict]:
        """Fallback search using YouTube API"""
        try:
            api_key = self.config['youtube'].get('api_key', '')
            if not api_key:
                return None
            
            # Implement API search here
            # This is a placeholder - would need actual API implementation
            return None
        except:
            return None
    
    def search_fallback(self, query: str) -> Optional[Dict]:
        """Final fallback search method"""
        try:
            # Simple fallback - create basic entry
            return {
                'title': f"Search result for: {query}",
                'duration': 0,
                'url': query,
                'thumbnail': '',
                'category': 'general',
                'quality_score': 0.1
            }
        except:
            return None
    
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
            
            # Clean up cache
            cutoff_timestamp = time.time() - 3600  # 1 hour
            expired_keys = [k for k, v in self.cache.items() if v['timestamp'] < cutoff_timestamp]
            for key in expired_keys:
                del self.cache[key]
            
            logger.info(f"Cleaned up {len(old_submissions)} old submissions and {len(expired_keys)} cache entries")
            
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