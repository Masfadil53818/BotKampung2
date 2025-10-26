import discord
from discord import app_commands
from discord.ext import commands
import json
import os

DATA_FILE = "data/warga.json"

# Pastikan folder data ada
os.makedirs("data", exist_ok=True)
if not os.path.exists(DATA_FILE):
    with open(DATA_FILE, "w") as f:
        json.dump({}, f)

def load_data():
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

class Warga(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # 📋 /daftar
    @app_commands.command(name="daftar", description="Daftar sebagai warga RW.")
    async def daftar(self, interaction: discord.Interaction, nama: str, umur: int, alamat: str):
        user_id = str(interaction.user.id)
        data = load_data()

        if user_id in data:
            return await interaction.response.send_message("⚠️ Kamu sudah terdaftar sebagai warga RW!", ephemeral=True)

        data[user_id] = {
            "nama": nama,
            "umur": umur,
            "alamat": alamat,
            "status": "Aktif"
        }
        save_data(data)

        await interaction.response.send_message(
            f"🏘️ **Pendaftaran Berhasil!**\nNama: **{nama}**\nUmur: **{umur}**\nAlamat: **{alamat}**",
            ephemeral=True
        )

    # 🪪 /identitas
    @app_commands.command(name="identitas", description="Lihat identitasmu sebagai warga RW.")
    async def identitas(self, interaction: discord.Interaction):
        user_id = str(interaction.user.id)
        data = load_data()

        if user_id not in data:
            return await interaction.response.send_message("⚠️ Kamu belum terdaftar. Gunakan `/daftar` dulu!", ephemeral=True)

        warga = data[user_id]
        embed = discord.Embed(
            title="🪪 Kartu Warga RW",
            color=discord.Color.green()
        )
        embed.add_field(name="👤 Nama", value=warga["nama"], inline=False)
        embed.add_field(name="🎂 Umur", value=warga["umur"], inline=True)
        embed.add_field(name="📍 Alamat", value=warga["alamat"], inline=False)
        embed.add_field(name="📜 Status", value=warga["status"], inline=True)
        embed.set_footer(text=f"Warga RW Official — {interaction.user.name}")

        await interaction.response.send_message(embed=embed, ephemeral=True)

    # 📊 /warga_list
    @app_commands.command(name="warga_list", description="Lihat daftar seluruh warga RW.")
    async def warga_list(self, interaction: discord.Interaction):
        data = load_data()
        if not data:
            return await interaction.response.send_message("🚫 Belum ada warga yang terdaftar.", ephemeral=True)

        embed = discord.Embed(
            title="🏠 Daftar Warga RW",
            color=discord.Color.blue()
        )

        for user_id, info in data.items():
            member = interaction.guild.get_member(int(user_id))
            nama_display = member.name if member else f"UserID {user_id}"
            embed.add_field(
                name=f"{nama_display}",
                value=f"Nama: **{info['nama']}**\nAlamat: **{info['alamat']}**\nStatus: **{info['status']}**",
                inline=False
            )

        await interaction.response.send_message(embed=embed, ephemeral=False)

    # 🧑‍💼 /ubah_status (hanya RW atau admin)
    @app_commands.command(name="ubah_status", description="Ubah status warga (khusus RW).")
    @app_commands.describe(
        warga="Pilih warga yang akan diubah statusnya",
        status="Masukkan status baru (Aktif, Nonaktif, Dalam Pengawasan)"
    )
    async def ubah_status(self, interaction: discord.Interaction, warga: discord.Member, status: str):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("🚫 Hanya RW atau admin yang bisa ubah status warga.", ephemeral=True)

        data = load_data()
        user_id = str(warga.id)
        if user_id not in data:
            return await interaction.response.send_message("⚠️ Warga ini belum terdaftar.", ephemeral=True)

        data[user_id]["status"] = status
        save_data(data)

        await interaction.response.send_message(
            f"✅ Status warga **{warga.display_name}** telah diubah menjadi **{status}**",
            ephemeral=False
        )

async def setup(bot):
    await bot.add_cog(Warga(bot))
