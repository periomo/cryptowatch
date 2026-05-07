"""
Price Agent - intelligent analysis layer.
Decides when to alert, formats responses, adds context.
"""

from datetime import datetime


class PriceAgent:
    """Agent that analyzes price data and provides smart insights."""

    def __init__(self):
        self.alerts = {}      # user_id -> list of alerts
        self.portfolios = {}  # user_id -> list of holdings
        self.watchlist = {}   # user_id -> list of symbols

    def format_price(self, data: dict) -> str:
        """Format price data into readable message."""
        price = data["price"]
        symbol = data["symbol"]

        if price >= 1000:
            fmt = f"${price:,.2f}"
        elif price >= 1:
            fmt = f"${price:.4f}"
        else:
            fmt = f"${price:.8f}"

        return f"💰 **{symbol}**: {fmt}"

    def format_stats(self, data: dict) -> str:
        """Format 24h stats with emoji indicators."""
        emoji = "🟢" if data["change_pct"] >= 0 else "🔴"
        price = data["price"]

        if price >= 1000:
            fmt = f"${price:,.2f}"
        elif price >= 1:
            fmt = f"${price:.4f}"
        else:
            fmt = f"${price:.8f}"

        lines = [
            f"📊 **{data['symbol']}** {emoji}",
            f"💰 Harga: {fmt}",
            f"📈 24h: {data['change_pct']:+.2f}%",
            f"⬆️ High: ${data['high']:,.2f}",
            f"⬇️ Low: ${data['low']:,.2f}",
        ]
        return "\n".join(lines)

    def format_movers(self, data: list) -> str:
        """Format top movers list."""
        lines = ["🔥 **Top Movers (24h)**\n"]
        for i, coin in enumerate(data, 1):
            emoji = "🟢" if coin["change_pct"] >= 0 else "🔴"
            lines.append(
                f"{i}. {emoji} **{coin['symbol']}**: {coin['change_pct']:+.2f}%"
            )
        return "\n".join(lines)

    def add_alert(self, user_id: int, symbol: str, target_price: float, direction: str):
        """Add a price alert for a user."""
        if user_id not in self.alerts:
            self.alerts[user_id] = []
        self.alerts[user_id].append({
            "symbol": symbol.upper(),
            "target": target_price,
            "direction": direction,
            "created": datetime.now().isoformat(),
            "triggered": False,
        })

    def check_alerts(self, user_id: int, current_price: float, symbol: str) -> list:
        """Check if any alerts should trigger."""
        triggered = []
        if user_id not in self.alerts:
            return triggered

        for alert in self.alerts[user_id]:
            if alert["triggered"] or alert["symbol"] != symbol.upper():
                continue
            if alert["direction"] == "above" and current_price >= alert["target"]:
                alert["triggered"] = True
                triggered.append(alert)
            elif alert["direction"] == "below" and current_price <= alert["target"]:
                alert["triggered"] = True
                triggered.append(alert)

        self.alerts[user_id] = [a for a in self.alerts[user_id] if not a["triggered"]]
        return triggered

    def add_to_portfolio(self, user_id: int, symbol: str, amount: float, buy_price: float):
        """Add a holding to user's portfolio."""
        if user_id not in self.portfolios:
            self.portfolios[user_id] = []
        self.portfolios[user_id].append({
            "symbol": symbol.upper(),
            "amount": amount,
            "buy_price": buy_price,
        })

    def format_portfolio(self, user_id: int, current_prices: dict) -> str:
        """Format portfolio with P&L calculation."""
        if user_id not in self.portfolios or not self.portfolios[user_id]:
            return "💼 Portfolio kosong. Tambah pakai /add <symbol> <amount> <buy_price>"

        lines = ["💼 **Portfolio**\n"]
        total_value = 0
        total_cost = 0

        for holding in self.portfolios[user_id]:
            symbol = holding["symbol"]
            amount = holding["amount"]
            buy_price = holding["buy_price"]
            current = current_prices.get(symbol, buy_price)
            value = amount * current
            cost = amount * buy_price
            pnl = ((current - buy_price) / buy_price) * 100
            emoji = "🟢" if pnl >= 0 else "🔴"

            total_value += value
            total_cost += cost

            lines.append(
                f"{emoji} **{symbol}**: {amount:,.2f} @ ${buy_price:.6f} -> ${current:.6f} ({pnl:+.2f}%)"
            )

        total_pnl = ((total_value - total_cost) / total_cost) * 100 if total_cost > 0 else 0
        total_emoji = "🟢" if total_pnl >= 0 else "🔴"
        lines.append(f"\n💰 Total: ${total_value:,.2f}")
        lines.append(f"{total_emoji} P&L: {total_pnl:+.2f}%")

        return "\n".join(lines)

    def get_active_alerts(self, user_id: int) -> str:
        """Show all active alerts for a user."""
        if user_id not in self.alerts or not self.alerts[user_id]:
            return "🔔 Belum ada alert aktif. Set pakai /alert <symbol> <price>"

        lines = ["🔔 **Active Alerts**\n"]
        for alert in self.alerts[user_id]:
            direction = "naik ke" if alert["direction"] == "above" else "turun ke"
            lines.append(f"• {alert['symbol']}: {direction} ${alert['target']:.6f}")

        return "\n".join(lines)

    def add_to_watchlist(self, user_id: int, symbol: str):
        """Add symbol to user's watchlist."""
        if user_id not in self.watchlist:
            self.watchlist[user_id] = []
        if symbol.upper() not in self.watchlist[user_id]:
            self.watchlist[user_id].append(symbol.upper())

    def format_watchlist(self, user_id: int, current_prices: dict) -> str:
        """Format watchlist with current prices."""
        if user_id not in self.watchlist or not self.watchlist[user_id]:
            return "👀 Watchlist kosong. Tambah pakai /watch <symbol>"

        lines = ["👀 **Watchlist**\n"]
        for symbol in self.watchlist[user_id]:
            price = current_prices.get(symbol, None)
            if price:
                fmt = f"${price:,.2f}" if price >= 1 else f"${price:.8f}"
                lines.append(f"• **{symbol}**: {fmt}")
            else:
                lines.append(f"• **{symbol}**: loading...")

        return "\n".join(lines)
