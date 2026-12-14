import os
import time
import asyncio
from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv

from database import (
    init_defaults,
    get_custom_animes,
    get_community_settings,
    make_visitor_hash,
    record_web_visit
)
from bot import bot

load_dotenv()

ANILIST_QUERY = '''
query ($page: Int, $perPage: Int, $airingAtGreater: Int) {
  Page(page: $page, perPage: $perPage) {
    airingSchedules(airingAt_greater: $airingAtGreater, sort: TIME) {
      episode
      airingAt
      media {
        id
        isAdult
        genres
        title {
          english
          romaji
        }
        coverImage {
          extraLarge
          large
        }
      }
    }
  }
}
'''


async def fetch_anilist_schedules():
    now_ts = int(time.time()) - 3600
    variables = {"page": 1, "perPage": 30, "airingAtGreater": now_ts}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                "https://graphql.anilist.co",
                json={"query": ANILIST_QUERY, "variables": variables}
            )
            data = resp.json()
            raw_list = data.get("data", {}).get("Page", {}).get("airingSchedules", [])
            items = []
            for entry in raw_list:
                media = entry.get("media", {})
                if media.get("isAdult"):
                    continue
                title = media.get("title", {}).get("english") or media.get("title", {}).get("romaji")
                cover = media.get("coverImage", {}).get("extraLarge") or media.get("coverImage", {}).get("large")
                genres = media.get("genres", [])[:2]
                items.append({
                    "id": f"anilist_{media.get('id')}_{entry.get('episode')}",
                    "title": title,
                    "episode": entry.get("episode"),
                    "cover": cover,
                    "airingAt": entry.get("airingAt"),
                    "genre": " • ".join(genres) if genres else "Anime Series",
                    "isCustom": False
                })
            return items
    except Exception as e:
        print("AniList fetch error:", e)
        return []


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_defaults()
    if os.getenv("BOT_TOKEN"):
        await bot.start()
        print("Telegram Owner/Sudo Bot started!")
    yield
    if os.getenv("BOT_TOKEN"):
        await bot.stop()


app = FastAPI(title="RYUZI SENPAI - Anime Schedule", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


def _extract_client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    ip = _extract_client_ip(request)
    ua = request.headers.get("user-agent", "")
    await record_web_visit(make_visitor_hash(ip, ua))
    settings = await get_community_settings()
    return templates.TemplateResponse("index.html", {
        "request": request,
        "settings": settings
    })


@app.post("/api/ping")
async def api_ping(request: Request):
    ip = _extract_client_ip(request)
    ua = request.headers.get("user-agent", "")
    vhash = make_visitor_hash(ip, ua)
    await record_web_visit(vhash)
    return JSONResponse({"ok": True})


@app.get("/api/schedule")
async def api_schedule():
    custom_items, anilist_items = await asyncio.gather(
        get_custom_animes(),
        fetch_anilist_schedules()
    )
    combined = custom_items + anilist_items
    combined.sort(key=lambda x: x["airingAt"])
    return JSONResponse({"schedules": combined})


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=False)
