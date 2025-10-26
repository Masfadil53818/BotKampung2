import discord
from discord.ext import commands
from discord import app_commands
import json, os, datetime

DATA_DIR = "data"
KAS_FILE = os.path.join(DATA_DIR, "kas.json")

os.makedirs(DATA_DIR, exist_ok=True)
if not os.path.exists(KAS_FILE):
    with open(KAS_FILE, "w") as f:
        json.dump({"saldo": 0, "transaksi": []}, f, indent=4)


def load_kas():
    with open(KAS_FILE, "r") as f:
        return json.load(f)

def save_kas(data):
    with open(KAS_FILE, "w") as f:
        json.dump(data, f, indent=4)


class KasRW(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # 💰 /catat_iuran
    @app_commands.command(name="catat_iuran", description="Catat iuran dari warga (hanya RW).")
    @app_commands.describe(
        warga="Pilih warga yang membayar iuran",
        jumlah="Jumlah uang yang dibayarkan (angka saja)",
        keterangan="Keterangan tambahan (optional)"
    )
    async def catat_iuran(self, interaction: discord.Interaction, warga: discord.Member, jumlah: int, keterangan: str = "Iuran bulanan"):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("🚫 Hanya RW yang bisa mencatat iuran.", ephemeral=True)

        kas = load_kas()
        kas["saldo"] += jumlah
        kas["transaksi"].append({
            "tipe": "Pemasukan",
            "nama": warga.display_name,
            "jumlah": jumlah,
            "keterangan": keterangan,
            "tanggal": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        })
        save_kas(kas)

        embed = discord.Embed(
            title="💰 Iuran Warga Tercatat",
            description=f"👤 **{warga.mention}** membayar Rp{jumlah:,}\n🗒️ {keterangan}",
            color=discord.Color.green()
        )
        embed.set_footer(text=f"Dicatat oleh {interaction.user.display_name}")

        await interaction.response.send_message(embed=embed)

        # kirim notifikasi ke channel kas
        channel = discord.utils.get(interaction.guild.text_channels, name="laporan-kas")
        if channel:
            await channel.send(embed=embed)

    # 💸 /catat_pengeluaran
    @app_commands.command(name="catat_pengeluaran", description="Catat pengeluaran kas RW (hanya RW).")
    @app_commands.describe(
        jumlah="Jumlah pengeluaran",
        keterangan="Untuk keperluan apa pengeluaran ini"
    )
    async def catat_pengeluaran(self, interaction: discord.Interaction, jumlah: int, keterangan: str):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("🚫 Hanya RW yang bisa mencatat pengeluaran.", ephemeral=True)

        kas = load_kas()
        kas["saldo"] -= jumlah
        kas["transaksi"].append({
            "tipe": "Pengeluaran",
            "nama": "RW",
            "jumlah": jumlah,
            "keterangan": keterangan,
            "tanggal": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        })
        save_kas(kas)

        embed = discord.Embed(
            title="📉 Pengeluaran RW",
            description=f"💸 Rp{jumlah:,}\n🗒️ {keterangan}",
            color=discord.Color.red()
        )
        embed.set_footer(text=f"Dicatat oleh {interaction.user.display_name}")

        await interaction.response.send_message(embed=embed)
        channel = discord.utils.get(interaction.guild.text_channels, name="laporan-kas")
        if channel:
            await channel.send(embed=embed)

    # 📊 /cek_kas
    @app_commands.command(name="cek_kas", description="Lihat saldo kas RW saat ini.")
    async def cek_kas(self, interaction: discord.Interaction):
        kas = load_kas()
        saldo = kas["saldo"]

        embed = discord.Embed(
            title="📊 Saldo Kas RW",
            description=f"💵 Saldo saat ini: **Rp{saldo:,}**",
            color=discord.Color.blue()
        )
        await interaction.response.send_message(embed=embed)

    # 🧾 /riwayat_kas
    @app_commands.command(name="riwayat_kas", description="Lihat daftar transaksi terakhir kas RW.")
    async def riwayat_kas(self, interaction: discord.Interaction):
        kas = load_kas()
        transaksi = kas["transaksi"][-10:]  # tampilkan 10 terakhir

        if not transaksi:
            return await interaction.response.send_message("📭 Belum ada transaksi kas.", ephemeral=True)

        embed = discord.Embed(title="🧾 Riwayat Transaksi Kas RW", color=discord.Color.gold())
        for t in transaksi:
            emoji = "🟢" if t["tipe"] == "Pemasukan" else "🔴"
            embed.add_field(
                name=f"{emoji} {t['tipe']} - {t['tanggal']}",
                value=f"👤 {t['nama']}\n💵 Rp{t['jumlah']:,}\n🗒️ {t['keterangan']}",
                inline=False
            )

        await interaction.response.send_message(embed=embed, ephemeral=False)


async def setup(bot):
    await bot.add_cog(KasRW(bot))
