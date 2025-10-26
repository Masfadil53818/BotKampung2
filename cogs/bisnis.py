import discord
from discord.ext import commands
from discord import app_commands
import json, os

TOKO_FILE = "toko_data.json"

def load_json(path, default={}):
    if not os.path.exists(path):
        with open(path, "w") as f:
            json.dump(default, f)
    with open(path, "r") as f:
        return json.load(f)

def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=4)

class Bisnis(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # === Buka toko ===
    @app_commands.command(name="toko_buka", description="Buka toko baru")
    @app_commands.describe(nama_toko="Nama toko yang ingin dibuat")
    async def buka_toko(self, interaction: discord.Interaction, nama_toko: str):
        toko_data = load_json(TOKO_FILE)
        user_id = str(interaction.user.id)

        if user_id in toko_data:
            return await interaction.response.send_message(
                "⚠️ Kamu sudah memiliki toko! Gunakan `/toko_tutup` jika ingin menutupnya.", ephemeral=True
            )

        toko_data[user_id] = {"nama": nama_toko, "barang": {}}
        save_json(TOKO_FILE, toko_data)

        await interaction.response.send_message(f"🏪 {interaction.user.mention} telah membuka toko bernama **{nama_toko}**!")

    # === Tambah barang ===
    @app_commands.command(name="toko_tambah", description="Tambah barang ke toko kamu")
    @app_commands.describe(nama_barang="Nama barang", harga="Harga barang")
    async def tambah_barang(self, interaction: discord.Interaction, nama_barang: str, harga: int):
        toko_data = load_json(TOKO_FILE)
        user_id = str(interaction.user.id)

        if user_id not in toko_data:
            return await interaction.response.send_message(
                "❌ Kamu belum membuka toko! Gunakan `/toko_buka <nama_toko>` dulu.", ephemeral=True
            )

        toko_data[user_id]["barang"][nama_barang] = harga
        save_json(TOKO_FILE, toko_data)

        await interaction.response.send_message(f"🛍️ Barang **{nama_barang}** telah ditambahkan ke toko kamu dengan harga **{harga} Koin.**")

    # === Lihat daftar toko ===
    @app_commands.command(name="toko_daftar", description="Lihat daftar toko kampung")
    async def daftar_toko(self, interaction: discord.Interaction):
        toko_data = load_json(TOKO_FILE)
        if not toko_data:
            return await interaction.response.send_message("❌ Belum ada toko di kampung ini.", ephemeral=True)

        embed = discord.Embed(title="🏪 Daftar Toko Kampung", color=discord.Color.green())
        for uid, info in toko_data.items():
            member = interaction.guild.get_member(int(uid))
            nama = info["nama"]
            jumlah = len(info["barang"])
            embed.add_field(
                name=f"{nama} ({member.display_name if member else 'Warga'})",
                value=f"{jumlah} barang dijual",
                inline=False
            )
        await interaction.response.send_message(embed=embed)

    # === Lihat barang toko ===
    @app_commands.command(name="toko_lihat", description="Lihat barang di toko seseorang")
    @app_commands.describe(member="Pilih pemilik toko")
    async def lihat_toko(self, interaction: discord.Interaction, member: discord.Member):
        toko_data = load_json(TOKO_FILE)
        user_id = str(member.id)

        if user_id not in toko_data:
            return await interaction.response.send_message("❌ Toko tidak ditemukan!", ephemeral=True)

        barang = toko_data[user_id]["barang"]
        if not barang:
            return await interaction.response.send_message("📭 Toko ini belum memiliki barang dijual.", ephemeral=True)

        embed = discord.Embed(title=f"🛒 Barang di Toko {toko_data[user_id]['nama']}", color=discord.Color.orange())
        for nama, harga in barang.items():
            embed.add_field(name=nama, value=f"{harga} Koin", inline=True)

        await interaction.response.send_message(embed=embed)

    # === Tutup toko ===
    @app_commands.command(name="toko_tutup", description="Tutup toko kamu")
    async def tutup_toko(self, interaction: discord.Interaction):
        toko_data = load_json(TOKO_FILE)
        user_id = str(interaction.user.id)

        if user_id not in toko_data:
            return await interaction.response.send_message("❌ Kamu belum memiliki toko!", ephemeral=True)

        del toko_data[user_id]
        save_json(TOKO_FILE, toko_data)
        await interaction.response.send_message(f"🏚️ {interaction.user.mention} telah menutup tokonya.")

# === Setup Cog ===
async def setup(bot: commands.Bot):
    await bot.add_cog(Bisnis(bot))
