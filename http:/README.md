

# Telegram WhatsApp Number Ban Bot

Ban, unban, and manage WhatsApp phone numbers via Telegram commands.
Uses Meta Graph API v21.0 with multiple fallback methods to ensure bans stick.

## Setup

`bash
git clone <repo>
cd telegram-wa-ban-bot
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your tokens
python telegram_bot.py
