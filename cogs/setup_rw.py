import discord
from discord.ext import commands
from discord import app_commands

class SetupRW(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="setup_rw", description="Buat sistem RW lengkap (kategori, channel, role) 🏗️")
    @app_commands.checks.has_permissions(administrator=True)
    async def setup_rw(self, interaction: discord.Interaction):
        guild = interaction.guild
        categories = {
            "🏡 RUKUN WARGA": ["📢│pengumuman-rw", "💬│obrolan-umum", "🎉│kegiatan-rw"],
            "⚖️ PEMERINTAHAN RW": ["🗂️│balai-rw", "⚖️│sidang-rw"],
            "🚨 KEAMANAN RW": ["🧾│laporan-warga", "🚓│catatan-keamanan"],
        }

        # Buat kategori dan channel
        for cat, ch_list in categories.items():
            category = discord.utils.get(guild.categories, name=cat)
            if not category:
                category = await guild.create_category(cat)
            for ch_name in ch_list:
                if not discord.utils.get(guild.text_channels, name=ch_name.replace("│", "").replace(" ", "-")):
                    await guild.create_text_channel(ch_name, category=category)

        # Buat role dasar RW
        roles = ["Ketua RW", "Wakil RW", "Satpam RW", "Warga Tetap", "Warga Baru"]
        created = []
        for r in roles:
            if not discord.utils.get(guild.roles, name=r):
                await guild.create_role(name=r, reason="Setup RW Otomatis")
                created.append(r)

        embed = discord.Embed(
            title="🏗️ Struktur RW Kampung Berhasil Dibuat",
            description="Semua kategori, channel, dan role RW siap digunakan.",
            color=0x00ff99
        )
        embed.add_field(name="Role yang dibuat:", value=", ".join(created) if created else "Semua sudah ada")
        embed.set_footer(text="Bot RW Kampung Jongki 🌾")

        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(SetupRW(bot))
