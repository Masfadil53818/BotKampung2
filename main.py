import discord
from discord.ext import commands
import os
from discord.ext import tasks
import random

TOKEN ="YOUR_BOT_TOKEN"

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"✅ Bot RW {bot.user} sudah online!")
    await bot.tree.sync()
    change_status.start()  # Mulai loop status

# Loop untuk ganti status
@tasks.loop(seconds=20)  # ganti status setiap 20 detik
async def change_status():
    status_list = [
        discord.Activity(type=discord.ActivityType.listening, name="Bot By NXCT"),
        discord.Activity(type=discord.ActivityType.listening, name="Support By Kampung Jongki"),
        discord.Activity(type=discord.ActivityType.listening, name="Powered By CornelloTeam"),
        discord.Game(name="Mengatur RW Kampung 🏡"),  # Playing
        discord.Activity(type=discord.ActivityType.watching, name="Warga Kampung Jongki")  # Watching
    ]
    activity = random.choice(status_list)
    await bot.change_presence(activity=activity)

async def load_cogs():
    for filename in os.listdir("./cogs"):
        if filename.endswith(".py"):
            await bot.load_extension(f"cogs.{filename[:-3]}")

async def main():
    async with bot:
        await load_cogs()
        await bot.start(TOKEN)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
