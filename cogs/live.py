import discord
from discord.ext import commands, tasks
from datetime import datetime, date
import logging
from promiedos_api import (
    get_today_fixtures, get_live_fixtures,
    is_live, is_finished, is_featured_league, format_match_line
)
from cogs.fixtures import group_by_league
from config import Config

logger = logging.getLogger(__name__)


class LiveCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._prev: dict[str, dict] = {}        # estado anterior por match id
        self._summarized: set[str]  = set()     # partidos ya resumidos
        self._live_msg: discord.Message | None  = None
        self._today = date.today()

        self.live_loop.change_interval(seconds=Config.POLL_INTERVAL)
        self.live_loop.start()

    def cog_unload(self):
        self.live_loop.cancel()

    @tasks.loop(seconds=60)
    async def live_loop(self):
        # Resetear al cambiar de día
        if date.today() != self._today:
            self._prev.clear()
            self._summarized.clear()
            self._live_msg  = None
            self._today     = date.today()
            logger.info("🗓️ Nuevo día — estado reseteado")

        channel = self.bot.get_channel(Config.LIVE_CHANNEL_ID)
        if not channel:
            logger.warning(f"Canal no encontrado: {Config.LIVE_CHANNEL_ID}")
            return

        all_matches  = await get_today_fixtures()
        live_matches = [m for m in all_matches if is_live(m)]

        # Detectar cambios (goles y finales)
        await self._detect_changes(channel, all_matches)

        # Actualizar o eliminar scoreboard
        if live_matches:
            await self._update_scoreboard(channel, live_matches)
        elif self._live_msg:
            try:
                await self._live_msg.delete()
            except Exception:
                pass
            self._live_msg = None

    @live_loop.before_loop
    async def before_loop(self):
        await self.bot.wait_until_ready()
        logger.info(f"▶️ Live loop iniciado (cada {Config.POLL_INTERVAL}s)")

    # ── Detectar cambios ───────────────────────────────────────
    async def _detect_changes(self, channel, matches: list[dict]):
        summary_ch = self.bot.get_channel(Config.SUMMARY_CHANNEL_ID) or channel

        for m in matches:
            mid  = m["id"]
            if not mid:
                continue
            prev = self._prev.get(mid)

            if prev:
                # Detectar goles
                try:
                    ph = prev["home_score"] if isinstance(prev["home_score"], int) else -1
                    pa = prev["away_score"] if isinstance(prev["away_score"], int) else -1
                    ch = m["home_score"]    if isinstance(m["home_score"],    int) else -1
                    ca = m["away_score"]    if isinstance(m["away_score"],    int) else -1

                    if ch > ph >= 0:
                        await channel.send(embed=self._goal_embed(m, m["home"], ch, ca))
                    if ca > pa >= 0:
                        await channel.send(embed=self._goal_embed(m, m["away"], ch, ca))
                except Exception as e:
                    logger.debug(f"Error detectando gol: {e}")

                # Detectar fin de partido
                if (not is_finished(prev) and is_finished(m)
                        and mid not in self._summarized):
                    self._summarized.add(mid)
                    await summary_ch.send(embed=self._summary_embed(m))

            self._prev[mid] = m

    # ── Scoreboard en vivo ─────────────────────────────────────
    async def _update_scoreboard(self, channel, live_matches: list[dict]):
        embed = self._build_live_embed(live_matches)
        try:
            if self._live_msg:
                await self._live_msg.edit(embed=embed)
            else:
                self._live_msg = await channel.send(embed=embed)
        except discord.NotFound:
            self._live_msg = await channel.send(embed=embed)
        except Exception as e:
            logger.error(f"Error actualizando scoreboard: {e}")

    def _build_live_embed(self, matches: list[dict]) -> discord.Embed:
        embed = discord.Embed(
            title="🟢 Partidos EN VIVO",
            color=0x2ecc71,
            timestamp=datetime.now()
        )
        grouped = group_by_league(matches)
        for league, games in sorted(grouped.items()):
            star  = "⭐ " if is_featured_league(league) else ""
            lines = [format_match_line(m) for m in games]
            value = "\n".join(lines)
            if len(value) > 1024:
                value = value[:1021] + "..."
            embed.add_field(name=f"{star}{league}", value=value, inline=False)
        embed.set_footer(text=f"promiedos.com.ar · cada {Config.POLL_INTERVAL}s")
        return embed

    # ── Embeds auxiliares ──────────────────────────────────────
    def _goal_embed(self, m: dict, scorer: str, sh: int, sa: int) -> discord.Embed:
        embed = discord.Embed(
            title="⚽ ¡GOOOOOL!",
            description=(
                f"**{m['home']}** {sh} - {sa} **{m['away']}**\n"
                f"Convierte: **{scorer}**"
            ),
            color=0xf1c40f,
            timestamp=datetime.now()
        )
        embed.set_footer(text=f"{m['league']} · promiedos.com.ar")
        if m["minute"]:
            embed.add_field(name="⏱️ Minuto", value=m["minute"])
        return embed

    def _summary_embed(self, m: dict) -> discord.Embed:
        h, a = m["home_score"], m["away_score"]
        embed = discord.Embed(
            title="🔴 Partido Finalizado",
            description=f"**{m['home']}** {h} - {a} **{m['away']}**",
            color=0xe74c3c,
            timestamp=datetime.now()
        )
        embed.set_footer(text=f"{m['league']} · promiedos.com.ar")
        return embed


async def setup(bot):
    await bot.add_cog(LiveCog(bot))
