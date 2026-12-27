telegram_bot.py 

import os
import asyncio
import logging
from dotenv import load_dotenv

from telegram import Update, BotCommand
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from ban_wa import WhatsAppBanBot

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
META_TOKEN = os.getenv("META_TOKEN")
WABA_ID = os.getenv("WABA_ID")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(name)

# Initialize WhatsApp Ban Bot
wa_bot = WhatsAppBanBot(token=META_TOKEN, waba_id=WABA_ID)

# ─── /start ──────────────────────────────────────────────────────

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 *WhatsApp Number Ban Bot*\n"
        "━━━━━━━━━━━━━━━━━━━━\n\n"
        "Commands:\n"
        "/ban <phone_number_id> — Ban a WA number\n"
        "/unban <phone_number_id> — Unban a WA number\n"
        "/status <phone_number_id> — Check number status\n"
        "/list — List all numbers in WABA\n"
        "/bulkban <id1,id2,id3> — Ban multiple numbers\n"
        "/forceban <phone_number_id> — Nuclear ban (report as spam)\n"
        "/help — Show this message\n\n"
        f"✅ Connected to WABA: {WABA_ID}",
        parse_mode="Markdown"
    )

# ─── /ban ────────────────────────────────────────────────────────

async def ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "❌ Usage: /ban <phone_number_id>\n"
            "Example: /ban 123456789012345"
        )
        return

    phone_id = context.args[0].strip()
    status_msg = await update.message.reply_text(
        f"⏳ Banning {phone_id}...", parse_mode="Markdown"
    )

    result = wa_bot.ban_phone_number(phone_id)

    if result["banned"]:
        msg = (
            f"✅ *BANNED SUCCESSFULLY*\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"📱 Phone ID: {phone_id}\n"
            f"🔴 Status: BANNED\n"
        )
        # Show which method worked
        for method, res in result["results"].items():
            if res.get("success"):
                msg += f"✅ Method: {method} worked\n"
            else:
                err = res.get("error", "unknown")[:80]
                msg += f"❌ Method: {method} → {err}\n"
    else:
        msg = (
            f"⚠️ *BAN ATTEMPTED - Partial*\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"📱 Phone ID: {phone_id}\n"
            f"🔴 Status: Uncertain\n\n"
        )
        for method, res in result["results"].items():
            status = "✅" if res.get("success") else "❌"
            err = res.get("error", res.get("data", "no response"))
            if isinstance(err, dict):
                err = err.get("message", str(err))
            msg += f"{status} {method}: {str(err)[:100]}\n"

    await status_msg.edit_text(msg, parse_mode="Markdown")

# ─── /unban ──────────────────────────────────────────────────────

async def unban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "❌ Usage: /unban <phone_number_id>"
        )
        return

    phone_id = context.args[0].strip()
    status_msg = await update.message.reply_text(
        f"⏳ Unbanning {phone_id}...", parse_mode="Markdown"
    )

    result = wa_bot.unban_phone_number(phone_id)

    if result["success"]:
        msg = (
            f"✅ *UNBANNED SUCCESSFULLY*\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"📱 Phone ID: {phone_id}\n"
            f"🟢 Status: ACTIVE\n"
        )
        for method, res in result["results"].items():
            if res.get("success"):
                msg += f"✅ {method} worked\n"
    else:
        msg = f"❌ *UNBAN FAILED*\n📱 Phone ID: {phone_id}\n\n"
        for method, res in result["results"].items():
            err = res.get("error", "unknown")[:100]
            msg += f"❌ {method}: {err}\n"
await status_msg.edit_text(msg, parse_mode="Markdown")

# ─── /status ─────────────────────────────────────────────────────

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "❌ Usage: /status <phone_number_id>"
        )
        return

    phone_id = context.args[0].strip()
    status_msg = await update.message.reply_text(f"⏳ Checking {phone_id}...")

    result = wa_bot.get_number_status(phone_id)

    if result["success"]:
        ban_emoji = "🔴" if result["is_disabled"] else "🟢"
        msg = (
            f"{ban_emoji} *Number Status*\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"📱 Display: {result['display_number']}\n"
            f"👤 Name: {result['verified_name']}\n"
            f"📊 Status: {result['status']}\n"
            f"⭐ Quality: {result['quality_rating']}\n"
            f"🚫 Disabled: {result['...is_disabled]}\n"
            f"🔒 Ban Reason: {result['ban_reason']}\n"
            f"✅ Verified: {result['verified']}"
        )
    else:
        msg = f"❌ Failed to get status:\n{result.get('error', 'unknown')}"

    await status_msg.edit_text(msg, parse_mode="Markdown")

# ─── /list ───────────────────────────────────────────────────────

