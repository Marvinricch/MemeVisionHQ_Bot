import os
import logging
import requests
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, ContextTypes
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "YOUR_GROQ_API_KEY_HERE")

COINGECKO_BASE = "https://api.coingecko.com/api/v3"
DEXSCREENER_BASE = "https://api.dexscreener.com/latest/dex"

# ─── Helpers ────────────────────────────────────────────────────────────────

def fmt_num(n):
    if n is None:
        return "N/A"
    if n >= 1_000_000_000:
        return f"${n/1_000_000_000:.2f}B"
    if n >= 1_000_000:
        return f"${n/1_000_000:.2f}M"
    if n >= 1_000:
        return f"${n/1_000:.1f}K"
    return f"${n:.4f}"

def fmt_pct(p):
    if p is None:
        return "N/A"
    arrow = "🟢" if p >= 0 else "🔴"
    return f"{arrow} {p:+.2f}%"

def main_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🔥 Trending", callback_data="trending"),
            InlineKeyboardButton("🆕 New Pairs", callback_data="newpairs"),
        ],
        [
            InlineKeyboardButton("🤖 AI Analysis", callback_data="ai_prompt"),
            InlineKeyboardButton("📊 Top Gainers", callback_data="gainers"),
        ],
        [
            InlineKeyboardButton("ℹ️ Help", callback_data="help"),
        ]
    ])

# ─── Groq AI Analysis ───────────────────────────────────────────────────────

def groq_analyze(coin_data: dict) -> str:
    try:
        prompt = f"""You are MemeRadar, a sharp meme coin analyst. Analyze this coin data and give a punchy 4-line verdict.

Coin: {coin_data.get('name')} ({coin_data.get('symbol', '').upper()})
Price: {coin_data.get('price')}
24h Change: {coin_data.get('change_24h')}%
Market Cap: {coin_data.get('market_cap')}
Volume 24h: {coin_data.get('volume')}
Liquidity: {coin_data.get('liquidity', 'N/A')}

Format your response EXACTLY like this (4 lines only, no extra text):
📊 VERDICT: [BULLISH/BEARISH/NEUTRAL]
🔍 SIGNAL: [one sentence on price action]
⚠️ RISK: [one sentence on risk level]
🎯 WATCH: [one specific thing to monitor]"""

        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": "llama3-8b-8192",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 200,
            "temperature": 0.7
        }
        r = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers=headers, json=payload, timeout=15
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        logger.error(f"Groq error: {e}")
        return "⚠️ AI analysis temporarily unavailable. Try again shortly."

# ─── Data Fetchers ───────────────────────────────────────────────────────────

def get_trending():
    try:
        r = requests.get(f"{COINGECKO_BASE}/search/trending", timeout=10)
        r.raise_for_status()
        coins = r.json().get("coins", [])[:7]
        lines = ["🔥 *TRENDING MEME COINS RIGHT NOW*\n"]
        for i, item in enumerate(coins, 1):
            c = item["item"]
            lines.append(
                f"{i}. *{c['name']}* (`{c['symbol'].upper()}`)\n"
                f"   Rank #{c.get('market_cap_rank', '?')} • Score: {c.get('score', 0)+1}/10\n"
            )
        lines.append("_Data: CoinGecko • Updated live_")
        return "\n".join(lines)
    except Exception as e:
        logger.error(f"Trending error: {e}")
        return "❌ Could not fetch trending coins. Try again in a moment."

