"""
Social Media Agent - Main Entry Point
Telegram Bot + Claude AI Brain + Playwright Execution Engine
"""

import asyncio
import logging
import os
import json
from datetime import datetime
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters
)
from brain import ContentBrain
from executor import BrowserExecutor
from state_manager import AgentStateManager

load_dotenv()
logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("agent.log")
    ]
)
logger = logging.getLogger("SocialAgent")

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
ALLOWED_USER_ID = int(os.getenv("TELEGRAM_USER_ID", "0"))

brain = ContentBrain()
executor = BrowserExecutor()
state = AgentStateManager()


def auth_required(func):
    """Decorator: only allow the configured user."""
    async def wrapper(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        uid = update.effective_user.id
        if ALLOWED_USER_ID and uid != ALLOWED_USER_ID:
            await update.message.reply_text("⛔ Unauthorized.")
            return
        return await func(update, ctx)
    wrapper.__name__ = func.__name__
    return wrapper


@auth_required
async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    msg = (
        "🤖 *Social Media Agent Online*\n\n"
        "Commands:\n"
        "• `/brainstorm` – Plan your week's content\n"
        "• `/draft <topic>` – Generate a post on a topic\n"
        "• `/week` – Generate a full week of posts\n"
        "• `/status` – Check pending posts\n"
        "• `/trends` – Get current platform algorithm trends\n"
        "• `/cancel` – Cancel pending action\n\n"
        "Or just *chat naturally* and I'll understand what you need 💬"
    )
    await update.message.reply_text(msg, parse_mode="Markdown")


@auth_required
async def cmd_brainstorm(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🧠 Starting brainstorm session... Tell me your goals, audience, or topics for this week!")
    state.set_mode(update.effective_user.id, "brainstorm")


@auth_required
async def cmd_trends(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔍 Researching current algorithm trends...")
    trends = await brain.get_platform_trends()
    await update.message.reply_text(trends, parse_mode="Markdown")


@auth_required
async def cmd_draft(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    topic = " ".join(ctx.args) if ctx.args else None
    if not topic:
        await update.message.reply_text("📝 What topic should I draft a post about?")
        state.set_mode(update.effective_user.id, "awaiting_topic")
        return
    await _generate_draft(update, ctx, topic)


@auth_required
async def cmd_week(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📅 Generating a full week of content... This will take a moment.")
    weekly_plan = await brain.generate_weekly_plan()
    state.store_weekly_plan(update.effective_user.id, weekly_plan)

    msg = "📅 *Your Week of Content:*\n\n"
    for i, post in enumerate(weekly_plan, 1):
        msg += f"*Day {i} – {post['platform']}*\n{post['preview']}\n\n"

    keyboard = [
        [InlineKeyboardButton("✅ Approve All & Schedule", callback_data="approve_week")],
        [InlineKeyboardButton("✏️ Edit Individual Posts", callback_data="edit_week")],
        [InlineKeyboardButton("🔄 Regenerate", callback_data="regen_week")]
    ]
    await update.message.reply_text(msg, parse_mode="Markdown",
                                     reply_markup=InlineKeyboardMarkup(keyboard))


@auth_required
async def cmd_status(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    pending = state.get_pending_posts(update.effective_user.id)
    if not pending:
        await update.message.reply_text("✅ No pending posts. Queue is clear!")
        return
    msg = f"📋 *{len(pending)} pending post(s):*\n\n"
    for p in pending:
        msg += f"• {p['platform']} – {p['scheduled_for']} – {p['preview'][:50]}...\n"
    await update.message.reply_text(msg, parse_mode="Markdown")


@auth_required
async def handle_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text
    mode = state.get_mode(uid)

    if mode == "awaiting_topic":
        state.clear_mode(uid)
        await _generate_draft(update, ctx, text)
        return

    if mode == "brainstorm":
        response = await brain.brainstorm(text, state.get_conversation(uid))
        state.add_to_conversation(uid, "user", text)
        state.add_to_conversation(uid, "assistant", response)
        await update.message.reply_text(response, parse_mode="Markdown")
        return

    # Natural language fallback – let the brain decide intent
    intent = await brain.classify_intent(text)
    if intent == "draft":
        await _generate_draft(update, ctx, text)
    elif intent == "brainstorm":
        state.set_mode(uid, "brainstorm")
        response = await brain.brainstorm(text, [])
        await update.message.reply_text(response, parse_mode="Markdown")
    else:
        response = await brain.general_chat(text)
        await update.message.reply_text(response, parse_mode="Markdown")


async def _generate_draft(update: Update, ctx: ContextTypes.DEFAULT_TYPE, topic: str):
    uid = update.effective_user.id
    await update.message.reply_text(f"✍️ Drafting posts about: *{topic}*...", parse_mode="Markdown")

    drafts = await brain.generate_drafts(topic)
    state.store_drafts(uid, drafts)

    for platform, content in drafts.items():
        emoji_map = {"linkedin": "💼", "instagram": "📸", "facebook": "👥"}
        emoji = emoji_map.get(platform, "📱")

        msg = f"{emoji} *{platform.upper()} Draft:*\n\n{content}"
        keyboard = [
            [
                InlineKeyboardButton("✅ Approve & Post", callback_data=f"approve_{platform}"),
                InlineKeyboardButton("✏️ Edit", callback_data=f"edit_{platform}"),
            ],
            [
                InlineKeyboardButton("🔄 Regenerate", callback_data=f"regen_{platform}"),
                InlineKeyboardButton("🗑️ Discard", callback_data=f"discard_{platform}"),
            ]
        ]
        await update.message.reply_text(msg, parse_mode="Markdown",
                                         reply_markup=InlineKeyboardMarkup(keyboard))


async def handle_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = query.from_user.id
    data = query.data

    if data.startswith("approve_") and not data.startswith("approve_week"):
        platform = data.replace("approve_", "")
        drafts = state.get_drafts(uid)
        content = drafts.get(platform)
        if not content:
            await query.edit_message_text("❌ Draft not found. Please regenerate.")
            return

        await query.edit_message_text(f"⏳ Posting to {platform.upper()}...")
        try:
            result = await executor.post_to_platform(platform, content)
            if result["success"]:
                await query.edit_message_text(f"✅ Posted to {platform.upper()} successfully!\n🕐 {result['timestamp']}")
            else:
                await query.edit_message_text(f"❌ Failed to post to {platform.upper()}: {result['error']}")
        except Exception as e:
            logger.error(f"Post error: {e}")
            await query.edit_message_text(f"❌ Error: {str(e)}")

    elif data.startswith("edit_") and not data.startswith("edit_week"):
        platform = data.replace("edit_", "")
        await query.edit_message_text(
            f"✏️ Send me your edited version for *{platform.upper()}*:",
            parse_mode="Markdown"
        )
        state.set_mode(uid, f"editing_{platform}")

    elif data.startswith("regen_") and not data.startswith("regen_week"):
        platform = data.replace("regen_", "")
        drafts = state.get_drafts(uid)
        topic = state.get_last_topic(uid, "content")
        await query.edit_message_text(f"🔄 Regenerating {platform.upper()} post...")
        new_content = await brain.regenerate_single(platform, topic)
        drafts[platform] = new_content
        state.store_drafts(uid, drafts)

        emoji_map = {"linkedin": "💼", "instagram": "📸", "facebook": "👥"}
        emoji = emoji_map.get(platform, "📱")
        keyboard = [
            [InlineKeyboardButton("✅ Approve & Post", callback_data=f"approve_{platform}"),
             InlineKeyboardButton("✏️ Edit", callback_data=f"edit_{platform}")],
            [InlineKeyboardButton("🔄 Regenerate Again", callback_data=f"regen_{platform}"),
             InlineKeyboardButton("🗑️ Discard", callback_data=f"discard_{platform}")]
        ]
        await query.edit_message_text(
            f"{emoji} *{platform.upper()} New Draft:*\n\n{new_content}",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data.startswith("discard_"):
        platform = data.replace("discard_", "")
        await query.edit_message_text(f"🗑️ {platform.upper()} post discarded.")

    elif data == "approve_week":
        await query.edit_message_text("⏳ Posting all approved content...")
        weekly = state.get_weekly_plan(uid)
        results = []
        for post in weekly:
            r = await executor.post_to_platform(post["platform"], post["content"])
            results.append(f"{'✅' if r['success'] else '❌'} {post['platform'].upper()}")
        await query.edit_message_text("Weekly posting complete!\n" + "\n".join(results))

    elif data == "regen_week":
        await query.edit_message_text("🔄 Regenerating weekly plan...")
        # Trigger full regen
        ctx.user_data["regen_week"] = True


def main():
    if not TELEGRAM_TOKEN:
        raise ValueError("TELEGRAM_TOKEN not set in .env")

    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("brainstorm", cmd_brainstorm))
    app.add_handler(CommandHandler("draft", cmd_draft))
    app.add_handler(CommandHandler("week", cmd_week))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("trends", cmd_trends))
    app.add_handler(CallbackQueryHandler(handle_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("🤖 Social Media Agent is running...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
