import discord
from discord.ext import commands
from discord import app_commands
from datetime import datetime
import random

class SmartRW(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.laporan = []  # Simpan laporan warga sementara

    @app_commands.command(name="lapor", description="Kirim laporan ke RW (contoh: sampah menumpuk, keamanan, dll)")
    async def lapor(self, interaction: discord.Interaction, kategori: str, isi: str):
        laporan_baru = {
            "pelapor": interaction.user.name,
            "kategori": kategori,
            "isi": isi,
            "waktu": datetime.now().strftime("%d-%m-%Y %H:%M")
        }
        self.laporan.append(laporan_baru)

        embed = discord.Embed(
            title="🧾 Laporan Diterima!",
            description=f"**Pelapor:** {interaction.user.mention}\n**Kategori:** {kategori}\n**Isi:** {isi}",
            color=discord.Color.orange()
        )
        embed.set_footer(text="RW menerima laporan anda.")
        await interaction.response.send_message(embed=embed)

        # AI ringan: tanggapan otomatis
        tanggapan = {
            "sampah": "Petugas kebersihan akan segera diarahkan ke lokasi.",
            "keamanan": "Tim ronda RW akan segera mengecek lokasi.",
            "jalan": "Akan dikirim ke pihak RT dan Dinas terkait.",
            "lainnya": "Terima kasih atas laporan anda, akan segera kami tindak lanjuti."
        }

        key = kategori.lower()
        pesan_ai = tanggapan.get(key, tanggapan["lainnya"])
        await interaction.followup.send(f"🤖 **Smart RW:** {pesan_ai}")

    @app_commands.command(name="laporan_list", description="Lihat daftar laporan warga terbaru")
    async def laporan_list(self, interaction: discord.Interaction):
        if not self.laporan:
            await interaction.response.send_message("📭 Belum ada laporan dari warga.")
            return

        embed = discord.Embed(title="📋 Daftar Laporan Warga", color=discord.Color.green())
        for laporan in self.laporan[-10:]:
            embed.add_field(
                name=f"{laporan['kategori'].capitalize()} ({laporan['waktu']})",
                value=f"👤 {laporan['pelapor']}:\n{laporan['isi']}",
                inline=False
            )
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="status_rw", description="Lihat status kegiatan RW")
    async def status_rw(self, interaction: discord.Interaction):
        kegiatan = [
            "💬 Rapat RW sedang berlangsung",
            "🚶‍♂️ Tim ronda sedang patroli",
            "🧹 Kegiatan bersih desa berjalan",
            "🗂️ Pendataan warga baru",
            "📦 Pembagian sembako RW"
        ]
        status = random.choice(kegiatan)
        await interaction.response.send_message(f"📢 **Status RW saat ini:** {status}")

    @app_commands.command(name="statistik_rw", description="Lihat statistik laporan warga")
    async def statistik_rw(self, interaction: discord.Interaction):
        if not self.laporan:
            await interaction.response.send_message("📊 Belum ada data laporan.")
            return

        kategori_count = {}
        for laporan in self.laporan:
            kategori_count[laporan["kategori"]] = kategori_count.get(laporan["kategori"], 0) + 1

        stat_text = "\n".join([f"🔸 **{k}**: {v} laporan" for k, v in kategori_count.items()])
        embed = discord.Embed(title="📈 Statistik Laporan RW", description=stat_text, color=discord.Color.blue())
        await interaction.response.send_message(embed=embed)
async def setup(bot):
    # Hapus command lama supaya tidak duplikat
    try:
        bot.tree.remove_command("lapor", type=discord.AppCommandType.chat_input)
    except Exception:
        pass

    await bot.add_cog(SmartRW(bot))
