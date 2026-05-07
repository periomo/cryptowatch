#!/usr/bin/env python3
"""
CryptoWatch Agent - AI-powered crypto monitoring Telegram bot.
Run this file to start the bot.
"""

import os
import asyncio
import logging
from telegram import Update, BotCommand
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)

from api import get_price, get_24h_stats, get_top_movers
from agent import PriceAgent

# Config
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
POLL_INTERVAL = 30  # seconds between price checks

# Setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
agent = PriceAgent()


# --- Commands ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Welcome message."""
    text = (
        "🤖 **CryptoWatch Agent**\n\n"
        "Aku bisa bantu lu monitor harga crypto real-time!\n\n"
        "**Commands:**\n"
        "/price <symbol> - Cek harga\n"
        "/stats <symbol> - Statistik 24h\n"
        "/movers - Top gainers\n"
        "/alert <symbol> <price> - Set alert\n"
        "/alerts - Lihat alert aktif\n"
        "/add <symbol> <amount> <buy_price> - Tambah ke portfolio\n"
        "/portfolio - Lihat portfolio\n"
        "/watch <symbol> - Tambah watchlist\n"
        "/watchlist - Lihat watchlist\n"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


async def price_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get current price."""
    if not context.args:
        await update.message.reply_text("Format: /price BTC")
        return

    symbol = context.args[0].upper()
    data = await get_price(symbol)
    if data:
        msg = agent.format_price(data)
        await update.message.reply_text(msg, parse_mode="Markdown")
    else:
        await update.message.reply_text(f"❌ Symbol {symbol} tidak ditemukan")


async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get 24h statistics."""
    if not context.args:
        await update.message.reply_text("Format: /stats BTC")
        return

    symbol = context.args[0].upper()
    data = await get_24h_stats(symbol)
    if data:
        msg = agent.format_stats(data)
        await update.message.reply_text(msg, parse_mode="Markdown")
    else:
        await update.message.reply_text(f"❌ Symbol {symbol} tidak ditemukan")


async def movers_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get top movers."""
    data = await get_top_movers(5)
    if data:
        msg = agent.format_movers(data)
        await update.message.reply_text(msg, parse_mode="Markdown")
    else:
        await update.message.reply_text("❌ Gagal fetch data")


async def alert_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Set a price alert."""
    if len(context.args) < 2:
        await update.message.reply_text("Format: /alert BTC 100000")
        return

    symbol = context.args[0].upper()
    try:
        target = float(context.args[1])
    except ValueError:
        await update.message.reply_text("❌ Price harus angka")
        return

    current_data = await get_price(symbol)
    if not current_data:
        await update.message.reply_text(f"❌ Symbol {symbol} tidak ditemukan")
        return

    current = current_data["price"]
    direction = "above" if target > current else "below"
    user_id = update.effective_user.id

    agent.add_alert(user_id, symbol, target, direction)
    dir_text = "naik ke" if direction == "above" else "turun ke"
    await update.message.reply_text(
        f"🔔 Alert set: {symbol} {dir_text} ${target:,.6f}\n"
        f"(Sekarang: ${current:,.6f})",
        parse_mode="Markdown"
    )


async def alerts_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List active alerts."""
    user_id = update.effective_user.id
    msg = agent.get_active_alerts(user_id)
    await update.message.reply_text(msg, parse_mode="Markdown")


async def add_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Add to portfolio."""
    if len(context.args) < 3:
        await update.message.reply_text("Format: /add BTC 0.5 65000")
        return

    symbol = context.args[0].upper()
    try:
        amount = float(context.args[1])
        buy_price = float(context.args[2])
    except ValueError:
        await update.message.reply_text("❌ Format: /add BTC <amount> <buy_price>")
        return

    user_id = update.effective_user.id
    agent.add_to_portfolio(user_id, symbol, amount, buy_price)
    await update.message.reply_text(
        f"✅ Ditambahkan: {amount} {symbol} @ ${buy_price:,.2f}",
        parse_mode="Markdown"
    )


async def portfolio_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """View portfolio with P&L."""
    user_id = update.effective_user.id

    prices = {}
    if user_id in agent.portfolios:
        symbols = list(set(h["symbol"] for h in agent.portfolios[user_id]))
        for sym in symbols:
            data = await get_price(sym)
            if data:
                prices[sym] = data["price"]

    msg = agent.format_portfolio(user_id, prices)
    await update.message.reply_text(msg, parse_mode="Markdown")


async def watch_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Add to watchlist."""
    if not context.args:
        await update.message.reply_text("Format: /watch BTC")
        return

    symbol = context.args[0].upper()
    user_id = update.effective_user.id
    agent.add_to_watchlist(user_id, symbol)
    await update.message.reply_text(f"👀 {symbol} ditambahkan ke watchlist")


async def watchlist_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """View watchlist."""
    user_id = update.effective_user.id

    prices = {}
    if user_id in agent.watchlist:
        for sym in agent.watchlist[user_id]:
            data = await get_price(sym)
            if data:
                prices[sym] = data["price"]

    msg = agent.format_watchlist(user_id, prices)
    await update.message.reply_text(msg, parse_mode="Markdown")


# --- Background Alert Checker ---

async def alert_checker(context: ContextTypes.DEFAULT_TYPE):
    """Background task: check all alerts every POLL_INTERVAL seconds."""
    for user_id, alerts in list(agent.alerts.items()):
        symbols = list(set(a["symbol"] for a in alerts if not a["triggered"]))
        for symbol in symbols:
            data = await get_price(symbol)
            if not data:
                continue
            triggered = agent.check_alerts(user_id, data["price"], symbol)
            for alert in triggered:
                try:
                    await context.bot.send_message(
                        chat_id=user_id,
                        text=(
                            f"🚨 **ALERT TRIGGERED!**\n\n"
                            f"{alert['symbol']} sudah mencapai "
                            f"${data['price']:,.6f}!\n"
                            f"Target: ${alert['target']:,.6f}"
                        ),
                        parse_mode="Markdown"
                    )
                except Exception as e:
                    logger.error(f"Failed to send alert: {e}")


# --- Main ---

async def post_init(application: Application):
    """Set bot commands and start background job."""
    await application.bot.set_my_commands([
        BotCommand("start", "Mulai bot"),
        BotCommand("price", "Cek harga crypto"),
        BotCommand("stats", "Statistik 24 jam"),
        BotCommand("movers", "Top gainers hari ini"),
        BotCommand("alert", "Set price alert"),
        BotCommand("alerts", "Lihat alert aktif"),
        BotCommand("add", "Tambah ke portfolio"),
        BotCommand("portfolio", "Lihat portfolio"),
        BotCommand("watch", "Tambah watchlist"),
        BotCommand("watchlist", "Lihat watchlist"),
    ])

    application.job_queue.run_repeating(
        alert_checker,
        interval=POLL_INTERVAL,
        first=5,
    )
    logger.info("✅ Alert checker started")


def main():
    """Start the bot."""
    if not TOKEN:
        print("❌ Set TELEGRAM_BOT_TOKEN environment variable!")
        print("   export TELEGRAM_BOT_TOKEN='your-token-here'")
        return

    app = Application.builder().token(TOKEN).post_init(post_init).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("price", price_cmd))
    app.add_handler(CommandHandler("stats", stats_cmd))
    app.add_handler(CommandHandler("movers", movers_cmd))
    app.add_handler(CommandHandler("alert", alert_cmd))
    app.add_handler(CommandHandler("alerts", alerts_cmd))
    app.add_handler(CommandHandler("add", add_cmd))
    app.add_handler(CommandHandler("portfolio", portfolio_cmd))
    app.add_handler(CommandHandler("watch", watch_cmd))
    app.add_handler(CommandHandler("watchlist", watchlist_cmd))

    print("🚀 CryptoWatch Agent running...")
    app.run_polling()


if __name__ == "__main__":
    main()
