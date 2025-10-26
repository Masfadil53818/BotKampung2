import discord
from discord.ext import commands, tasks
from discord import app_commands
import json, os
from datetime import datetime

STAT_FILE = "statistik_data.json"

def load_data():
    if not os.path.exists(STAT_FILE):
        with open(STAT_FILE, "w") as f:
            json.dump({}, f)
    with open(STAT_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(STAT_FILE, "w") as f:
        json.dump(data, f, indent=4)

class StatistikRW(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.update_rank.start()

    def cog_unload(self):
        self.update_rank.cancel()

    # === Auto XP setiap kirim pesan ===
    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot:
            return

        data = load_data()
        user_id = str(message.author.id)

        if user_id not in data:
            data[user_id] = {"xp": 0, "level": 1, "uang": 0, "last_active": str(datetime.utcnow())}

        data[user_id]["xp"] += 5
        data[user_id]["last_active"] = str(datetime.utcnow())

        xp = data[user_id]["xp"]
        level = data[user_id]["level"]
        next_level = level * 100

        if xp >= next_level:
            data[user_id]["level"] += 1
            data[user_id]["xp"] = 0
            data[user_id]["uang"] += 50  # bonus naik level

            for guild in self.bot.guilds:
                member = guild.get_member(int(user_id))
                if member:
                    try:
                        await member.send(
                            f"🌟 Selamat! Kamu naik ke **Level {data[user_id]['level']}!** +50 koin 💰"
                        )
                    except:
                        pass  # jika DM gagal

        save_data(data)

    # === Profil Warga (slash) ===
    @app_commands.command(name="profil", description="Lihat profil warga")
    @app_commands.describe(member="Pilih warga (opsional)")
    async def profil_slash(self, interaction: discord.Interaction, member: discord.Member = None):
        member = member or interaction.user
        data = load_data()
        user_id = str(member.id)

        if user_id not in data:
            return await interaction.response.send_message("❌ Warga ini belum punya data statistik.", ephemeral=True)

        info = data[user_id]
        embed = discord.Embed(title=f"🏡 Profil Warga: {member.display_name}", color=discord.Color.teal())
        embed.add_field(name="📈 Level", value=info["level"])
        embed.add_field(name="⭐ XP", value=info["xp"])
        embed.add_field(name="💰 Uang Kampung", value=info["uang"])
        embed.add_field(name="🕓 Aktivitas Terakhir", value=info["last_active"].split(".")[0])
        embed.set_thumbnail(url=member.display_avatar.url)
        await interaction.response.send_message(embed=embed)

    # === Leaderboard (slash) ===
    @app_commands.command(name="leaderboard", description="Lihat top 10 warga teladan")
    async def leaderboard_slash(self, interaction: discord.Interaction):
        data = load_data()
        if not data:
            return await interaction.response.send_message("📊 Belum ada warga yang aktif.", ephemeral=True)

        sorted_data = sorted(data.items(), key=lambda x: x[1]["xp"] + x[1]["uang"], reverse=True)
        desc = ""
        for i, (uid, info) in enumerate(sorted_data[:10], start=1):
            member = interaction.guild.get_member(int(uid))
            nama = member.display_name if member else "❓ Unknown"
            desc += f"**{i}. {nama}** — 💰 {info['uang']} koin | ⭐ XP {info['xp']} | 🧭 Lv {info['level']}\n"

        embed = discord.Embed(title="🏆 Top 10 Warga Teladan RW", description=desc, color=discord.Color.gold())
        await interaction.response.send_message(embed=embed)

    # === Update peringkat otomatis tiap 30 menit ===
    @tasks.loop(minutes=30)
    async def update_rank(self):
        data = load_data()
        if not data:
            return

        sorted_data = sorted(data.items(), key=lambda x: x[1]["xp"] + x[1]["uang"], reverse=True)
        if not sorted_data:
            return

        top_user = int(sorted_data[0][0])
        top_info = sorted_data[0][1]

        for guild in self.bot.guilds:
            channel = discord.utils.get(guild.text_channels, name="balai-desa")
            if channel:
                member = guild.get_member(top_user)
                if member:
                    await channel.send(
                        f"🏅 **Warga Teladan RW Saat Ini:** {member.mention} "
                        f"(Lv {top_info['level']}, 💰 {top_info['uang']} koin)"
                    )

    @update_rank.before_loop
    async def before_update_rank(self):
        await self.bot.wait_until_ready()

async def setup(bot):
    # Hapus command lama supaya tidak duplikat
    try:
        bot.tree.remove_command("profil", type=discord.AppCommandType.chat_input)
        bot.tree.remove_command("leaderboard", type=discord.AppCommandType.chat_input)
    except:
        pass
    await bot.add_cog(StatistikRW(bot))