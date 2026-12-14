import os
import time
import hashlib
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("DB_NAME", "ryuzi_senpai_schedule")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))

client = AsyncIOMotorClient(MONGO_URI)
db = client[DB_NAME]

schedules_col = db["custom_schedules"]
sudo_col = db["sudo_admins"]
settings_col = db["settings"]
visitors_col = db["web_visitors"]


async def init_defaults():
    existing = await settings_col.find_one({"_id": "community"})
    if not existing:
        await settings_col.insert_one({
            "_id": "community",
            "telegram_channel": "https://t.me/ryuzisenpai",
            "telegram_chat": "https://t.me/ryuzisenpaichat",
            "whatsapp": "https://whatsapp.com/channel/example",
            "instagram": "https://instagram.com/ryuzisenpai",
            "bg_image": "https://images.alphacoders.com/134/1345265.png",
            "auto_schedule_btn": True
        })
    else:
        updates = {}
        if "telegram_channel" not in existing:
            updates["telegram_channel"] = existing.get("telegram", "https://t.me/ryuzisenpai")
        if "telegram_chat" not in existing:
            updates["telegram_chat"] = "https://t.me/ryuzisenpaichat"
        if "auto_schedule_btn" not in existing:
            updates["auto_schedule_btn"] = True
        if updates:
            await settings_col.update_one({"_id": "community"}, {"$set": updates})


def make_visitor_hash(ip: str, user_agent: str) -> str:
    raw = f"{ip or 'unknown'}|{user_agent or 'unknown'}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


async def record_web_visit(visitor_hash: str):
    now_ts = int(time.time())
    await visitors_col.update_one(
        {"visitor_hash": visitor_hash},
        {
            "$set": {"last_seen": now_ts},
            "$inc": {"views": 1},
            "$setOnInsert": {"first_seen": now_ts}
        },
        upsert=True
    )


async def get_viewer_stats():
    now_ts = int(time.time())
    online_cutoff = now_ts - 300       # active in last 5 minutes
    today_cutoff = now_ts - 86400      # active in last 24 hours

    total_unique = await visitors_col.count_documents({})
    online_now = await visitors_col.count_documents({"last_seen": {"$gte": online_cutoff}})
    active_24h = await visitors_col.count_documents({"last_seen": {"$gte": today_cutoff}})

    pipeline = [{"$group": {"_id": None, "total_views": {"$sum": "$views"}}}]
    agg = await visitors_col.aggregate(pipeline).to_list(length=1)
    total_views = agg[0]["total_views"] if agg else 0

    return {
        "total_unique": total_unique,
        "online_now": online_now,
        "active_24h": active_24h,
        "total_views": total_views
    }


async def is_owner_or_sudo(user_id: int) -> bool:
    if user_id == OWNER_ID:
        return True
    sudo = await sudo_col.find_one({"user_id": user_id})
    return bool(sudo)


async def add_sudo(user_id: int, name: str = "Admin"):
    await sudo_col.update_one(
        {"user_id": user_id},
        {"$set": {"user_id": user_id, "name": name}},
        upsert=True
    )


async def remove_sudo(user_id: int) -> bool:
    res = await sudo_col.delete_one({"user_id": user_id})
    return res.deleted_count > 0


async def get_sudo_list():
    cursor = sudo_col.find({})
    return await cursor.to_list(length=100)


async def add_custom_anime(data: dict):
    res = await schedules_col.insert_one(data)
    return str(res.inserted_id)


async def get_custom_animes():
    cursor = schedules_col.find({}).sort("airingAt", 1)
    items = await cursor.to_list(length=200)
    for item in items:
        item["id"] = str(item.pop("_id"))
    return items


async def delete_custom_anime(anime_id: str) -> bool:
    from bson import ObjectId
    try:
        res = await schedules_col.delete_one({"_id": ObjectId(anime_id)})
        return res.deleted_count > 0
    except Exception:
        return False


async def get_community_settings():
    doc = await settings_col.find_one({"_id": "community"})
    defaults = {
        "telegram_channel": "https://t.me/ryuzisenpai",
        "telegram_chat": "https://t.me/ryuzisenpaichat",
        "whatsapp": "https://whatsapp.com/channel/example",
        "instagram": "https://instagram.com/ryuzisenpai",
        "bg_image": "https://images.alphacoders.com/134/1345265.png",
        "auto_schedule_btn": True
    }
    if doc:
        doc.pop("_id", None)
        defaults.update(doc)
    return defaults


async def update_community_link(platform: str, url: str):
    await settings_col.update_one(
        {"_id": "community"},
        {"$set": {platform: url}},
        upsert=True
    )


async def toggle_auto_schedule_btn() -> bool:
    current = await get_community_settings()
    new_val = not bool(current.get("auto_schedule_btn", True))
    await settings_col.update_one(
        {"_id": "community"},
        {"$set": {"auto_schedule_btn": new_val}},
        upsert=True
    )
    return new_val
