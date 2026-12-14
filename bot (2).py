import os
from datetime import datetime, timezone, timedelta
from pyrogram import Client, filters
from pyrogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    CallbackQuery
)
from dotenv import load_dotenv
from database import (
    OWNER_ID,
    is_owner_or_sudo,
    add_sudo,
    remove_sudo,
    get_sudo_list,
    add_custom_anime,
    get_custom_animes,
    delete_custom_anime,
    update_community_link,
    get_community_settings,
    toggle_auto_schedule_btn,
    get_viewer_stats
)

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://example.com")

IST = timezone(timedelta(hours=5, minutes=30))

bot = Client(
    "ryuzi_schedule_bot",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN
)

USER_STATES = {}


def owner_panel_keyboard(auto_btn_enabled: bool = True):
    toggle_label = "🔔 Auto Schedule Btn: ON" if auto_btn_enabled else "🔕 Auto Schedule Btn: OFF"
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("➕ Add Anime Schedule", callback_data="panel_add_anime"),
            InlineKeyboardButton("🗑 Delete Anime", callback_data="panel_del_anime")
        ],
        [
            InlineKeyboardButton("👑 Add Sudo Admin", callback_data="panel_add_sudo"),
            InlineKeyboardButton("❌ Remove Sudo", callback_data="panel_rem_sudo")
        ],
        [
            InlineKeyboardButton("📋 Sudo List", callback_data="panel_sudo_list"),
            InlineKeyboardButton("🔗 Community Links", callback_data="panel_links")
        ],
        [
            InlineKeyboardButton("📊 User Stats (Dekhe / Sab)", callback_data="panel_user_stats"),
            InlineKeyboardButton(toggle_label, callback_data="toggle_auto_btn")
        ],
        [
            InlineKeyboardButton("🌐 Open Ryuzi Senpai Web App", url=WEBAPP_URL)
        ]
    ])


def sudo_panel_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("➕ Add Anime Schedule", callback_data="panel_add_anime"),
            InlineKeyboardButton("🗑 Delete Anime", callback_data="panel_del_anime")
        ],
        [
            InlineKeyboardButton("🌐 Open Ryuzi Senpai Web App", url=WEBAPP_URL)
        ]
    ])


def schedule_post_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📅 Anime Schedule", url=WEBAPP_URL)]
    ])


@bot.on_message(filters.channel)
async def auto_attach_schedule_button(_, message: Message):
    settings = await get_community_settings()
    if not settings.get("auto_schedule_btn", True):
        return
    if message.reply_markup:
        return
    try:
        await message.edit_reply_markup(reply_markup=schedule_post_keyboard())
    except Exception as e:
        print("Auto schedule button error:", e)


@bot.on_message(filters.command("start") & filters.private)
async def start_cmd(_, message: Message):
    user_id = message.from_user.id
    kb = [[InlineKeyboardButton("🎬 Open Anime Schedule", url=WEBAPP_URL)]]
    if await is_owner_or_sudo(user_id):
        kb.append([InlineKeyboardButton("⚙️ Open Control Panel", callback_data="open_panel")])

    await message.reply_text(
        "**✨ Welcome to RYUZI SENPAI Anime Schedule!**\n\n"
        "Check live airing countdowns, release dates (IST), and upcoming episodes.\n"
        "Admins & Owner can manage custom schedules directly from `/panel`.",
        reply_markup=InlineKeyboardMarkup(kb)
    )


@bot.on_message(filters.command("panel") & filters.private)
async def panel_cmd(_, message: Message):
    user_id = message.from_user.id
    if not await is_owner_or_sudo(user_id):
        return await message.reply_text("⛔ **Access Denied!** Ye panel sirf Owner aur Sudo Admins ke liye hai.")

    USER_STATES.pop(user_id, None)
    if user_id == OWNER_ID:
        settings = await get_community_settings()
        await message.reply_text(
            "**👑 RYUZI SENPAI — OWNER CONTROL PANEL**\n\n"
            "Yahan se aap Anime Schedule, Sudo Admins, User Stats, aur Community Links manage kar sakte hain:",
            reply_markup=owner_panel_keyboard(settings.get("auto_schedule_btn", True))
        )
    else:
        await message.reply_text(
            "**🛡️ RYUZI SENPAI — SUDO ADMIN PANEL**\n\n"
            "Yahan se aap naya Anime Schedule add ya delete kar sakte hain:",
            reply_markup=sudo_panel_keyboard()
        )


