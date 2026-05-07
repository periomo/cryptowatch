# 🔔 CryptoWatch Agent

AI-powered Telegram bot for real-time cryptocurrency monitoring, price alerts, and portfolio tracking.

## Features

- 📊 **Real-time Prices** — Fetch live prices from Binance API
- 🔔 **Smart Alerts** — Set price targets, get notified when hit
- 💼 **Portfolio Tracker** — Track your holdings and P&L
- 📈 **Market Overview** — Quick market summary with top movers
- 🤖 **Agent Workflow** — Autonomous monitoring with intelligent analysis

## Tech Stack

- Python 3.10+
- python-telegram-bot (Telegram API)
- aiohttp (async HTTP)
- Binance Public API (price data)

## Architecture

```
User sends /price BTC
       ↓
Telegram Bot (src/bot.py)
       ↓
Price Agent (src/agent.py) ← AI analysis layer
       ↓
Binance API (src/api.py)
       ↓
Response back to user
```

## Commands

| Command | Description |
|---------|-------------|
| /price <symbol> | Get current price |
| /stats <symbol> | 24h statistics |
| /movers | Top gainers |
| /alert <symbol> <price> | Set price alert |
| /alerts | List active alerts |
| /add <symbol> <amount> <price> | Add to portfolio |
| /portfolio | View portfolio with P&L |
| /watch <symbol> | Add to watchlist |
| /watchlist | View watchlist |

## Setup

```bash
pip install -r requirements.txt
export TELEGRAM_BOT_TOKEN="your-token-here"
python src/bot.py
```

## How It Works

1. **User Interaction** — User sends commands via Telegram
2. **Price Agent** — Analyzes market data and context
3. **Alert Monitor** — Background task checks prices every 30s
4. **Smart Notifications** — Agent decides when to alert based on volatility

## Demo

Status: ✅ Active
