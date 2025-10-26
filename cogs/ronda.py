import discord
from discord.ext import commands
from discord import app_commands
import json
import os
from datetime import datetime

DATA_PATH = "data/ronda.json"

class RondaRW(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        if not os.path.exists("data"):
            os.makedirs("data")
        if not os.path.exists(DATA_PATH):
            with open(DATA_PATH, "w") as f:
                json.dump({"jadwal": {}, "absen": {}}, f, indent=4)

    # 🔹 Helper untuk load & simpan data
    def load_data(self):
        with open(DATA_PATH, "r") as f:
            return json.load(f)

    def save_data(self, data):
        with open(DATA_PATH, "w") as f:
            json.dump(data, f, indent=4)

    # ───────────────────────────────
    # /atur_ronda — hanya RW yang bisa atur jadwal
    # ───────────────────────────────
    @app_commands.command(
        name="atur_ronda",
        description="Atur jadwal ronda RW 🕒"
    )
    @app_commands.describe(
        hari="Hari ronda",
        waktu="Jam ronda (contoh: 21:00)",
        lokasi="Tempat ronda"
    )
    async def atur_ronda(self, interaction: discord.Interaction, hari: str, waktu: str, lokasi: str):
        if not interaction.user.guild_permissions.manage_guild:
            return await interaction.response.send_message(
                "❌ Kamu tidak punya izin untuk mengatur jadwal ronda.", ephemeral=True
            )

        data = self.load_data()
        data["jadwal"] = {"hari": hari, "waktu": waktu, "lokasi": lokasi}
        data["absen"] = {}  # Reset absen baru
        self.save_data(data)

        embed = discord.Embed(
            title="📅 Jadwal Ronda RW Diperbarui",
            description=f"**Hari:** {hari}\n**Waktu:** {waktu}\n**Lokasi:** {lokasi}",
            color=discord.Color.green()
        )
        embed.set_footer(text=f"Diperbarui oleh {interaction.user.display_name}")
        await interaction.response.send_message(embed=embed)

    # ───────────────────────────────
    # /jadwal_ronda — lihat jadwal ronda
    # ───────────────────────────────
    @app_commands.command(name="jadwal_ronda", description="Lihat jadwal ronda RW")
    async def jadwal_ronda(self, interaction: discord.Interaction):
        data = self.load_data()
        if not data["jadwal"]:
            return await interaction.response.send_message(
                "❌ Jadwal ronda belum diatur.", ephemeral=True
            )

        jadwal = data["jadwal"]
        embed = discord.Embed(
            title="🕓 Jadwal Ronda RW",
            description=f"**Hari:** {jadwal['hari']}\n**Waktu:** {jadwal['waktu']}\n**Lokasi:** {jadwal['lokasi']}",
            color=discord.Color.blurple()
        )
        await interaction.response.send_message(embed=embed)

    # ───────────────────────────────
    # /absen_ronda — warga absen
    # ───────────────────────────────
    @app_commands.command(
        name="absen_ronda",
        description="Absen kehadiran ronda malam 📝"
    )
    @app_commands.describe(status="Pilih status kehadiran ronda")
    @app_commands.choices(status=[
        app_commands.Choice(name="Hadir", value="Hadir"),
        app_commands.Choice(name="Tidak Hadir", value="Tidak Hadir")
    ])
    async def absen_ronda(self, interaction: discord.Interaction, status: app_commands.Choice[str]):
        user_id = str(interaction.user.id)
        data = self.load_data()
        data["absen"][user_id] = status.value
        self.save_data(data)

        await interaction.response.send_message(
            f"✅ Absen ronda kamu telah disimpan sebagai **{status.value}**!", ephemeral=True
        )

    # ───────────────────────────────
    # /daftar_absen — lihat daftar kehadiran
    # ───────────────────────────────
    @app_commands.command(name="daftar_absen", description="Lihat daftar absen ronda")
    async def daftar_absen(self, interaction: discord.Interaction):
        if not interaction.user.guild_permissions.manage_guild:
            return await interaction.response.send_message(
                "❌ Hanya pengurus RW yang bisa menggunakan command ini.", ephemeral=True
            )

        data = self.load_data()
        absen = data.get("absen", {})

        if not absen:
            return await interaction.response.send_message(
                "📭 Belum ada absen yang dicatat.", ephemeral=True
            )

        hadir = [f"<@{uid}>" for uid, status in absen.items() if status == "Hadir"]
        tidak = [f"<@{uid}>" for uid, status in absen.items() if status != "Hadir"]

        embed = discord.Embed(
            title="📋 Daftar Absen Ronda",
            color=discord.Color.orange()
        )
        embed.add_field(
            name="✅ Hadir",
            value="\n".join(hadir) if hadir else "Tidak ada",
            inline=False
        )
        embed.add_field(
            name="❌ Tidak Hadir",
            value="\n".join(tidak) if tidak else "Tidak ada",
            inline=False
        )
        embed.set_footer(text=f"Total warga: {len(absen)}")

        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    # Hapus command lama supaya tidak duplikat
    try:
        bot.tree.remove_command("daftar_absen", type=discord.AppCommandType.chat_input)
    except Exception:
        pass

    await bot.add_cog(RondaRW(bot))