@bot.on_callback_query()
async def handle_callbacks(_, query: CallbackQuery):
    user_id = query.from_user.id
    data = query.data

    if not await is_owner_or_sudo(user_id):
        return await query.answer("⛔ Unauthorized!", show_alert=True)

    if data == "open_panel":
        USER_STATES.pop(user_id, None)
        if user_id == OWNER_ID:
            settings = await get_community_settings()
            kb = owner_panel_keyboard(settings.get("auto_schedule_btn", True))
        else:
            kb = sudo_panel_keyboard()
        await query.message.edit_text("**⚙️ RYUZI SENPAI — CONTROL PANEL**", reply_markup=kb)

    elif data == "panel_user_stats":
        if user_id != OWNER_ID:
            return await query.answer("Sirf Owner user stats dekh sakta hai!", show_alert=True)
        stats = await get_viewer_stats()
        sudos = await get_sudo_list()
        text = (
            "**📊 RYUZI SENPAI — USER STATS**\n\n"
            f"🟢 **Abhi Dekh Rahe Users (Online ~5m):** `{stats['online_now']}`\n"
            f"🕒 **24 Ghante Mein Dekhe Users:** `{stats['active_24h']}`\n"
            f"👥 **Total Unique Users (Sab Users):** `{stats['total_unique']}`\n"
            f"👁️ **Total Page Views:** `{stats['total_views']}`\n"
            f"🛡️ **Total Sudo Admins:** `{len(sudos)}`"
        )
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🔄 Refresh Stats", callback_data="panel_user_stats")],
            [InlineKeyboardButton("🔙 Back", callback_data="open_panel")]
        ])
        await query.message.edit_text(text, reply_markup=kb)

    elif data == "toggle_auto_btn":
        if user_id != OWNER_ID:
            return await query.answer("Sirf Owner ye toggle badal sakta hai!", show_alert=True)
        new_state = await toggle_auto_schedule_btn()
        status_txt = "ON" if new_state else "OFF"
        await query.answer(f"Auto Schedule Button: {status_txt}", show_alert=True)
        await query.message.edit_reply_markup(reply_markup=owner_panel_keyboard(new_state))

    elif data == "panel_add_anime":
        USER_STATES[user_id] = {"step": "anime_title", "data": {}}
        await query.message.reply_text(
            "**🎬 Step 1/4: Anime ka Name bhejein**\n"
            "Example: `Solo Leveling Season 2`\n\n"
            "_(Cancel karne ke liye `/cancel` bhejein)_"
        )
        await query.answer()

    elif data == "panel_del_anime":
        animes = await get_custom_animes()
        if not animes:
            return await query.answer("Abhi koi custom anime added nahi hai.", show_alert=True)
        buttons = []
        for a in animes[:15]:
            buttons.append([
                InlineKeyboardButton(
                    f"🗑 {a['title']} (Ep {a['episode']})",
                    callback_data=f"del_anime_{a['id']}"
                )
            ])
        buttons.append([InlineKeyboardButton("🔙 Back", callback_data="open_panel")])
        await query.message.edit_text(
            "**🗑 Delete Custom Anime Schedule**\nSelect anime to remove:",
            reply_markup=InlineKeyboardMarkup(buttons)
        )

    elif data.startswith("del_anime_"):
        anime_id = data.replace("del_anime_", "")
        ok = await delete_custom_anime(anime_id)
        if ok:
            await query.answer("✅ Anime removed!", show_alert=True)
            settings = await get_community_settings()
            kb = owner_panel_keyboard(settings.get("auto_schedule_btn", True)) if user_id == OWNER_ID else sudo_panel_keyboard()
            await query.message.edit_text("✅ Anime schedule delete kar diya gaya.", reply_markup=kb)
        else:
            await query.answer("❌ Delete failed!", show_alert=True)

    elif data == "panel_add_sudo":
        if user_id != OWNER_ID:
            return await query.answer("Sirf Owner Sudo add kar sakta hai!", show_alert=True)
        USER_STATES[user_id] = {"step": "add_sudo_id"}
        await query.message.reply_text("**👑 Naye Sudo Admin ka Telegram User ID bhejein:**\nExample: `123456789`")
        await query.answer()

    elif data == "panel_rem_sudo":
        if user_id != OWNER_ID:
            return await query.answer("Sirf Owner Sudo remove kar sakta hai!", show_alert=True)
        USER_STATES[user_id] = {"step": "rem_sudo_id"}
        await query.message.reply_text("**❌ Remove karne ke liye Sudo Admin ka User ID bhejein:**")
        await query.answer()

    elif data == "panel_sudo_list":
        if user_id != OWNER_ID:
            return await query.answer("Sirf Owner Sudo list dekh sakta hai!", show_alert=True)
        sudos = await get_sudo_list()
        if not sudos:
            text = "**📋 Sudo Admins List:**\nAbhi koi Sudo Admin nahi hai."
        else:
            lines = [f"• `{s['user_id']}` ({s.get('name', 'Admin')})" for s in sudos]
            text = "**📋 Sudo Admins List:**\n" + "\n".join(lines)
        await query.message.reply_text(text)
        await query.answer()

    elif data == "panel_links":
        if user_id != OWNER_ID:
            return await query.answer("Sirf Owner links edit kar sakta hai!", show_alert=True)
        links = await get_community_settings()
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("✏️ Telegram Channel", callback_data="edit_link_telegram_channel")],
            [InlineKeyboardButton("✏️ Telegram Community Chat", callback_data="edit_link_telegram_chat")],
            [InlineKeyboardButton("✏️ WhatsApp", callback_data="edit_link_whatsapp")],
            [InlineKeyboardButton("✏️ Instagram", callback_data="edit_link_instagram")],
            [InlineKeyboardButton("🔙 Back", callback_data="open_panel")]
        ])
        await query.message.edit_text(
            f"**🔗 Current Community Links (4 Options):**\n\n"
            f"• **Telegram Channel:** {links.get('telegram_channel')}\n"
            f"• **Telegram Community Chat:** {links.get('telegram_chat')}\n"
            f"• **WhatsApp:** {links.get('whatsapp')}\n"
            f"• **Instagram:** {links.get('instagram')}",
            reply_markup=kb
        )

    elif data.startswith("edit_link_"):
        if user_id != OWNER_ID:
            return await query.answer("Unauthorized", show_alert=True)
        platform = data.replace("edit_link_", "")
        label = platform.replace("_", " ").title()
        USER_STATES[user_id] = {"step": "edit_link", "platform": platform, "label": label}
        await query.message.reply_text(f"**🔗 Naya {label} URL bhejein:**\nExample: `https://...`")
        await query.answer()