def get_new_pairs():
    try:
        r = requests.get(
            f"{DEXSCREENER_BASE}/search?q=meme",
            timeout=10
        )
        r.raise_for_status()
        pairs = r.json().get("pairs", [])
        # Filter: low market cap, high volume ratio = fresh launches
        fresh = [
            p for p in pairs
            if p.get("liquidity", {}).get("usd", 0) > 5000
            and float(p.get("priceChange", {}).get("h24", 0) or 0) != 0
        ][:6]

        if not fresh:
            return "⚠️ No fresh meme pairs found right now. Try again in a few minutes."

        lines = ["🆕 *NEW MEME COIN PAIRS (DEX)*\n"]
        for p in fresh:
            name = p.get("baseToken", {}).get("name", "Unknown")
            symbol = p.get("baseToken", {}).get("symbol", "?")
            price = p.get("priceUsd", "N/A")
            change = p.get("priceChange", {}).get("h24", 0)
            liquidity = p.get("liquidity", {}).get("usd", 0)
            dex = p.get("dexId", "DEX").upper()
            chain = p.get("chainId", "").upper()

            arrow = "🟢" if float(change or 0) >= 0 else "🔴"
            lines.append(
                f"• *{name}* (`{symbol}`) — {chain} / {dex}\n"
                f"  💲{price} | {arrow} {change}% (24h)\n"
                f"  💧 Liq: {fmt_num(liquidity)}\n"
            )
        lines.append("_Data: DexScreener • DYOR — high risk_")
        return "\n".join(lines)
    except Exception as e:
        logger.error(f"New pairs error: {e}")
        return "❌ Could not fetch new pairs. Try again shortly."

def get_gainers():
    try:
        r = requests.get(
            f"{COINGECKO_BASE}/coins/markets",
            params={
                "vs_currency": "usd",
                "category": "meme-token",
                "order": "price_change_percentage_24h_desc",
                "per_page": 7,
                "page": 1,
                "sparkline": False,
                "price_change_percentage": "24h"
            },
            timeout=10
        )
        r.raise_for_status()
        coins = r.json()
        lines = ["📊 *TOP MEME COIN GAINERS (24H)*\n"]
        for i, c in enumerate(coins, 1):
            change = c.get("price_change_percentage_24h", 0)
            lines.append(
                f"{i}. *{c['name']}* (`{c['symbol'].upper()}`)\n"
                f"   💲{c.get('current_price', 'N/A')} | {fmt_pct(change)}\n"
                f"   MCap: {fmt_num(c.get('market_cap'))}\n"
            )
        lines.append("_Data: CoinGecko • Not financial advice_")
        return "\n".join(lines)
    except Exception as e:
        logger.error(f"Gainers error: {e}")
        return "❌ Could not fetch gainers. Try again shortly."

def get_coin_analysis(symbol: str):
    try:
        # Search coin
        r = requests.get(
            f"{COINGECKO_BASE}/search?query={symbol}", timeout=10
        )
        r.raise_for_status()
        results = r.json().get("coins", [])
        if not results:
            return f"❌ Coin `{symbol}` not found. Try the full name or check spelling."

        coin_id = results[0]["id"]
        r2 = requests.get(
            f"{COINGECKO_BASE}/coins/{coin_id}",
            params={"localization": False, "sparkline": False},
            timeout=10
        )
        r2.raise_for_status()
        data = r2.json()
        market = data.get("market_data", {})

        coin_data = {
            "name": data.get("name"),
            "symbol": data.get("symbol"),
            "price": market.get("current_price", {}).get("usd"),
            "change_24h": market.get("price_change_percentage_24h"),
            "market_cap": fmt_num(market.get("market_cap", {}).get("usd")),
            "volume": fmt_num(market.get("total_volume", {}).get("usd")),
            "liquidity": "N/A"
        }

        ai_verdict = groq_analyze(coin_data)

        msg = (
            f"🤖 *AI ANALYSIS: {coin_data['name'].upper()}*\n\n"
            f"💲 Price: `${coin_data['price']}`\n"
            f"📈 24h: {fmt_pct(coin_data['change_24h'])}\n"
            f"🏦 MCap: `{coin_data['market_cap']}`\n"
            f"📦 Volume: `{coin_data['volume']}`\n\n"
            f"━━━━━━━━━━━━━━━━\n"
            f"{ai_verdict}\n"
            f"━━━━━━━━━━━━━━━━\n"
            f"_⚠️ Not financial advice. DYOR._"
        )
        return msg
    except Exception as e:
        logger.error(f"Analysis error: {e}")
        return "❌ Analysis failed. Check the coin name and try again."

