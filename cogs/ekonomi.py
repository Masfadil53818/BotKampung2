import discord
from discord.ext import commands
from discord import app_commands
import json
import os
from datetime import datetime, timedelta

DATA_FILE = "ekonomi_data.json"

def load_data():
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w") as f:
            json.dump({}, f)
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

class Ekonomi(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.daily_cooldown = {}  # menyimpan waktu terakhir kerja harian

    @commands.Cog.listener()
    async def on_ready(self):
        print("💰 Sistem Ekonomi RW siap digunakan.")

    # === /saldo ===
    @app_commands.command(name="saldo", description="Cek saldo kamu atau warga lain")
    @app_commands.describe(member="Pilih member (opsional)")
    async def saldo(self, interaction: discord.Interaction, member: discord.Member = None):
        user = member or interaction.user
        data = load_data()
        saldo = data.get(str(user.id), {}).get("uang", 0)
        await interaction.response.send_message(f"💸 Saldo {user.mention}: **{saldo} Koin Kampung**")

    # === /kerja ===
    @app_commands.command(name="kerja", description="Kerja harian untuk mendapatkan koin")
    async def kerja(self, interaction: discord.Interaction):
        user_id = str(interaction.user.id)
        now = datetime.now()
        data = load_data()

        last_work = self.daily_cooldown.get(user_id)
        if last_work and (now - last_work).total_seconds() < 86400:
            remaining = timedelta(seconds=86400 - (now - last_work).total_seconds())
            return await interaction.response.send_message(f"⏳ Kamu sudah kerja hari ini! Coba lagi dalam **{remaining}**.", ephemeral=True)

        hasil = 100 + (os.getpid() % 100)
        user_data = data.get(user_id, {"uang": 0})
        user_data["uang"] += hasil
        data[user_id] = user_data
        save_data(data)
        self.daily_cooldown[user_id] = now

        await interaction.response.send_message(f"🧑‍🌾 {interaction.user.mention} bekerja keras dan mendapatkan **{hasil} Koin Kampung!**")

    # === /transfer ===
    @app_commands.command(name="transfer", description="Transfer koin ke warga lain")
    @app_commands.describe(member="Pilih penerima", jumlah="Jumlah koin yang dikirim")
    async def transfer(self, interaction: discord.Interaction, member: discord.Member, jumlah: int):
        if jumlah <= 0:
            return await interaction.response.send_message("❌ Jumlah transfer tidak valid.", ephemeral=True)

        pengirim_id = str(interaction.user.id)
        penerima_id = str(member.id)

        data = load_data()
        if pengirim_id not in data or data[pengirim_id]["uang"] < jumlah:
            return await interaction.response.send_message("💀 Saldo kamu tidak cukup untuk transfer!", ephemeral=True)

        data[pengirim_id]["uang"] -= jumlah
        penerima_data = data.get(penerima_id, {"uang": 0})
        penerima_data["uang"] += jumlah
        data[penerima_id] = penerima_data
        save_data(data)

        await interaction.response.send_message(f"💰 {interaction.user.mention} mengirim **{jumlah} Koin Kampung** ke {member.mention}!")

    # === /topwarga ===
    @app_commands.command(name="topwarga", description="Lihat top 10 warga terkaya di RW")
    async def topwarga(self, interaction: discord.Interaction):
        data = load_data()
        if not data:
            return await interaction.response.send_message("😢 Belum ada data ekonomi.", ephemeral=True)

        ranking = sorted(data.items(), key=lambda x: x[1].get("uang", 0), reverse=True)
        desc = ""
        for i, (uid, info) in enumerate(ranking[:10], start=1):
            member = interaction.guild.get_member(int(uid))
            nama = member.display_name if member else f"User {uid}"
            desc += f"**{i}. {nama}** — {info['uang']} 💰\n"

        embed = discord.Embed(title="🏆 Top 10 Warga Terkaya di RW", description=desc, color=discord.Color.gold())
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Ekonomi(bot))