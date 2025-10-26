import discord
from discord.ext import commands, tasks
from discord import app_commands
import json
import os
from datetime import datetime

DATA_FILE = "ekonomi_data.json"
CHANNEL_FILE = "pajak_channel.json"

# --- Helper ---
def load_data():
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w") as f:
            json.dump({}, f)
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

def load_channel():
    if not os.path.exists(CHANNEL_FILE):
        with open(CHANNEL_FILE, "w") as f:
            json.dump({}, f)
    with open(CHANNEL_FILE, "r") as f:
        return json.load(f)

def save_channel(data):
    with open(CHANNEL_FILE, "w") as f:
        json.dump(data, f, indent=4)


class PajakRW(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.total_pajak = 0
        self.total_bansos = 0
        self.pajak_berjalan.start()

    def cog_unload(self):
        self.pajak_berjalan.cancel()

    # ===== Loop Pajak & Bansos =====
    @tasks.loop(hours=6)
    async def pajak_berjalan(self):
        data = load_data()
        total_dipungut = 0
        total_bansos = 0

        for user_id, info in data.items():
            uang = info.get("uang", 0)
            if uang >= 1000:
                pajak = int(uang * 0.05)
                data[user_id]["uang"] -= pajak
                total_dipungut += pajak
            elif uang < 200:
                bantuan = 100
                data[user_id]["uang"] += bantuan
                total_bansos += bantuan

        save_data(data)
        self.total_pajak += total_dipungut
        self.total_bansos += total_bansos

        # Kirim ke channel pajak yang sudah diset
        ch_data = load_channel()
        for guild in self.bot.guilds:
            ch_id = ch_data.get(str(guild.id))
            if ch_id:
                channel = guild.get_channel(ch_id)
                if channel:
                    embed = discord.Embed(
                        title="📊 Laporan Ekonomi RW",
                        description=(
                            f"💰 Pajak terkumpul: **{total_dipungut} Koin**\n"
                            f"🤝 Bansos dibagikan: **{total_bansos} Koin**\n"
                            f"🕒 Waktu: {datetime.now().strftime('%d/%m/%Y %H:%M')}"
                        ),
                        color=discord.Color.green()
                    )
                    await channel.send(embed=embed)

    @pajak_berjalan.before_loop
    async def before_pajak_berjalan(self):
        await self.bot.wait_until_ready()

    # ===== /pajaklogs =====
    @app_commands.command(name="pajaklogs", description="Lihat total pajak & bansos RW")
    async def pajaklogs(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="📘 Laporan Keuangan RW",
            description=(
                f"💰 Total Pajak Masuk: **{self.total_pajak} Koin**\n"
                f"🤝 Total Bansos Dikeluarkan: **{self.total_bansos} Koin**\n"
                f"📅 Terakhir update: {datetime.now().strftime('%d/%m/%Y %H:%M')}"
            ),
            color=discord.Color.blurple()
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # ===== /pajakchannel =====
    @app_commands.command(name="pajakchannel", description="Set channel untuk mengirim log pajak RW")
    @app_commands.describe(channel="Pilih channel tujuan log pajak")
    async def pajakchannel(self, interaction: discord.Interaction, channel: discord.TextChannel):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("🚫 Hanya RW yang bisa mengatur channel.", ephemeral=True)

        ch_data = load_channel()
        ch_data[str(interaction.guild.id)] = channel.id
        save_channel(ch_data)

        await interaction.response.send_message(f"✅ Channel pajak berhasil diatur ke {channel.mention}", ephemeral=True)


async def setup(bot):
    await bot.add_cog(PajakRW(bot))