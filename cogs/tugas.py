import discord
from discord.ext import commands, tasks
from discord import app_commands
import json, os
from datetime import datetime

DATA_FILE = "tugas_data.json"

def load_data():
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w") as f:
            json.dump({}, f)
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

PEKERJAAN = {
    "Satpam RW": 150,
    "Petani": 120,
    "Tukang Kebun": 100,
    "Bendahara": 200,
    "Teknisi": 130
}

class TugasRW(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.gaji_otomatis.start()

    def cog_unload(self):
        self.gaji_otomatis.cancel()

    # === /kerja daftar kerja atau ambil kerja ===
    @app_commands.command(name="kerja_rw", description="Daftar pekerjaan RW atau ambil pekerjaan baru")
    @app_commands.describe(nama_pekerjaan="Masukkan nama pekerjaan (kosongkan untuk melihat daftar)")
    async def kerja_rw(self, interaction: discord.Interaction, nama_pekerjaan: str = None):
        data = load_data()
        user_id = str(interaction.user.id)

        # tampilkan daftar
        if not nama_pekerjaan:
            daftar = "\n".join([f"💼 {p} — 💰 {g} koin/jam" for p, g in PEKERJAAN.items()])
            embed = discord.Embed(
                title="📋 Daftar Pekerjaan RW",
                description=daftar,
                color=discord.Color.blurple()
            )
            embed.set_footer(text="Gunakan /kerja_rw [nama pekerjaan] untuk daftar kerja")
            await interaction.response.send_message(embed=embed, ephemeral=True)
            return

        nama_pekerjaan = nama_pekerjaan.title()
        if nama_pekerjaan not in PEKERJAAN:
            await interaction.response.send_message("❌ Pekerjaan tidak ditemukan!", ephemeral=True)
            return

        if user_id in data:
            await interaction.response.send_message("⚠️ Kamu sudah punya pekerjaan!", ephemeral=True)
            return

        data[user_id] = {
            "nama": interaction.user.name,
            "pekerjaan": nama_pekerjaan,
            "gaji": PEKERJAAN[nama_pekerjaan],
            "uang": 0,
            "terakhir_gajian": str(datetime.utcnow())
        }
        save_data(data)

        await interaction.response.send_message(
            f"✅ {interaction.user.mention} kini bekerja sebagai **{nama_pekerjaan}**.\n"
            f"Gaji: 💰 {PEKERJAAN[nama_pekerjaan]} koin/jam",
            ephemeral=True
        )

    # === /resign berhenti kerja ===
    @app_commands.command(name="resign", description="Berhenti dari pekerjaan saat ini")
    async def resign(self, interaction: discord.Interaction):
        data = load_data()
        user_id = str(interaction.user.id)

        if user_id not in data:
            await interaction.response.send_message("❌ Kamu belum punya pekerjaan!", ephemeral=True)
            return

        pekerjaan = data[user_id]["pekerjaan"]
        del data[user_id]
        save_data(data)

        await interaction.response.send_message(f"👋 Kamu telah berhenti dari pekerjaan **{pekerjaan}**.", ephemeral=True)

    # === /statuskerja cek status ===
    @app_commands.command(name="statuskerja", description="Lihat status pekerjaanmu")
    @app_commands.describe(member="Cek status kerja warga lain (opsional)")
    async def statuskerja(self, interaction: discord.Interaction, member: discord.Member = None):
        member = member or interaction.user
        data = load_data()
        user_id = str(member.id)

        if user_id not in data:
            await interaction.response.send_message(f"💼 {member.display_name} belum punya pekerjaan.", ephemeral=True)
            return

        info = data[user_id]
        embed = discord.Embed(
            title=f"👷 Status Kerja {member.display_name}",
            color=discord.Color.blurple()
        )
        embed.add_field(name="Pekerjaan", value=info["pekerjaan"])
        embed.add_field(name="Gaji/jam", value=f"{info['gaji']} koin")
        embed.add_field(name="Tabungan", value=f"{info['uang']} koin")
        embed.add_field(name="Terakhir Gajian", value=info["terakhir_gajian"].split('.')[0])
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # === sistem gaji otomatis ===
    @tasks.loop(hours=1)
    async def gaji_otomatis(self):
        data = load_data()
        if not data:
            return

        total_dibayar = 0
        for user_id, info in data.items():
            gaji = info["gaji"]
            data[user_id]["uang"] += gaji
            data[user_id]["terakhir_gajian"] = str(datetime.utcnow())
            total_dibayar += gaji

            user = self.bot.get_user(int(user_id))
            if user:
                try:
                    await user.send(f"💰 Kamu menerima gaji **{gaji} koin** dari pekerjaan **{info['pekerjaan']}**.")
                except:
                    pass

        save_data(data)

        for guild in self.bot.guilds:
            channel = discord.utils.get(guild.text_channels, name="kantor-rw")
            if channel:
                await channel.send(f"📊 Gaji dibayarkan: total **{total_dibayar} koin** kepada warga bekerja.")

    @gaji_otomatis.before_loop
    async def before_gaji_otomatis(self):
        await self.bot.wait_until_ready()

async def setup(bot):
    await bot.add_cog(TugasRW(bot))
