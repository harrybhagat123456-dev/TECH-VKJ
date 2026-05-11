# Don't Remove Credit Tg - @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot https://youtube.com/@Tech_VJ
# Ask Doubt on telegram @KingVJ01

import logging
import sys
from pyrogram import Client
from config import API_ID, API_HASH, BOT_TOKEN, STRING_SESSION, LOGIN_SYSTEM

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(name)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)]
)

logger = logging.getLogger(__name__)

logging.getLogger("pyrogram").setLevel(logging.WARNING)

if STRING_SESSION is not None and LOGIN_SYSTEM == False:
    logger.info("Starting TechVJUser client with STRING_SESSION...")
    TechVJUser = Client("TechVJ", api_id=API_ID, api_hash=API_HASH, session_string=STRING_SESSION)
    TechVJUser.start()
    logger.info("TechVJUser client started.")
else:
    TechVJUser = None
    logger.info("LOGIN_SYSTEM is enabled — user sessions managed via database.")

class Bot(Client):

    def __init__(self):
        super().__init__(
            "techvj login",
            api_id=API_ID,
            api_hash=API_HASH,
            bot_token=BOT_TOKEN,
            plugins=dict(root="TechVJ"),
            workers=150,
            sleep_threshold=5
        )

    async def start(self):
        await super().start()
        me = await self.get_me()
        logger.info(f"Bot started successfully!")
        logger.info(f"Bot username : @{me.username}")
        logger.info(f"Bot name     : {me.first_name}")
        logger.info(f"Bot ID       : {me.id}")
        logger.info(f"LOGIN_SYSTEM : {LOGIN_SYSTEM}")

        from pyrogram.types import BotCommand, BotCommandScopeDefault, BotCommandScopeChat
        from config import ADMINS

        user_commands = [
            BotCommand("start",          "Start the bot"),
            BotCommand("help",           "How to use the bot"),
            BotCommand("login",          "Login with your Telegram account"),
            BotCommand("logout",         "Logout from your account"),
            BotCommand("transfer",       "Transfer messages between chats"),
            BotCommand("cancel",         "Cancel the current running task"),
            BotCommand("setextracted",   "Set your Extracted By brand name"),
            BotCommand("clearextracted", "Remove brand name"),
            BotCommand("setcaption",     "Set a custom caption for all files"),
            BotCommand("clearcaption",   "Remove custom caption"),
            BotCommand("setthumb",       "Set a custom thumbnail (reply to photo)"),
            BotCommand("clearthumb",     "Remove custom thumbnail"),
            BotCommand("viewsettings",   "View all your current settings"),
        ]

        admin_commands = user_commands + [
            BotCommand("broadcast", "Broadcast a message to all users"),
            BotCommand("stop",      "Stop the bot process"),
        ]

        await self.set_bot_commands(user_commands, scope=BotCommandScopeDefault())
        try:
            await self.set_bot_commands(admin_commands, scope=BotCommandScopeChat(chat_id=ADMINS))
            logger.info(f"Admin command menu set for ID: {ADMINS}")
        except Exception as e:
            logger.warning(f"Could not set admin commands (admin may not have started the bot yet): {e}")

        logger.info("Bot command menu registered.")
        logger.info("Powered By @VJ_Bots — Waiting for messages...")

    async def stop(self, *args):
        await super().stop()
        logger.info("Bot stopped. Bye!")

if __name__ == "__main__":
    logger.info("Initializing bot...")
    bot = Bot()
    bot.run()

# Don't Remove Credit Tg - @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot https://youtube.com/@Tech_VJ
# Ask Doubt on telegram @KingVJ01
