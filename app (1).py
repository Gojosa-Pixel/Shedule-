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

os.makedirs("static", exist_ok=True)
os.makedirs("templates", exist_ok=True)

DEFAULT_CSS = '''* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
  font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
}

body {
  background-color: #090714;
  color: #f4f1ff;
  min-height: 100vh;
  overflow-x: hidden;
  position: relative;
}

.bg-wrapper {
  position: fixed;
  inset: -15%;
  z-index: -2;
  overflow: hidden;
  pointer-events: none;
}

.bg-anime-art {
  width: 100%;
  height: 100%;
  background-size: cover;
  background-position: center;
  filter: blur(4px) brightness(0.42) saturate(1.25);
  animation: slowRotatePan 45s ease-in-out infinite alternate;
  transform-origin: center center;
}

@keyframes slowRotatePan {
  0% { transform: scale(1.08) rotate(-2.5deg) translate(-1.5%, -1%); }
  50% { transform: scale(1.16) rotate(2deg) translate(1.5%, 1%); }
  100% { transform: scale(1.12) rotate(-1.5deg) translate(0%, 2%); }
}

.bg-overlay {
  position: fixed;
  inset: 0;
  z-index: -1;
  background: radial-gradient(circle at top center, rgba(88, 28, 135, 0.25), rgba(9, 7, 20, 0.92) 75%);
  pointer-events: none;
}

.navbar {
  max-width: 1380px;
  margin: 0 auto;
  padding: 20px 24px;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
}

.brand { display: flex; align-items: center; gap: 14px; }

.brand-icon {
  width: 46px;
  height: 46px;
  border-radius: 14px;
  background: linear-gradient(135deg, #9333ea, #4f46e5);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.45rem;
  box-shadow: 0 0 22px rgba(168, 85, 247, 0.45);
}

.brand-text h1 {
  font-size: 1.55rem;
  font-weight: 800;
  letter-spacing: 0.8px;
  background: linear-gradient(90deg, #e9d5ff, #a855f7, #818cf8);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.brand-text p {
  font-size: 0.74rem;
  letter-spacing: 1.4px;
  color: #a5b4fc;
  text-transform: uppercase;
  margin-top: 2px;
}

.status-pills { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }

.pill {
  padding: 7px 14px;
  border-radius: 999px;
  font-size: 0.8rem;
  font-weight: 600;
  backdrop-filter: blur(10px);
}

.pill-owner {
  background: rgba(16, 185, 129, 0.14);
  border: 1px solid rgba(52, 211, 153, 0.35);
  color: #6ee7b7;
}

.pill-sudo {
  background: rgba(139, 92, 246, 0.18);
  border: 1px solid rgba(167, 139, 250, 0.35);
  color: #ddd6fe;
}

.controls-section {
  max-width: 1380px;
  margin: 6px auto 26px;
  padding: 0 24px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 18px;
}

.search-box { width: 100%; max-width: 620px; position: relative; }

.search-box input {
  width: 100%;
  padding: 14px 20px 14px 46px;
  border-radius: 14px;
  background: rgba(24, 19, 44, 0.78);
  border: 1px solid rgba(168, 85, 247, 0.35);
  color: #ffffff;
  font-size: 0.95rem;
  outline: none;
  backdrop-filter: blur(14px);
}

.search-icon {
  position: absolute;
  left: 16px;
  top: 50%;
  transform: translateY(-50%);
  color: #a855f7;
}

.day-tabs { display: flex; flex-wrap: wrap; justify-content: center; gap: 8px; }

.day-btn {
  padding: 8px 16px;
  border-radius: 999px;
  border: 1px solid rgba(168, 85, 247, 0.28);
  background: rgba(22, 18, 42, 0.72);
  color: #cbd5e1;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
}

.day-btn.active {
  background: linear-gradient(135deg, #9333ea, #6366f1);
  border-color: transparent;
  color: #ffffff;
  box-shadow: 0 0 18px rgba(147, 51, 234, 0.5);
}

.day-btn.live-tab .dot {
  display: inline-block;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #ef4444;
  margin-right: 6px;
}

.grid-container { max-width: 1380px; margin: 0 auto; padding: 0 24px 50px; }

.schedule-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(225px, 1fr));
  gap: 20px;
}

.anime-card {
  background: rgba(20, 16, 38, 0.82);
  border: 1px solid rgba(168, 85, 247, 0.22);
  border-radius: 16px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  backdrop-filter: blur(14px);
}

.poster-wrap { position: relative; width: 100%; height: 295px; overflow: hidden; }
.poster-wrap img { width: 100%; height: 100%; object-fit: cover; }

.ep-badge {
  position: absolute;
  bottom: 10px;
  left: 10px;
  background: linear-gradient(135deg, #7e22ce, #4f46e5);
  color: #ffffff;
  font-size: 0.72rem;
  font-weight: 700;
  padding: 4px 10px;
  border-radius: 8px;
}

.ist-badge {
  position: absolute;
  bottom: 10px;
  right: 10px;
  background: rgba(15, 12, 29, 0.85);
  border: 1px solid rgba(255, 255, 255, 0.16);
  color: #e2e8f0;
  font-size: 0.68rem;
  font-weight: 700;
  padding: 3px 8px;
  border-radius: 6px;
}

.card-content { padding: 14px; display: flex; flex-direction: column; gap: 8px; flex-grow: 1; }
.anime-title { font-size: 0.98rem; font-weight: 700; color: #ffffff; line-height: 1.35; }
.release-text { font-size: 0.78rem; color: #a1a1aa; }

.genre-tag {
  display: inline-block;
  width: fit-content;
  font-size: 0.7rem;
  padding: 3px 9px;
  border-radius: 6px;
  background: rgba(139, 92, 246, 0.14);
  border: 1px solid rgba(139, 92, 246, 0.28);
  color: #c4b5fd;
}

.genre-tag.custom {
  background: rgba(236, 72, 153, 0.15);
  border-color: rgba(244, 114, 182, 0.35);
  color: #f9a8d4;
}

.cooldown-box {
  margin-top: auto;
  padding: 9px 10px;
  border-radius: 10px;
  background: rgba(13, 10, 26, 0.9);
  border: 1px solid rgba(168, 85, 247, 0.4);
  text-align: center;
  font-size: 0.86rem;
  font-weight: 700;
  color: #e9d5ff;
}

.cooldown-box.aired {
  border-color: rgba(52, 211, 153, 0.5);
  color: #6ee7b7;
  background: rgba(6, 78, 59, 0.25);
}

.loader-msg { text-align: center; padding: 60px 20px; color: #c084fc; font-size: 1.05rem; }

.community-footer {
  border-top: 1px solid rgba(168, 85, 247, 0.22);
  background: rgba(11, 8, 24, 0.92);
  padding: 42px 24px 28px;
  text-align: center;
}

.community-footer h2 { font-size: 1.35rem; font-weight: 800; color: #ffffff; margin-bottom: 6px; }
.community-footer p { font-size: 0.88rem; color: #9ca3af; margin-bottom: 24px; }

.social-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 16px;
  max-width: 1120px;
  margin: 0 auto 28px;
}

.social-btn {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 18px;
  border-radius: 14px;
  text-decoration: none;
  text-align: left;
}

.social-btn.telegram-channel { background: rgba(14, 165, 233, 0.12); border: 1px solid rgba(56, 189, 248, 0.45); color: #e0f2fe; }
.social-btn.telegram-chat { background: rgba(99, 102, 241, 0.14); border: 1px solid rgba(129, 140, 248, 0.45); color: #e0e7ff; }
.social-btn.whatsapp { background: rgba(34, 197, 94, 0.12); border: 1px solid rgba(74, 222, 128, 0.45); color: #dcfce7; }
.social-btn.instagram { background: linear-gradient(135deg, rgba(236, 72, 153, 0.14), rgba(249, 115, 22, 0.14)); border: 1px solid rgba(244, 114, 182, 0.45); color: #fce7f3; }

.social-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.25rem;
  background: rgba(255, 255, 255, 0.08);
  flex-shrink: 0;
}

.social-info strong { display: block; font-size: 0.9rem; }
.social-info span { font-size: 0.74rem; opacity: 0.82; }

.copyright {
  font-size: 0.78rem;
  color: #6b7280;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
  padding-top: 18px;
  max-width: 1120px;
  margin: 0 auto;
}
'''

