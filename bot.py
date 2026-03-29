import discord
from discord.ext import commands, tasks
import asyncio
import logging
from config import Config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    logger.info(f"✅ Bot conectado como {bot.user} (ID: {bot.user.id})")
    await bot.load_extension("cogs.fixtures")
    await bot.load_extension("cogs.live")
    logger.info("🔧 Cogs cargados correctamente")

    try:
        synced = await bot.tree.sync()
        logger.info(f"🌐 {len(synced)} slash commands sincronizados")
    except Exception as e:
        logger.error(f"Error sincronizando slash commands: {e}")

    channel = bot.get_channel(Config.LIVE_CHANNEL_ID)
    if channel:
        embed = discord.Embed(
            title="⚽ Promiedos Bot — Comandos disponibles",
            description="Resultados en vivo de fútbol directo en Discord. Datos de **promiedos.com.ar**",
            color=0x5865F2
        )
        embed.add_field(name="`/partidos`", value="Todos los partidos del día agrupados por liga.", inline=True)
        embed.add_field(name="`/vivo`", value="Solo los partidos **EN VIVO** ahora mismo.", inline=True)
        embed.add_field(name="`/buscar [equipo]`", value="Ej: `/buscar River`", inline=True)
        embed.add_field(name="`/liga [nombre]`", value="Ej: `/liga libertadores`", inline=True)
        embed.add_field(
            name="🤖 Funciones automáticas",
            value="🟢 Scoreboard en vivo\n⚽ Alertas de goles\n🔴 Resumen al finalizar",
            inline=False
        )
        embed.add_field(
            name="⭐ Ligas destacadas",
            value="Liga Profesional · Libertadores · Sudamericana · Champions · Europa League",
            inline=False
        )
        embed.set_footer(text="promiedos.com.ar · actualización cada 60 segundos")
        await channel.send(embed=embed)


@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return
    logger.error(f"Error en comando: {error}")


def main():
    if not Config.DISCORD_TOKEN:
        raise ValueError("❌ DISCORD_TOKEN no configurado en .env")
    if not Config.LIVE_CHANNEL_ID:
        raise ValueError("❌ LIVE_CHANNEL_ID no configurado en .env")

    bot.run(Config.DISCORD_TOKEN)


if __name__ == "__main__":
    main()