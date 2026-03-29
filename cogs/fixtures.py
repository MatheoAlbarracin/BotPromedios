import discord
from discord.ext import commands
from discord import app_commands
from promiedos_api import (
    get_today_fixtures, is_live, is_featured_league, format_match_line
)
import logging

logger = logging.getLogger(__name__)

MAX_FIELD_VALUE = 1024


def group_by_league(matches: list[dict]) -> dict[str, list[dict]]:
    grouped = {}
    for m in matches:
        grouped.setdefault(m["league"], []).append(m)
    return grouped


def build_embeds(matches: list[dict], title: str) -> list[discord.Embed]:
    if not matches:
        embed = discord.Embed(
            title=title,
            description="No hay partidos disponibles en este momento.",
            color=0x3498db
        )
        return [embed]

    grouped   = group_by_league(matches)
    embeds    = []
    current   = discord.Embed(title=title, color=0x2ecc71)
    field_count = 0

    for league, games in sorted(grouped.items()):
        star  = "⭐ " if is_featured_league(league) else ""
        lines = [format_match_line(m) for m in games]
        value = "\n".join(lines)
        if len(value) > MAX_FIELD_VALUE:
            value = value[:MAX_FIELD_VALUE - 3] + "..."

        if field_count >= 25:
            embeds.append(current)
            current     = discord.Embed(title=f"{title} (cont.)", color=0x2ecc71)
            field_count = 0

        current.add_field(name=f"{star}{league}", value=value, inline=False)
        field_count += 1

    embeds.append(current)
    return embeds


class FixturesCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="partidos", description="Muestra todos los partidos de hoy")
    async def partidos(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True)
        matches = await get_today_fixtures()
        for i, embed in enumerate(build_embeds(matches, "⚽ Partidos de hoy")):
            embed.set_footer(text="promiedos.com.ar")
            if i == 0:
                await interaction.followup.send(embed=embed)
            else:
                await interaction.followup.send(embed=embed)

    @app_commands.command(name="vivo", description="Muestra los partidos EN VIVO ahora mismo")
    async def vivo(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True)
        all_matches = await get_today_fixtures()
        live = [m for m in all_matches if is_live(m)]
        for embed in build_embeds(live, "🟢 Partidos EN VIVO"):
            embed.set_footer(text="promiedos.com.ar")
            await interaction.followup.send(embed=embed)

    @app_commands.command(name="buscar", description="Busca partidos de un equipo")
    @app_commands.describe(equipo="Nombre del equipo a buscar")
    async def buscar(self, interaction: discord.Interaction, equipo: str):
        await interaction.response.defer(thinking=True)
        all_matches = await get_today_fixtures()
        eq    = equipo.lower()
        found = [m for m in all_matches if eq in m["home"].lower() or eq in m["away"].lower()]
        for embed in build_embeds(found, f"🔍 Partidos de '{equipo}'"):
            embed.set_footer(text="promiedos.com.ar")
            await interaction.followup.send(embed=embed)

    @app_commands.command(name="liga", description="Muestra partidos de una liga")
    @app_commands.describe(nombre="Nombre de la liga (ej: libertadores, champions, primera nacional)")
    async def liga(self, interaction: discord.Interaction, nombre: str):
        await interaction.response.defer(thinking=True)
        all_matches = await get_today_fixtures()
        n     = nombre.lower()
        found = [m for m in all_matches if n in m["league"].lower()]
        for embed in build_embeds(found, f"🏆 Liga: {nombre}"):
            embed.set_footer(text="promiedos.com.ar")
            await interaction.followup.send(embed=embed)


async def setup(bot):
    await bot.add_cog(FixturesCog(bot))
