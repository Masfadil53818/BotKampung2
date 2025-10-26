import discord
from discord import app_commands
from discord.ext import commands, tasks
import json, os

DATA_FILE = "ekonomi_data.json"
JOB_FILE = "pekerjaan_data.json"

def load_json(path, default={}):
    if not os.path.exists(path):
        with open(path, "w") as f:
            json.dump(default, f)
    with open(path, "r") as f:
        return json.load(f)

def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=4)

GAJI_PEKERJAAN = {
    "petani": 120,
    "nelayan": 150,
    "penjual": 180,
    "tukang": 200,
    "satpam": 220,
    "perangkat_rw": 300
}

class Pekerjaan(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.penggajian_otomatis.start()

    def cog_unload(self):
        self.penggajian_otomatis.cancel()

    # === /kerja_daftar ===
    @app_commands.command(name="kerja_daftar", description="Daftar pekerjaan RW")
    @app_commands.describe(pekerjaan="Pilih pekerjaan yang tersedia")
    async def daftar_kerja(self, interaction: discord.Interaction, pekerjaan: str):
        pekerjaan = pekerjaan.lower()
        if pekerjaan not in GAJI_PEKERJAAN:
            return await interaction.response.send_message(
                f"❌ Pekerjaan tidak tersedia! Pilih salah satu:\n`{', '.join(GAJI_PEKERJAAN.keys())}`",
                ephemeral=True
            )

        job_data = load_json(JOB_FILE)
        user_id = str(interaction.user.id)

        if user_id in job_data:
            return await interaction.response.send_message(
                "⚠️ Kamu sudah punya pekerjaan! Gunakan `/kerja_resign` untuk berhenti.",
                ephemeral=True
            )

        job_data[user_id] = {"pekerjaan": pekerjaan, "level": 1, "pengalaman": 0}
        save_json(JOB_FILE, job_data)

        await interaction.response.send_message(f"✅ {interaction.user.mention} sekarang bekerja sebagai **{pekerjaan.capitalize()}!**")

    # === /kerja_resign ===
    @app_commands.command(name="kerja_resign", description="Berhenti dari pekerjaan saat ini")
    async def resign(self, interaction: discord.Interaction):
        job_data = load_json(JOB_FILE)
        user_id = str(interaction.user.id)

        if user_id not in job_data:
            return await interaction.response.send_message("❌ Kamu belum punya pekerjaan!", ephemeral=True)

        del job_data[user_id]
        save_json(JOB_FILE, job_data)
        await interaction.response.send_message(f"👋 {interaction.user.mention} telah berhenti dari pekerjaannya.")

    # === /kerja_status ===
    @app_commands.command(name="kerja_status", description="Lihat status pekerjaan")
    @app_commands.describe(member="Lihat status pekerjaan member tertentu")
    async def status_kerja(self, interaction: discord.Interaction, member: discord.Member = None):
        member = member or interaction.user
        job_data = load_json(JOB_FILE)
        user_id = str(member.id)

        if user_id not in job_data:
            return await interaction.response.send_message(f"ℹ️ {member.display_name} belum punya pekerjaan.", ephemeral=True)

        info = job_data[user_id]
        embed = discord.Embed(
            title=f"📋 Status Pekerjaan {member.display_name}",
            description=f"👷 Pekerjaan: **{info['pekerjaan'].capitalize()}**\n📈 Level: **{info['level']}**\n⭐ Pengalaman: **{info['pengalaman']}/100**",
            color=discord.Color.teal()
        )
        await interaction.response.send_message(embed=embed)

    # === Loop penggajian otomatis ===
    @tasks.loop(hours=1)
    async def penggajian_otomatis(self):
        job_data = load_json(JOB_FILE)
        ekonomi_data = load_json(DATA_FILE)
        total_gaji = 0

        for user_id, info in job_data.items():
            pekerjaan = info["pekerjaan"]
            level = info["level"]
            xp = info["pengalaman"]

            gaji = GAJI_PEKERJAAN.get(pekerjaan, 100)
            gaji_total = int(gaji + (level * 10))

            if user_id not in ekonomi_data:
                ekonomi_data[user_id] = {"uang": 0}
            ekonomi_data[user_id]["uang"] += gaji_total
            total_gaji += gaji_total

            # Tambah pengalaman
            xp += 10
            if xp >= 100:
                info["level"] += 1
                info["pengalaman"] = 0
            else:
                info["pengalaman"] = xp

        save_json(DATA_FILE, ekonomi_data)
        save_json(JOB_FILE, job_data)

        for guild in self.bot.guilds:
            channel = discord.utils.get(guild.text_channels, name="kantor-rw")
            if channel:
                await channel.send(f"💼 Sistem RW: Telah menggaji seluruh warga, total {total_gaji} Koin Kampung dibagikan!")

    @penggajian_otomatis.before_loop
    async def before_penggajian_otomatis(self):
        await self.bot.wait_until_ready()

async def setup(bot):
    await bot.add_cog(Pekerjaan(bot))