"""
Binance API client - fetches live crypto prices.
Uses public endpoints, no API key needed.
"""

import aiohttp
from typing import Optional

BASE_URL = "https://api.binance.com/api/v3"


async def get_price(symbol: str) -> Optional[dict]:
    """Get current price for a symbol (e.g. 'BTC')."""
    pair = f"{symbol.upper()}USDT"
    async with aiohttp.ClientSession() as session:
        url = f"{BASE_URL}/ticker/price?symbol={pair}"
        async with session.get(url) as resp:
            if resp.status == 200:
                data = await resp.json()
                return {
                    "symbol": symbol.upper(),
                    "price": float(data["price"]),
                    "pair": pair
                }
            return None


async def get_24h_stats(symbol: str) -> Optional[dict]:
    """Get 24h price change and volume."""
    pair = f"{symbol.upper()}USDT"
    async with aiohttp.ClientSession() as session:
        url = f"{BASE_URL}/ticker/24hr?symbol={pair}"
        async with session.get(url) as resp:
            if resp.status == 200:
                data = await resp.json()
                return {
                    "symbol": symbol.upper(),
                    "price": float(data["lastPrice"]),
                    "change_pct": float(data["priceChangePercent"]),
                    "high": float(data["highPrice"]),
                    "low": float(data["lowPrice"]),
                    "volume": float(data["volume"]),
                }
            return None


async def get_top_movers(limit: int = 5) -> list:
    """Get top gainers from USDT pairs."""
    async with aiohttp.ClientSession() as session:
        url = f"{BASE_URL}/ticker/24hr"
        async with session.get(url) as resp:
            if resp.status == 200:
                data = await resp.json()
                usdt_pairs = [
                    t for t in data
                    if t["symbol"].endswith("USDT")
                    and not any(x in t["symbol"] for x in ["UP", "DOWN", "BULL", "BEAR"])
                ]
                sorted_data = sorted(
                    usdt_pairs,
                    key=lambda x: float(x["priceChangePercent"]),
                    reverse=True
                )
                return [{
                    "symbol": t["symbol"].replace("USDT", ""),
                    "price": float(t["lastPrice"]),
                    "change_pct": float(t["priceChangePercent"]),
                } for t in sorted_data[:limit]]
            return []


async def get_multiple_prices(symbols: list) -> dict:
    """Get prices for multiple symbols at once."""
    pairs = [f"{s.upper()}USDT" for s in symbols]
    async with aiohttp.ClientSession() as session:
        url = f"{BASE_URL}/ticker/price"
        params = {"symbols": str(pairs).replace("'", '"')}
        async with session.get(url, params=params) as resp:
            if resp.status == 200:
                data = await resp.json()
                return {
                    item["symbol"].replace("USDT", ""): float(item["price"])
                    for item in data
                }
            return {}
