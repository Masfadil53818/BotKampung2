import discord
from discord import app_commands
from discord.ext import commands, tasks
import datetime, json, os

DATA_DIR = "data"
RAPAT_FILE = os.path.join(DATA_DIR, "rapat.json")
ABSEN_FILE = os.path.join(DATA_DIR, "absen.json")

os.makedirs(DATA_DIR, exist_ok=True)

if not os.path.exists(RAPAT_FILE):
    with open(RAPAT_FILE, "w") as f:
        json.dump([], f)

if not os.path.exists(ABSEN_FILE):
    with open(ABSEN_FILE, "w") as f:
        json.dump({}, f)


def load_json(file):
    with open(file, "r") as f:
        return json.load(f)

def save_json(file, data):
    with open(file, "w") as f:
        json.dump(data, f, indent=4)


class Pemerintahan(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.reminder_rapat.start()

    # 🗓️ /rapat_baru
    @app_commands.command(name="rapat_baru", description="Buat rapat RW baru dengan jadwal dan topik.")
    @app_commands.describe(
        topik="Topik rapat",
        tanggal="Tanggal rapat (format: YYYY-MM-DD HH:MM)"
    )
    async def rapat_baru(self, interaction: discord.Interaction, topik: str, tanggal: str):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("🚫 Hanya RW atau admin yang bisa buat rapat.", ephemeral=True)

        data = load_json(RAPAT_FILE)
        data.append({
            "id": len(data) + 1,
            "topik": topik,
            "tanggal": tanggal,
            "status": "Terjadwal",
            "dibuat_oleh": interaction.user.id
        })
        save_json(RAPAT_FILE, data)

        embed = discord.Embed(
            title="📢 Rapat RW Baru Diumumkan",
            description=f"🗓️ **Topik:** {topik}\n🕒 **Waktu:** {tanggal}",
            color=discord.Color.blue()
        )
        embed.set_footer(text="Warga diharapkan hadir tepat waktu.")

        await interaction.response.send_message("✅ Rapat RW berhasil dibuat dan diumumkan!", ephemeral=True)
        channel = discord.utils.get(interaction.guild.text_channels, name="pengumuman-rw")
        if channel:
            await channel.send("@everyone", embed=embed)

    # ✅ /absen
    @app_commands.command(name="absen", description="Absen hadir pada rapat RW.")
    async def absen(self, interaction: discord.Interaction):
        rapat_data = load_json(RAPAT_FILE)
        if not rapat_data:
            return await interaction.response.send_message("📭 Belum ada rapat yang dijadwalkan.", ephemeral=True)

        rapat = rapat_data[-1]  # ambil rapat terbaru
        absen_data = load_json(ABSEN_FILE)

        rapat_id = str(rapat["id"])
        if rapat_id not in absen_data:
            absen_data[rapat_id] = []

        if interaction.user.id in absen_data[rapat_id]:
            return await interaction.response.send_message("✅ Kamu sudah absen di rapat ini!", ephemeral=True)

        absen_data[rapat_id].append(interaction.user.id)
        save_json(ABSEN_FILE, absen_data)

        await interaction.response.send_message(f"🗳️ Terima kasih {interaction.user.display_name}, absensi kamu tercatat untuk rapat '{rapat['topik']}'.")

    # 📋 /daftar_absen
    @app_commands.command(name="daftar_absen", description="Lihat siapa saja yang hadir dalam rapat terakhir (khusus RW).")
    async def daftar_absen(self, interaction: discord.Interaction):
        if not interaction.user.guild_permissions.manage_messages:
            return await interaction.response.send_message("🚫 Hanya RW atau sekretaris yang dapat melihat daftar absen.", ephemeral=True)

        rapat_data = load_json(RAPAT_FILE)
        absen_data = load_json(ABSEN_FILE)

        if not rapat_data:
            return await interaction.response.send_message("📭 Tidak ada rapat yang dijadwalkan.", ephemeral=True)

        rapat = rapat_data[-1]
        hadir = absen_data.get(str(rapat["id"]), [])

        embed = discord.Embed(
            title=f"📋 Daftar Hadir Rapat: {rapat['topik']}",
            color=discord.Color.green()
        )

        if not hadir:
            embed.description = "Belum ada warga yang absen."
        else:
            daftar_mention = []
            for uid in hadir:
                member = interaction.guild.get_member(uid)
                if member:
                    daftar_mention.append(f"• {member.mention}")
            embed.description = "\n".join(daftar_mention)

        await interaction.response.send_message(embed=embed, ephemeral=False)

    # 🏁 /tutup_rapat
    @app_commands.command(name="tutup_rapat", description="Tutup rapat RW yang sedang berlangsung.")
    async def tutup_rapat(self, interaction: discord.Interaction):
        if not interaction.user.guild_permissions.administrator:
            return await interaction.response.send_message("🚫 Hanya RW yang dapat menutup rapat.", ephemeral=True)

        data = load_json(RAPAT_FILE)
        if not data:
            return await interaction.response.send_message("📭 Tidak ada rapat yang sedang berjalan.", ephemeral=True)

        rapat = data[-1]
        rapat["status"] = "Selesai"
        save_json(RAPAT_FILE, data)

        await interaction.response.send_message(f"✅ Rapat '{rapat['topik']}' telah resmi ditutup.")
        channel = discord.utils.get(interaction.guild.text_channels, name="pengumuman-rw")
        if channel:
            await channel.send(f"🏁 Rapat RW **'{rapat['topik']}'** telah selesai. Terima kasih atas partisipasi warga!")

    # 📝 /rapat_list
    @app_commands.command(name="rapat_list", description="Lihat semua rapat RW yang terjadwal.")
    async def rapat_list(self, interaction: discord.Interaction):
        data = load_json(RAPAT_FILE)
        if not data:
            return await interaction.response.send_message("📭 Belum ada rapat yang dijadwalkan.", ephemeral=True)

        embed = discord.Embed(title="📅 Daftar Rapat RW", color=discord.Color.blue())
        for rapat in data[-10:]:
            embed.add_field(
                name=f"#{rapat['id']} - {rapat['topik']}",
                value=f"🕒 {rapat['tanggal']} | Status: {rapat['status']}",
                inline=False
            )
        await interaction.response.send_message(embed=embed, ephemeral=False)

    # 📄 /rapat_detail
    @app_commands.command(name="rapat_detail", description="Lihat detail rapat tertentu.")
    @app_commands.describe(id="ID rapat yang ingin dilihat")
    async def rapat_detail(self, interaction: discord.Interaction, id: int):
        data = load_json(RAPAT_FILE)
        absen_data = load_json(ABSEN_FILE)
        rapat = next((r for r in data if r["id"] == id), None)
        if not rapat:
            return await interaction.response.send_message("❌ Rapat dengan ID itu tidak ditemukan.", ephemeral=True)

        hadir = absen_data.get(str(id), [])
        embed = discord.Embed(
            title=f"📄 Detail Rapat #{id} - {rapat['topik']}",
            color=discord.Color.purple()
        )
        embed.add_field(name="🕒 Waktu", value=rapat["tanggal"], inline=True)
        embed.add_field(name="Status", value=rapat["status"], inline=True)
        embed.add_field(name="Hadir", value=f"{len(hadir)} orang", inline=True)
        if hadir:
            daftar_mention = []
            for uid in hadir:
                member = interaction.guild.get_member(uid)
                if member:
                    daftar_mention.append(f"• {member.mention}")
            embed.add_field(name="Daftar Hadir", value="\n".join(daftar_mention), inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=False)

    # 🔔 Reminder rapat 15 menit sebelum
    @tasks.loop(minutes=1)
    async def reminder_rapat(self):
        now = datetime.datetime.now()
        rapat_data = load_json(RAPAT_FILE)

        for rapat in rapat_data:
            if rapat["status"] != "Terjadwal":
                continue
            try:
                rapat_time = datetime.datetime.strptime(rapat["tanggal"], "%Y-%m-%d %H:%M")
                diff = (rapat_time - now).total_seconds()
                if 0 < diff <= 900:  # 15 menit sebelum
                    for guild in self.bot.guilds:
                        channel = discord.utils.get(guild.text_channels, name="pengumuman-rw")
                        if channel:
                            await channel.send(f"🔔 Ingat! Rapat '{rapat['topik']}' akan dimulai dalam 15 menit.")
            except:
                continue

# Setup function untuk discord.py v2.x
async def setup(bot: commands.Bot):
    await bot.add_cog(Pemerintahan(bot))