DEFAULT_HTML = '''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>RYUZI SENPAI — Anime Airing Schedule & Cooldown</title>
  <link rel="stylesheet" href="/static/style.css" />
</head>
<body>
  <div class="bg-wrapper"><div class="bg-anime-art" style="background-image: url('{{ settings.bg_image }}');"></div></div>
  <div class="bg-overlay"></div>

  <header class="navbar">
    <div class="brand">
      <div class="brand-icon">⏳</div>
      <div class="brand-text">
        <h1>RYUZI SENPAI</h1>
        <p>ANIME AIRING SCHEDULE &amp; COOLDOWN</p>
      </div>
    </div>
    <div class="status-pills">
      <span class="pill pill-owner">👑 Owner Panel: Connected (Telegram Sync)</span>
      <span class="pill pill-sudo">Sudo Admins Active</span>
    </div>
  </header>

  <section class="controls-section">
    <div class="search-box">
      <span class="search-icon">🔍</span>
      <input type="text" id="searchInput" placeholder="Search anime, movies, or upcoming series..." />
    </div>
    <div class="day-tabs" id="dayTabs">
      <button class="day-btn active" data-day="ALL">ALL</button>
      <button class="day-btn" data-day="MON">MON</button>
      <button class="day-btn" data-day="TUE">TUE</button>
      <button class="day-btn" data-day="WED">WED</button>
      <button class="day-btn" data-day="THU">THU</button>
      <button class="day-btn" data-day="FRI">FRI</button>
      <button class="day-btn" data-day="SAT">SAT</button>
      <button class="day-btn" data-day="SUN">SUN</button>
      <button class="day-btn live-tab" data-day="LIVE"><span class="dot"></span>LIVE NOW</button>
    </div>
  </section>

  <main class="grid-container">
    <div id="loader" class="loader-msg">⏳ Loading Ryuzi Senpai Anime Schedule...</div>
    <div id="scheduleGrid" class="schedule-grid"></div>
  </main>

  <footer class="community-footer">
    <h2>JOIN OUR COMMUNITY</h2>
    <p>Stay updated on Telegram Channel, Telegram Community Chat, WhatsApp &amp; Instagram</p>
    <div class="social-cards">
      <a href="{{ settings.telegram_channel }}" target="_blank" rel="noopener" class="social-btn telegram-channel">
        <div class="social-icon">📢</div>
        <div class="social-info"><strong>TELEGRAM CHANNEL</strong><span>Anime News &amp; Updates</span></div>
      </a>
      <a href="{{ settings.telegram_chat }}" target="_blank" rel="noopener" class="social-btn telegram-chat">
        <div class="social-icon">👥</div>
        <div class="social-info"><strong>TELEGRAM COMMUNITY CHAT</strong><span>Discussion &amp; Community</span></div>
      </a>
      <a href="{{ settings.whatsapp }}" target="_blank" rel="noopener" class="social-btn whatsapp">
        <div class="social-icon">💬</div>
        <div class="social-info"><strong>WHATSAPP</strong><span>Community Group</span></div>
      </a>
      <a href="{{ settings.instagram }}" target="_blank" rel="noopener" class="social-btn instagram">
        <div class="social-icon">📸</div>
        <div class="social-info"><strong>INSTAGRAM</strong><span>Updates &amp; Reels</span></div>
      </a>
    </div>
    <div class="copyright">© 2026 Ryuzi Senpai • Connected to Telegram Owner &amp; Sudo Panel • AniList &amp; MongoDB</div>
  </footer>

  <script>
    const grid = document.getElementById('scheduleGrid');
    const loader = document.getElementById('loader');
    const searchInput = document.getElementById('searchInput');
    const dayTabs = document.getElementById('dayTabs');
    let allSchedules = [], selectedDay = 'ALL';

    function getISTDayCode(ts) {
      return new Date(ts * 1000).toLocaleString('en-US', { timeZone: 'Asia/Kolkata', weekday: 'short' }).toUpperCase();
    }
    function formatISTRelease(ts) {
      return new Date(ts * 1000).toLocaleString('en-IN', {
        timeZone: 'Asia/Kolkata', weekday: 'short', day: '2-digit', month: 'short',
        hour: '2-digit', minute: '2-digit', hour12: true
      }) + ' (IST)';
    }
    async function sendPresencePing() {
      try { await fetch('/api/ping', { method: 'POST' }); } catch (e) {}
    }
    async function loadSchedules() {
      try {
        const res = await fetch('/api/schedule');
        const data = await res.json();
        allSchedules = data.schedules || [];
        loader.style.display = 'none';
        renderSchedules();
      } catch (err) {
        loader.textContent = '⚠️ Failed to load schedule. Please refresh.';
      }
    }
    function renderSchedules() {
      const q = searchInput.value.trim().toLowerCase();
      const now = Math.floor(Date.now() / 1000);
      const filtered = allSchedules.filter(item => {
        if (!item.title.toLowerCase().includes(q)) return false;
        if (selectedDay === 'ALL') return true;
        if (selectedDay === 'LIVE') return item.airingAt <= now;
        return getISTDayCode(item.airingAt) === selectedDay;
      });
      grid.innerHTML = '';
      if (!filtered.length) {
        grid.innerHTML = '<div class="loader-msg" style="grid-column:1/-1;">No anime found for this filter.</div>';
        return;
      }
      filtered.forEach(item => {
        const card = document.createElement('div');
        card.className = 'anime-card';
        card.innerHTML = `
          <div class="poster-wrap">
            <img src="${item.cover}" alt="${item.title}" loading="lazy"/>
            <span class="ep-badge">EPISODE ${String(item.episode).padStart(2,'0')}</span>
            <span class="ist-badge">IST</span>
          </div>
          <div class="card-content">
            <div class="anime-title">${item.title}</div>
            <div class="release-text">Release: ${formatISTRelease(item.airingAt)}</div>
            <span class="genre-tag ${item.isCustom ? 'custom' : ''}">${item.genre}</span>
            <div class="cooldown-box" data-airing="${item.airingAt}">⏳ Calculating...</div>
          </div>`;
        grid.appendChild(card);
      });
      updateAllTimers();
    }
    function updateAllTimers() {
      const now = Math.floor(Date.now() / 1000);
      document.querySelectorAll('.cooldown-box').forEach(box => {
        const diff = parseInt(box.getAttribute('data-airing'), 10) - now;
        if (diff <= 0) {
          box.textContent = '🔴 AIRED / LIVE NOW';
          box.classList.add('aired');
          return;
        }
        const d = String(Math.floor(diff / 86400)).padStart(2, '0');
        const h = String(Math.floor((diff % 86400) / 3600)).padStart(2, '0');
        const m = String(Math.floor((diff % 3600) / 60)).padStart(2, '0');
        const s = String(diff % 60).padStart(2, '0');
        box.textContent = `⏳ ${d}d : ${h}h : ${m}m : ${s}s`;
      });
    }
    searchInput.addEventListener('input', renderSchedules);
    dayTabs.addEventListener('click', e => {
      const btn = e.target.closest('.day-btn');
      if (!btn) return;
      document.querySelectorAll('.day-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      selectedDay = btn.getAttribute('data-day');
      renderSchedules();
    });
    loadSchedules();
    sendPresencePing();
    setInterval(updateAllTimers, 1000);
    setInterval(loadSchedules, 120000);
    setInterval(sendPresencePing, 60000);
  </script>
</body>
</html>
'''

if not os.path.exists("static/style.css"):
    with open("static/style.css", "w", encoding="utf-8") as f:
        f.write(DEFAULT_CSS)

if not os.path.exists("templates/index.html"):
    with open("templates/index.html", "w", encoding="utf-8") as f:
        f.write(DEFAULT_HTML)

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
        title { english romaji }
        coverImage { extraLarge large }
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
            resp = await client.post("https://graphql.anilist.co", json={"query": ANILIST_QUERY, "variables": variables})
            raw_list = resp.json().get("data", {}).get("Page", {}).get("airingSchedules", [])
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
    return templates.TemplateResponse("index.html", {"request": request, "settings": settings})


@app.post("/api/ping")
async def api_ping(request: Request):
    ip = _extract_client_ip(request)
    ua = request.headers.get("user-agent", "")
    await record_web_visit(make_visitor_hash(ip, ua))
    return JSONResponse({"ok": True})


@app.get("/api/schedule")
async def api_schedule():
    custom_items, anilist_items = await asyncio.gather(get_custom_animes(), fetch_anilist_schedules())
    combined = custom_items + anilist_items
    combined.sort(key=lambda x: x["airingAt"])
    return JSONResponse({"schedules": combined})


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=False)