@bot.on_message(filters.command("cancel") & filters.private)
async def cancel_cmd(_, message: Message):
    if message.from_user.id in USER_STATES:
        USER_STATES.pop(message.from_user.id)
        await message.reply_text("❌ Process cancel kar diya gaya.")


@bot.on_message(filters.private & ~filters.command(["start", "panel", "cancel"]))
async def state_handler(_, message: Message):
    user_id = message.from_user.id
    if user_id not in USER_STATES:
        return

    state = USER_STATES[user_id]
    step = state.get("step")
    text = (message.text or "").strip()

    if step == "anime_title":
        if not text:
            return await message.reply_text("Please valid anime name text mein bhejein.")
        state["data"]["title"] = text
        state["step"] = "anime_episode"
        await message.reply_text("**🔢 Step 2/4: Episode Number bhejein**\nExample: `5`")

    elif step == "anime_episode":
        if not text.isdigit():
            return await message.reply_text("Episode number sirf digits mein bhejein (e.g. `5`).")
        state["data"]["episode"] = int(text)
        state["step"] = "anime_cover"
        await message.reply_text(
            "**🖼️ Step 3/4: Anime Cover Photo bhejein**\n"
            "Direct Image URL (`https://...`) paste karein:"
        )

    elif step == "anime_cover":
        if not text.startswith("http"):
            return await message.reply_text("Valid image URL bhejein jo `http` ya `https` se start ho.")
        state["data"]["cover"] = text
        state["step"] = "anime_time"
        await message.reply_text(
            "**⏰ Step 4/4: Release Date & Time (IST) bhejein**\n"
            "Format: `YYYY-MM-DD HH:MM` (24-hour format)\n"
            "Example: `2026-12-20 21:30`"
        )

    elif step == "anime_time":
        try:
            dt_naive = datetime.strptime(text, "%Y-%m-%d %H:%M")
            dt_ist = dt_naive.replace(tzinfo=IST)
            unix_ts = int(dt_ist.timestamp())
        except ValueError:
            return await message.reply_text(
                "❌ Format galat hai! Is format mein bhejein: `2026-12-20 21:30`"
            )

        anime_doc = {
            "title": state["data"]["title"],
            "episode": state["data"]["episode"],
            "cover": state["data"]["cover"],
            "airingAt": unix_ts,
            "genre": "Owner Added via Telegram",
            "isCustom": True,
            "addedBy": user_id
        }
        await add_custom_anime(anime_doc)
        USER_STATES.pop(user_id, None)

        await message.reply_text(
            f"✅ **Anime Schedule Added!**\n\n"
            f"🎬 **Title:** {anime_doc['title']}\n"
            f"📺 **Episode:** {anime_doc['episode']}\n"
            f"🕒 **IST Time:** {text}\n\n"
            f"Web app par live cooldown start ho gaya hai!"
        )

    elif step == "add_sudo_id":
        if not text.isdigit():
            return await message.reply_text("Valid numeric Telegram User ID bhejein.")
        target_id = int(text)
        await add_sudo(target_id)
        USER_STATES.pop(user_id, None)
        await message.reply_text(f"✅ User `{target_id}` ko **Sudo Admin** bana diya gaya!")

    elif step == "rem_sudo_id":
        if not text.isdigit():
            return await message.reply_text("Valid numeric Telegram User ID bhejein.")
        target_id = int(text)
        removed = await remove_sudo(target_id)
        USER_STATES.pop(user_id, None)
        if removed:
            await message.reply_text(f"✅ User `{target_id}` ko Sudo Admin se hata diya gaya.")
        else:
            await message.reply_text("⚠️ Ye User ID Sudo list mein nahi tha.")

    elif step == "edit_link":
        if not text.startswith("http"):
            return await message.reply_text("Valid URL bhejein (`https://...`).")
        platform = state["platform"]
        label = state.get("label", platform.capitalize())
        await update_community_link(platform, text)
        USER_STATES.pop(user_id, None)
        await message.reply_text(f"✅ **{label}** link update ho gaya!")
