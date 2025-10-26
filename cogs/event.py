import discord
from discord.ext import commands, tasks
from discord import app_commands
import random
import json, os
from datetime import datetime, timedelta

EVENT_FILE = "event_data.json"
EKONOMI_FILE = "ekonomi_data.json"

def load_json(path, default={}):
    if not os.path.exists(path):
        with open(path, "w") as f:
            json.dump(default, f)
    with open(path, "r") as f:
        return json.load(f)

def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=4)

class EventRW(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.cek_event_otomatis.start()

    def cog_unload(self):
        self.cek_event_otomatis.cancel()

    # === /event_buat ===
    @app_commands.command(name="event_buat", description="Buat event baru (Admin)")
    @app_commands.describe(nama_event="Nama event", durasi_menit="Durasi event (menit)", hadiah="Hadiah koin")
    async def event_buat(self, interaction: discord.Interaction, nama_event: str, durasi_menit: int, hadiah: int):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("❌ Kamu bukan admin!", ephemeral=True)

        event_data = load_json(EVENT_FILE)
        if "aktif" in event_data:
            return await interaction.response.send_message("⚠️ Masih ada event yang aktif!", ephemeral=True)

        selesai = (datetime.utcnow() + timedelta(minutes=durasi_menit)).isoformat()
        event_data["aktif"] = {
            "nama": nama_event,
            "hadiah": hadiah,
            "selesai": selesai,
            "peserta": []
        }
        save_json(EVENT_FILE, event_data)

        embed = discord.Embed(
            title=f"🎉 EVENT RW DIMULAI!",
            description=f"🏆 **{nama_event}**\n🕒 Durasi: {durasi_menit} menit\n🎁 Hadiah: {hadiah} koin kampung\n\nGunakan `/event_gabung` untuk ikut!",
            color=discord.Color.gold()
        )
        await interaction.response.send_message(embed=embed)

    # === /event_gabung ===
    @app_commands.command(name="event_gabung", description="Ikut event RW yang sedang berlangsung")
    async def event_gabung(self, interaction: discord.Interaction):
        event_data = load_json(EVENT_FILE)
        if "aktif" not in event_data:
            return await interaction.response.send_message("❌ Tidak ada event yang sedang berlangsung.", ephemeral=True)

        peserta = event_data["aktif"]["peserta"]
        user_id = str(interaction.user.id)
        if user_id in peserta:
            return await interaction.response.send_message("⚠️ Kamu sudah terdaftar di event ini.", ephemeral=True)

        peserta.append(user_id)
        save_json(EVENT_FILE, event_data)
        await interaction.response.send_message(f"🎉 {interaction.user.mention} berhasil ikut event **{event_data['aktif']['nama']}!**")

    # === /event_info ===
    @app_commands.command(name="event_info", description="Cek info event aktif")
    async def event_info(self, interaction: discord.Interaction):
        event_data = load_json(EVENT_FILE)
        if "aktif" not in event_data:
            return await interaction.response.send_message("❌ Tidak ada event aktif saat ini.", ephemeral=True)

        info = event_data["aktif"]
        selesai = datetime.fromisoformat(info["selesai"])
        sisa = selesai - datetime.utcnow()
        menit = max(int(sisa.total_seconds() // 60), 0)
        peserta = len(info["peserta"])

        embed = discord.Embed(
            title=f"🎊 EVENT AKTIF: {info['nama']}",
            description=f"🎁 Hadiah: {info['hadiah']} koin\n🕒 Sisa waktu: {menit} menit\n👥 Peserta: {peserta}",
            color=discord.Color.purple()
        )
        await interaction.response.send_message(embed=embed)

    # === Event otomatis cek selesai ===
    @tasks.loop(minutes=1)
    async def cek_event_otomatis(self):
        event_data = load_json(EVENT_FILE)
        ekonomi_data = load_json(EKONOMI_FILE)

        if "aktif" not in event_data:
            return

        info = event_data["aktif"]
        selesai = datetime.fromisoformat(info["selesai"])

        if datetime.utcnow() >= selesai:
            if not info["peserta"]:
                hasil = "❌ Event dibatalkan karena tidak ada peserta."
            else:
                pemenang_id = random.choice(info["peserta"])
                hadiah = info["hadiah"]
                if pemenang_id not in ekonomi_data:
                    ekonomi_data[pemenang_id] = {"uang": 0}
                ekonomi_data[pemenang_id]["uang"] += hadiah
                save_json(EKONOMI_FILE, ekonomi_data)
                hasil = f"🎉 Event **{info['nama']}** telah berakhir!\n🏆 Pemenangnya adalah <@{pemenang_id}> yang mendapatkan **{hadiah} koin kampung!**"

            del event_data["aktif"]
            save_json(EVENT_FILE, event_data)

            for guild in self.bot.guilds:
                channel = discord.utils.get(guild.text_channels, name="balai-desa")
                if channel:
                    await channel.send(hasil)

    @cek_event_otomatis.before_loop
    async def before_cek_event_otomatis(self):
        await self.bot.wait_until_ready()

async def setup(bot):
    await bot.add_cog(EventRW(bot))