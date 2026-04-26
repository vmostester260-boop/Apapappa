import os
import re
import time
import datetime
import aiohttp
import aiofiles
import asyncio
import logging
import requests
import subprocess
import concurrent.futures
from math import ceil
from utils import progress_bar
from pyrogram import Client, filters
from pyrogram.types import Message
from pathlib import Path  
from vars import *

# Logging setup
logging.basicConfig(level=logging.INFO)

def get_duration(filename):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", filename],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT
    )
    return float(result.stdout)

def split_large_video(file_path, max_size_mb=1900):
    size_bytes = os.path.getsize(file_path)
    max_bytes = max_size_mb * 1024 * 1024
    if size_bytes <= max_bytes:
        return [file_path]
    duration = get_duration(file_path)
    parts = ceil(size_bytes / max_bytes)
    part_duration = duration / parts
    base_name = file_path.rsplit(".", 1)[0]
    output_files = []
    for i in range(parts):
        output_file = f"{base_name}_part{i+1}.mp4"
        cmd = ["ffmpeg", "-y", "-i", file_path, "-ss", str(int(part_duration * i)), "-t", str(int(part_duration)), "-c", "copy", output_file]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if os.path.exists(output_file):
            output_files.append(output_file)
    return output_files

async def download_video(url, name, m, bot):
    """Classplus optimized download function"""
    if not name.endswith(".mp4"):
        name = f"{name}.mp4"
    
    # Cleaning name for file system
    clean_name = "".join([c for c in name if c.isalpha() or c.isdigit() or c in ' .-_']).strip()
    
    # --- YT-DLP OPTIONS WITH CLASSPLUS HEADERS ---
    # Inhi headers ki wajah se Classplus download hoga
    ydl_opts = [
        "yt-dlp",
        "-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "--user-agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "--add-header", "Referer:https://www.classplusapp.com/",
        "--no-check-certificate",
        "--concurrent-fragments", "10",
        "--external-downloader", "aria2c",
        "--downloader-args", "aria2c:-x 16 -j 32",
        "-o", clean_name,
        url
    ]

    print(f"📥 Starting Download: {clean_name}")
    process = subprocess.run(ydl_opts)

    if process.returncode == 0:
        if os.path.exists(clean_name):
            return clean_name
        elif os.path.exists(f"{clean_name}.mp4"):
            return f"{clean_name}.mp4"
        elif os.path.exists(f"{clean_name}.mkv"):
            return f"{clean_name}.mkv"
    
    return None

async def send_vid(bot: Client, m: Message, filename, name, watermark="Thanos"):
    """Optimized Upload Function"""
    try:
        reply = await m.reply_text(f"🖼 **Generating Thumbnail & Uploading:**\n<blockquote>{name}</blockquote>")
        
        # Thumbnail generation
        thumb_path = f"{filename}.jpg"
        subprocess.run(f'ffmpeg -i "{filename}" -ss 00:00:05 -vframes 1 -y "{thumb_path}"', shell=True)
        
        dur = int(get_duration(filename))
        start_time = time.time()

        # Upload
        await bot.send_video(
            chat_id=m.chat.id,
            video=filename,
            caption=f"**🎥 Name:** `{name}`\n**✨ Watermark:** {watermark}",
            supports_streaming=True,
            thumb=thumb_path if os.path.exists(thumb_path) else None,
            duration=dur,
            progress=progress_bar,
            progress_args=(reply, start_time)
        )
        
        # Cleanup
        await reply.delete()
        if os.path.exists(filename): os.remove(filename)
        if os.path.exists(thumb_path): os.remove(thumb_path)

    except Exception as e:
        await m.reply_text(f"❌ Upload Error: {str(e)}")

def human_readable_size(size):
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024.0: return f"{size:.2f} {unit}"
        size /= 1024.0