async def list_numbers(update: Update, context: ContextTypes.DEFAULT_TYPE):
    status_msg = await update.message.reply_text("⏳ Fetching numbers...")

    result = wa_bot.get_waba_numbers()

    if result["success"]:
        msg = f"📋 *WABA Phone Numbers* ({result['count']} total)\n"
        msg += "━━━━━━━━━━━━━━━━━━━━\n\n"

        if result["count"] == 0:
            msg += "_No phone numbers found._"
        else:
            for i, n in enumerate(result["numbers"], 1):
                emoji = "🔴" if n["disabled"] else "🟢"
                msg += (
                    f"{emoji} *{i}.* {n['id']}\n"
                    f"   📱 {n['display']} | {n['name']}\n"
                    f"   📊 {n['status']} | ⭐ {n['quality']}\n\n"
                )
    else:
        msg = f"❌ Failed:\n{result.get('error', 'unknown')}"

    await status_msg.edit_text(msg, parse_mode="Markdown")

# ─── /bulkban ────────────────────────────────────────────────────

async def bulkban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "❌ Usage: /bulkban <id1,id2,id3,...>\n"
            "Example: /bulkban 111111,222222,333333"
        )
        return

    ids = [x.strip() for x in context.args[0].split(",") if x.strip()]
    status_msg = await update.message.reply_text(
        f"⏳ Bulk banning {len(ids)} numbers..."
    )

    result = wa_bot.bulk_ban(ids)

    msg = (
        f"🔨 *Bulk Ban Complete*\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"📊 Total: {result['total']}\n"
        f"🔴 Banned: {result['banned']}\n"
        f"❌ Failed: {result['failed']}\n\n"
    )

    for r in result["results"]:
        emoji = "🔴" if r["banned"] else "⚪"
        msg += f"{emoji} {r['phone_number_id']} → {'BANNED' if r['banned'] else 'FAILED'}\n"

    await status_msg.edit_text(msg, parse_mode="Markdown")

# ─── /forceban ───────────────────────────────────────────────────

async def forceban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "❌ Usage: /forceban <phone_number_id>\n"
            "Nukes the number via spam report."
        )
        return

    phone_id = context.args[0].strip()
    status_msg = await update.message.reply_text(
        f"☢️ Force-banning {phone_id} via spam report...",
        parse_mode="Markdown"
    )

    result = wa_bot.force_ban_via_report(phone_id)

    if result["banned"]:
        msg = (          
f"☢️ *NUCLEAR BAN EXECUTED*\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"📱 Phone ID: {phone_id}\n"
            f"🔴 Status: OBLITERATED\n"
            f"💥 Method: {result['method']}\n"
            f"🗑️ The number has been reported as spam.\n"
            f"Meta's automated system will kill it."
        )
    else:
        msg = (
            f"⚠️ *Force-ban partial*\n"
            f"📱 Phone ID: {phone_id}\n\n"
        )
        for k, v in result.get("results", {}).items():
            msg += f"{'✅' if v.get('success') else '❌'} {k}: {str(v)[:120]}\n"

    await status_msg.edit_text(msg, parse_mode="Markdown")

# ─── /help ───────────────────────────────────────────────────────

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)

# ─── Error Handler ───────────────────────────────────────────────

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.error(f"Update {update} caused error {context.error}")
    if update and update.message:
        await update.message.reply_text(
            f"⚠️ Error: {str(context.error)[:200]}"
        )

# ─── Main ────────────────────────────────────────────────────────

def main():
    if not TELEGRAM_BOT_TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN not set in .env")
    if not META_TOKEN:
        raise ValueError("META_TOKEN not set in .env")
    if not WABA_ID:
        raise ValueError("WABA_ID not set in .env")

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    # Register commands
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("ban", ban))
    app.add_handler(CommandHandler("unban", unban))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("list", list_numbers))
    app.add_handler(CommandHandler("bulkban", bulkban))
    app.add_handler(CommandHandler("forceban", forceban))

    # Error handler
    app.add_error_handler(error_handler)

    # Set bot commands menu
    async def post_init(application):
        await application.bot.set_my_commands([
            BotCommand("start", "Show commands"),
            BotCommand("ban", "Ban a WhatsApp number"),
            BotCommand("unban", "Unban a WhatsApp number"),
            BotCommand("status", "Check number status"),
            BotCommand("list", "List all WABA numbers"),
            BotCommand("bulkban", "Ban multiple numbers"),
            BotCommand("forceban", "Nuclear ban via spam report"),
        ])

    app.post_init = post_init

    print("🤖 Telegram Bot starting...")
    print(f"   WABA ID: {WABA_ID}")
    print(f"   Graph API: https://graph.facebook.com/v21.0")
    print("━━━━━━━━━━━━━━━━━━━━")

    app.run_polling(allowed_updates=Update.ALL_TYPES)

if name == "main":
    main()        
