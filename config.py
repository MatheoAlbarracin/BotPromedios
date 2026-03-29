import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    DISCORD_TOKEN: str = os.getenv("DISCORD_TOKEN", "")
    LIVE_CHANNEL_ID: int = int(os.getenv("LIVE_CHANNEL_ID", "0"))
    SUMMARY_CHANNEL_ID: int = int(os.getenv("SUMMARY_CHANNEL_ID", os.getenv("LIVE_CHANNEL_ID", "0")))

    # Promiedos API base
    API_BASE = "https://api.promiedos.com.ar"

    # Intervalo de polling en segundos para resultados en vivo
    POLL_INTERVAL: int = int(os.getenv("POLL_INTERVAL", "60"))

    # IDs de ligas a monitorear (vacío = todas)
    # Podés filtrar por nombre de liga en vez de ID
    LEAGUES_FILTER: list = []  # [] = todas las ligas

    # Ligas "destacadas" para resaltar con 🌟
    FEATURED_LEAGUES = [
        "liga profesional",
        "copa libertadores",
        "copa sudamericana",
        "champions league",
        "europa league",
        "primera nacional",
        "copa argentina",
    ]