# ─── Command Handlers ────────────────────────────────────────────────────────

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    welcome = (
        "📡 *Welcome to MemeRadar Bot!*\n\n"
        "Your on-chain meme coin intelligence scanner.\n\n"
        "🔥 Trending coins\n"
        "🆕 New DEX launches\n"
        "🤖 AI-powered analysis\n"
        "📊 Top 24h gainers\n\n"
        "Choose an option below 👇"
    )
    await update.message.reply_text(
        welcome, parse_mode="Markdown", reply_markup=main_keyboard()
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "📡 *MemeRadar Commands*\n\n"
        "/start — Main menu\n"
        "/trending — Trending meme coins\n"
        "/newpairs — Fresh DEX launches\n"
        "/gainers — Top 24h gainers\n"
        "/analyze [coin] — AI analysis\n"
        "  Example: `/analyze dogecoin`\n\n"
        "_⚠️ Always DYOR. Not financial advice._"
    )
    await update.message.reply_text(text, parse_mode="Markdown")

async def trending_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = await update.message.reply_text("🔍 Scanning trends...")
    text = get_trending()
    await msg.edit_text(text, parse_mode="Markdown", reply_markup=main_keyboard())

async def newpairs_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = await update.message.reply_text("🔍 Scanning new pairs...")
    text = get_new_pairs()
    await msg.edit_text(text, parse_mode="Markdown", reply_markup=main_keyboard())

async def gainers_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = await update.message.reply_text("🔍 Fetching top gainers...")
    text = get_gainers()
    await msg.edit_text(text, parse_mode="Markdown", reply_markup=main_keyboard())

async def analyze_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "Usage: `/analyze [coin name or symbol]`\nExample: `/analyze dogecoin`",
            parse_mode="Markdown"
        )
        return
    symbol = " ".join(context.args).lower()
    msg = await update.message.reply_text(f"🤖 Analyzing *{symbol}*...", parse_mode="Markdown")
    text = get_coin_analysis(symbol)
    await msg.edit_text(text, parse_mode="Markdown", reply_markup=main_keyboard())

# ─── Callback Handler ────────────────────────────────────────────────────────

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data == "trending":
        await query.edit_message_text("🔍 Scanning trends...", parse_mode="Markdown")
        text = get_trending()
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=main_keyboard())

    elif data == "newpairs":
        await query.edit_message_text("🔍 Scanning new pairs...", parse_mode="Markdown")
        text = get_new_pairs()
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=main_keyboard())

    elif data == "gainers":
        await query.edit_message_text("🔍 Fetching top gainers...", parse_mode="Markdown")
        text = get_gainers()
        await query.edit_message_text(text, parse_mode="Markdown", reply_markup=main_keyboard())

    elif data == "ai_prompt":
        await query.edit_message_text(
            "🤖 *AI Coin Analysis*\n\nSend a command like:\n`/analyze dogecoin`\nor\n`/analyze pepe`",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("⬅️ Back", callback_data="back_home")
            ]])
        )

    elif data == "help":
        text = (
            "📡 *MemeRadar Help*\n\n"
            "/trending — Trending meme coins\n"
            "/newpairs — Fresh DEX launches\n"
            "/gainers — Top 24h gainers\n"
            "/analyze [coin] — AI analysis\n\n"
            "_⚠️ Not financial advice. DYOR._"
        )
        await query.edit_message_text(
            text, parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("⬅️ Back", callback_data="back_home")
            ]])
        )

    elif data == "back_home":
        welcome = (
            "📡 *MemeRadar Bot*\n\n"
            "Choose an option below 👇"
        )
        await query.edit_message_text(
            welcome, parse_mode="Markdown", reply_markup=main_keyboard()
        )

# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("trending", trending_cmd))
    app.add_handler(CommandHandler("newpairs", newpairs_cmd))
    app.add_handler(CommandHandler("gainers", gainers_cmd))
    app.add_handler(CommandHandler("analyze", analyze_cmd))
    app.add_handler(CallbackQueryHandler(button_handler))

    logger.info("MemeRadar Bot is running...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
