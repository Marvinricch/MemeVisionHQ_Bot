# 📡 MemeRadar Bot

A Telegram bot for meme coin intelligence — trending coins, new DEX launches, top gainers, and AI-powered analysis using Groq (free).

## Features
- 🔥 Trending meme coins (CoinGecko)
- 🆕 New DEX pair launches (DexScreener)
- 📊 Top 24h gainers (CoinGecko)
- 🤖 AI analysis per coin (Groq LLaMA3 — free)

---

## Setup (Step by Step)

### Step 1: Create Your Bot
1. Open Telegram → search **@BotFather**
2. Send `/newbot`
3. Enter name: `MemeRadar`
4. Enter username: `MemeRadarBot` (or similar)
5. Copy the **BOT_TOKEN** BotFather gives you

### Step 2: Get Free Groq API Key
1. Go to **console.groq.com**
2. Sign up free
3. Click **API Keys → Create API Key**
4. Copy the key

### Step 3: Deploy on Render (Free)
1. Push this folder to a GitHub repo
2. Go to **render.com** → New → Web Service
3. Connect your GitHub repo
4. Set these environment variables:
   - `BOT_TOKEN` = your Telegram bot token
   - `GROQ_API_KEY` = your Groq API key
5. Build command: `pip install -r requirements.txt`
6. Start command: `python bot.py`
7. Click **Deploy**

---

## Commands
| Command | Description |
|---|---|
| `/start` | Main menu with buttons |
| `/trending` | Trending meme coins |
| `/newpairs` | New DEX launches |
| `/gainers` | Top 24h gainers |
| `/analyze [coin]` | AI analysis e.g. `/analyze pepe` |
| `/help` | Command list |

---

## Tech Stack
- Python 3.10+
- python-telegram-bot 20.7
- CoinGecko API (free, no key needed)
- DexScreener API (free, no key needed)
- Groq API (free tier — LLaMA3)

---

⚠️ *Not financial advice. Always DYOR.*
