import os, re, sys, time, json, aiohttp, requests, asyncio
from pyrogram import Client, filters
from pyrogram.types import Message
from pyromod import listen
from vars import *
import thanos as helper
from db import db

bot = Client("ThanosBot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)

@bot.on_message(filters.command("start"))
async def start(client, m: Message):
    await m.reply_text(f"<b>Hello {m.from_user.mention}!\nSend /drm to start.</b>")

@bot.on_message(filters.command("drm"))
async def drm_handler(client, m: Message):
    if not db.is_user_authorized(m.from_user.id, client.me.username):
        return await m.reply_text("❌ Not Authorized!")

    editable = await m.reply_text("<b>Please upload your .txt file.</b>")
    input_msg: Message = await client.listen(editable.chat.id)
    
    if input_msg.document and input_msg.document.file_name.endswith('.txt'):
        path = await input_msg.download()
        await input_msg.delete()
        
        with open(path, "r", encoding='utf-8') as f:
            content = f.read().strip().split("\n")
        os.remove(path)
        
        links = []
        for line in content:
            if ":" not in line: continue
            parts = line.split(":", 1)
            links.append([parts[0].strip(), parts[1].strip()])

        await editable.edit(f"<b>Found {len(links)} links. Starting...</b>")

        for name, url in links:
            # --- API EXTRACTOR ---
            prog = await m.reply_text(f"🔎 𝐄𝐱𝐭𝐫𝐚𝐜𝐭𝐢𝐧𝐠: `{name}`")
            api_link = f"https://my-api-ebon-phi.vercel.app/extract_keys?url={url}&user_id={m.from_user.id}"
            
            async with aiohttp.ClientSession() as session:
                try:
                    async with session.get(api_link, timeout=15) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            final_link = data.get("video_url", url)
                        else: final_link = url
                except: final_link = url
            await prog.delete()

            # --- DOWNLOAD ---
            try:
                res = await helper.download_video(final_link, name, m, client)
                if res: await helper.send_vid(client, m, res, name)
            except Exception as e:
                await m.reply_text(f"❌ Failed: {name}\nError: {str(e)}")
    else:
        await editable.edit("❌ Invalid File!")

if __name__ == "__main__":
    bot.run()
