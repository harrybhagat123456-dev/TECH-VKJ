# VJ Save Restricted Bot

A Telegram bot that downloads and forwards restricted Telegram content (content that normally cannot be saved or forwarded) by post link. Supports both public and private chats, and includes a user login feature using Telegram string sessions.

## Tech Stack

- **Language:** Python 3.12
- **Telegram Framework:** pyrofork (Pyrogram fork)
- **Database:** MongoDB (via motor async driver)
- **Web Server:** Flask (keep-alive endpoint)
- **Package Manager:** pip

## Project Structure

- `bot.py` - Main bot entry point; initializes Pyrogram client and loads plugins
- `app.py` - Flask web server (keep-alive, runs on port 5000)
- `config.py` - Configuration via environment variables
- `database/db.py` - MongoDB database class (user/session management)
- `TechVJ/` - Bot plugin directory
  - `start.py` - Core bot logic: /start, /help, link processing, media download/upload
  - `generate.py` - Telegram string session generation (login feature)
  - `broadcast.py` - Admin broadcast feature
  - `strings.py` - Bot response text constants

## Required Secrets

Set these in Replit Secrets:

| Secret    | Description                          |
|-----------|--------------------------------------|
| BOT_TOKEN | Bot token from @BotFather            |
| API_ID    | Telegram API ID from my.telegram.org |
| API_HASH  | Telegram API Hash from my.telegram.org |
| DB_URI    | MongoDB connection URI               |

## Optional Configuration (via env vars)

- `LOGIN_SYSTEM` - Enable user login feature (default: True)
- `STRING_SESSION` - Telegram user session string (if LOGIN_SYSTEM=False)
- `ADMINS` - Admin Telegram user ID for broadcast
- `CHANNEL_ID` - Channel ID to upload downloaded content
- `DB_NAME` - MongoDB database name (default: vjsavecontentbot)
- `WAITING_TIME` - Delay between requests in seconds (default: 10)
- `ERROR_MESSAGE` - Send errors to admin DM (default: True)

## Workflows

- **Start application** - Runs Flask web server on port 5000 (`python app.py`)
- **Telegram Bot** - Runs the Telegram bot (`python bot.py`)

## Deployment

Configured as a VM deployment (always-running) since the bot requires persistent connection to Telegram.
Run command: `bash -c "python app.py & python bot.py"`
