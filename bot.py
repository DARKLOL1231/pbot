import os
import json
import random
import math
import asyncio
import subprocess
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from pyrogram.errors import FloodWait
import humanize
import ffmpeg

API_ID = 29478593
API_HASH = "24c3a9ded4ac74bab73cbe6dafbc8b3e"
BOT_TOKEN = "8029312292:AAGKicgG4PZRwShLFZqf7YNiSwuL2FqH9tI"

DB_CHANNEL = -1002548983308
MAIN_CHANNEL = -1002810982302
COUNTER_FILE = "counter.json"

if os.path.exists(COUNTER_FILE):
    with open(COUNTER_FILE, "r") as f:
        pom_counter = json.load(f)
else:
    pom_counter = {"count": 1}

app = Client("hentai_bot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)

def save_counter():
    with open(COUNTER_FILE, "w") as f:
        json.dump(pom_counter, f)

async def extract_video_info(file_path):
    try:
        probe = ffmpeg.probe(file_path)
        duration_sec = float(probe['format']['duration'])
        size_bytes = os.path.getsize(file_path)

        duration_str = time_format(duration_sec)
        size_str = humanize.naturalsize(size_bytes, binary=True)

        return duration_str, size_str
    except Exception as e:
        return "Unknown", "Unknown"

def time_format(seconds):
    seconds = int(seconds)
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    if h > 0:
        return f"{h:02}:{m:02}:{s:02}"
    else:
        return f"{m:02}:{s:02}"

async def upload_and_post(file_path):
    global pom_counter
    duration, size = await extract_video_info(file_path)
    rating = round(random.uniform(7.0, 9.9), 1)

    # Upload to DB channel
    try:
        msg = await app.send_document(DB_CHANNEL, file_path)
    except FloodWait as e:
        await asyncio.sleep(e.value)
        msg = await app.send_document(DB_CHANNEL, file_path)

    file_id = msg.id
    payload = f"get-{file_id}"
    deep_link = f"https://t.me/HentaiXZoneRoBot?start={payload}"

    caption = (
        f"Pom #{pom_counter['count']}\n"
        f"Duration: {duration}\n"
        f"Size: {size}\n"
        f"Rating: {rating}\n"
        f"Style: Real\n"
        f"#HentaiZone#{pom_counter['count']}"
    )

    keyboard = InlineKeyboardMarkup(
        [[InlineKeyboardButton("📥 Download", url=deep_link)]]
    )

    try:
        await app.send_message(MAIN_CHANNEL, caption, reply_markup=keyboard)
    except FloodWait as e:
        await asyncio.sleep(e.value)
        await app.send_message(MAIN_CHANNEL, caption, reply_markup=keyboard)

    pom_counter["count"] += 1
    save_counter()

async def download_torrent(magnet_link, download_dir="downloads"):
    os.makedirs(download_dir, exist_ok=True)
    process = await asyncio.create_subprocess_exec(
        "aria2c", magnet_link, "--dir", download_dir, "--seed-time=0",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    await process.communicate()

    # Return all video files
    all_files = []
    for root, _, files in os.walk(download_dir):
        for file in files:
            if file.lower().endswith((".mp4", ".mkv", ".avi", ".mov")):
                all_files.append(os.path.join(root, file))
    return all_files

@app.on_message(filters.command("addtask") & filters.private)
async def add_task(client, message):
    if len(message.command) < 2:
        return await message.reply("Usage: `/addtask <magnet or torrent URL>`", quote=True)

    magnet_link = message.text.split(maxsplit=1)[1]
    await message.reply("📥 Downloading torrent...")

    files = await download_torrent(magnet_link)

    if not files:
        return await message.reply("No video files found.")

    for file_path in files:
        await upload_and_post(file_path)

app.run()
