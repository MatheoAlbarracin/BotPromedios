import aiohttp
import logging
from config import Config

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://www.promiedos.com.ar/",
    "Origin": "https://www.promiedos.com.ar",
    "Accept": "application/json",
}

# status.enum: 1=programado, 2=en vivo, 3=finalizado/aplazado
STATUS_LIVE    = 2
STATUS_PROG    = 1
STATUS_ENDED   = 3


async def fetch_json(session: aiohttp.ClientSession, url: str):
    try:
        async with session.get(url, headers=HEADERS, timeout=aiohttp.ClientTimeout(total=10)) as resp:
            if resp.status == 200:
                return await resp.json(content_type=None)
            logger.warning(f"HTTP {resp.status} para {url}")
            return None
    except Exception as e:
        logger.error(f"Error al fetch {url}: {e}")
        return None


async def get_today_fixtures() -> list[dict]:
    url = f"{Config.API_BASE}/games/today"
    async with aiohttp.ClientSession() as session:
        data = await fetch_json(session, url)
    if not data:
        return []
    return _parse_response(data)


async def get_live_fixtures() -> list[dict]:
    """Filtra del fixture de hoy los que están en vivo."""
    all_matches = await get_today_fixtures()
    return [m for m in all_matches if m["status_enum"] == STATUS_LIVE]


def _parse_response(data: dict) -> list[dict]:
    matches = []
    for league in data.get("leagues", []):
        league_name = league.get("name", "Desconocida")
        country    = league.get("country_name", "")
        for g in league.get("games", []):
            m = _parse_game(g, league_name, country)
            if m:
                matches.append(m)
    return matches


def _parse_game(g: dict, league_name: str, country: str) -> dict | None:
    try:
        teams = g.get("teams", [])
        if len(teams) < 2:
            return None

        home = teams[0]
        away = teams[1]
        scores = g.get("scores")          # None si no empezó

        home_score = int(scores[0]) if scores else "-"
        away_score = int(scores[1]) if scores else "-"

        status      = g.get("status", {})
        status_enum = status.get("enum", 1)
        status_name = status.get("short_name", "Prog.")

        minute = g.get("game_time_to_display", "")
        start  = g.get("start_time", "")
        # start_time viene como "29-03-2026 18:00" — extraemos solo la hora
        hour = start.split(" ")[1] if " " in start else start

        return {
            "id":           g.get("id", ""),
            "league":       league_name,
            "country":      country,
            "home":         home.get("name", "???"),
            "away":         away.get("name", "???"),
            "home_score":   home_score,
            "away_score":   away_score,
            "status_enum":  status_enum,
            "status":       status_name,
            "minute":       minute,
            "hour":         hour,
            "tv":           ", ".join(t["name"] for t in g.get("tv_networks", [])),
        }
    except Exception as e:
        logger.debug(f"Error parseando partido: {e} | {g.get('id')}")
        return None


# ─── Helpers ───────────────────────────────────────────────

def status_emoji(m: dict) -> str:
    e = m.get("status_enum", 1)
    if e == STATUS_LIVE:  return "🟢"
    if e == STATUS_ENDED: return "🔴"
    return "⚪"

def is_live(m: dict) -> bool:
    return m.get("status_enum") == STATUS_LIVE

def is_finished(m: dict) -> bool:
    return m.get("status_enum") == STATUS_ENDED

def is_featured_league(league_name: str) -> bool:
    name = league_name.lower()
    return any(fl in name for fl in Config.FEATURED_LEAGUES)

def format_match_line(m: dict) -> str:
    emoji = status_emoji(m)
    h, a  = m["home_score"], m["away_score"]

    if h != "-" and a != "-":
        score_str = f"**{h} - {a}**"
    else:
        score_str = m["hour"]

    minute = f" `{m['minute']}`" if m["minute"] else ""
    return f"{emoji} {m['home']} {score_str} {m['away']}{minute}"
