import discord
from discord import app_commands
from discord.ext import commands
import json, os, datetime

DATA_FILE = "data/laporan.json"

os.makedirs("data", exist_ok=True)
if not os.path.exists(DATA_FILE):
    with open(DATA_FILE, "w") as f:
        json.dump([], f)

def load_data():
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

class Keamanan(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # 📝 /lapor
    @app_commands.command(name="lapor", description="Laporkan kejadian di lingkungan RW.")
    @app_commands.describe(
        kategori="Kategori laporan (contoh: keamanan, kehilangan, gangguan)",
        isi="Isi laporan secara singkat"
    )
    async def lapor(self, interaction: discord.Interaction, kategori: str, isi: str):
        data = load_data()
        waktu = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        laporan = {
            "id": len(data) + 1,
            "pelapor": interaction.user.id,
            "kategori": kategori,
            "isi": isi,
            "waktu": waktu,
            "status": "Diproses"
        }
        data.append(laporan)
        save_data(data)

        embed = discord.Embed(
            title="🧾 Laporan Baru Diterima",
            color=discord.Color.orange()
        )
        embed.add_field(name="👤 Pelapor", value=interaction.user.mention, inline=False)
        embed.add_field(name="📂 Kategori", value=kategori, inline=True)
        embed.add_field(name="🕒 Waktu", value=waktu, inline=True)
        embed.add_field(name="💬 Isi Laporan", value=isi, inline=False)
        embed.set_footer(text="Laporan sedang diproses oleh Satpam RW")

        await interaction.response.send_message("✅ Laporan kamu telah dikirim ke RW & Satpam.", ephemeral=True)

        # kirim ke channel log jika ada
        log_channel = discord.utils.get(interaction.guild.text_channels, name="laporan-rw")
        if log_channel:
            await log_channel.send(embed=embed)

    # 👀 /cek_laporan
    @app_commands.command(name="cek_laporan", description="Lihat daftar semua laporan yang masuk.")
    async def cek_laporan(self, interaction: discord.Interaction):
        data = load_data()
        if not data:
            return await interaction.response.send_message("🚫 Belum ada laporan yang masuk.", ephemeral=True)

        embed = discord.Embed(
            title="📋 Daftar Laporan RW",
            color=discord.Color.gold()
        )
        for laporan in data[-10:]:
            pelapor = interaction.guild.get_member(laporan["pelapor"])
            nama_pelapor = pelapor.display_name if pelapor else "Tidak diketahui"
            embed.add_field(
                name=f"#{laporan['id']} — {laporan['kategori']}",
                value=(
                    f"👤 {nama_pelapor}\n"
                    f"🕒 {laporan['waktu']}\n"
                    f"💬 {laporan['isi']}\n"
                    f"📌 Status: **{laporan['status']}**"
                ),
                inline=False
            )

        await interaction.response.send_message(embed=embed, ephemeral=False)

    # 🧹 /selesaikan_laporan (khusus RW / Satpam)
    @app_commands.command(name="selesaikan_laporan", description="Tandai laporan sudah selesai (khusus RW/Satpam).")
    @app_commands.describe(id="ID laporan yang ingin diselesaikan")
    async def selesaikan_laporan(self, interaction: discord.Interaction, id: int):
        if not interaction.user.guild_permissions.manage_messages:
            return await interaction.response.send_message("🚫 Hanya RW atau Satpam yang bisa menyelesaikan laporan.", ephemeral=True)

        data = load_data()
        for laporan in data:
            if laporan["id"] == id:
                laporan["status"] = "Selesai"
                save_data(data)
                await interaction.response.send_message(f"✅ Laporan #{id} telah ditandai sebagai **Selesai**.")
                return

        await interaction.response.send_message("⚠️ Laporan dengan ID itu tidak ditemukan.", ephemeral=True)

    # 🧾 /hapus_laporan (admin only)
    @app_commands.command(name="hapus_laporan", description="Hapus laporan dari arsip (khusus RW).")
    @app_commands.describe(id="ID laporan yang ingin dihapus")
    async def hapus_laporan(self, interaction: discord.Interaction, id: int):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("🚫 Hanya RW atau admin yang bisa hapus laporan.", ephemeral=True)

        data = load_data()
        baru = [lap for lap in data if lap["id"] != id]
        if len(baru) == len(data):
            return await interaction.response.send_message("⚠️ Tidak ditemukan laporan dengan ID tersebut.", ephemeral=True)

        save_data(baru)
        await interaction.response.send_message(f"🗑️ Laporan #{id} berhasil dihapus dari arsip.", ephemeral=False)

async def setup(bot):
    await bot.add_cog(Keamanan(bot))
