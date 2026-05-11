# Don't Remove Credit Tg - @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot https://youtube.com/@Tech_VJ
# Ask Doubt on telegram @KingVJ01

import logging
from pyrogram import Client, filters, enums
from pyrogram.types import Message
from database.db import db
from TechVJ.state import settings_state

logger = logging.getLogger(__name__)

HTML = enums.ParseMode.HTML


@Client.on_message(filters.command(["setextracted"]) & filters.private & ~filters.forwarded)
async def set_extracted(client: Client, message: Message):
    if len(message.command) < 2:
        settings_state[message.from_user.id] = "waiting_brand"
        return await message.reply(
            "🏷️ <b>What should your brand name be?</b>\n\n"
            "Just type it and send — for example: <code>DARKHORSE</code>\n\n"
            "It will appear as <i>\"Extracted By DARKHORSE\"</i> on all your files.",
            parse_mode=HTML
        )
    brand_name = " ".join(message.command[1:])
    try:
        await db.set_brand_name(message.from_user.id, brand_name)
        logger.info(f"Brand name set for user {message.from_user.id}: {brand_name}")
        await message.reply(
            f"✅ <b>Brand name saved!</b>\n\n"
            f"🏷️ <b>Extracted By:</b> <code>{brand_name}</code>\n\n"
            f"All sent files will now include <i>\"Extracted By {brand_name}\"</i> in their captions.",
            parse_mode=HTML
        )
    except Exception as e:
        logger.error(f"Failed to set brand name for {message.from_user.id}: {e}")
        await message.reply(f"❌ <b>Failed to save brand name.</b>\n\nError: <code>{e}</code>", parse_mode=HTML)


@Client.on_message(filters.command(["clearextracted"]) & filters.private & ~filters.forwarded)
async def clear_extracted(client: Client, message: Message):
    try:
        await db.set_brand_name(message.from_user.id, None)
        logger.info(f"Brand name cleared for user {message.from_user.id}")
        await message.reply(
            "✅ <b>Brand name cleared!</b>\n\n"
            "No <i>\"Extracted By\"</i> text will be added to captions anymore.",
            parse_mode=HTML
        )
    except Exception as e:
        logger.error(f"Failed to clear brand name for {message.from_user.id}: {e}")
        await message.reply(f"❌ <b>Failed to clear brand name.</b>\n\nError: <code>{e}</code>", parse_mode=HTML)


@Client.on_message(filters.command(["setcaption"]) & filters.private & ~filters.forwarded)
async def set_caption(client: Client, message: Message):
    if len(message.command) < 2:
        settings_state[message.from_user.id] = "waiting_caption"
        return await message.reply(
            "✍️ <b>What caption should be added to your files?</b>\n\n"
            "Just type it and send. You can use placeholders:\n"
            "• <code>{filename}</code> — Original file name\n"
            "• <code>{brand}</code> — Your brand name\n\n"
            "<b>Example:</b> <code>Join @mychannel for more!</code>",
            parse_mode=HTML
        )
    caption_text = " ".join(message.command[1:])
    try:
        await db.set_custom_caption(message.from_user.id, caption_text)
        logger.info(f"Custom caption set for user {message.from_user.id}: {caption_text}")
        await message.reply(
            f"✅ <b>Custom caption saved!</b>\n\n"
            f"✍️ <b>Caption:</b> <code>{caption_text}</code>\n\n"
            f"This will be appended to all sent files.",
            parse_mode=HTML
        )
    except Exception as e:
        logger.error(f"Failed to set caption for {message.from_user.id}: {e}")
        await message.reply(f"❌ <b>Failed to save caption.</b>\n\nError: <code>{e}</code>", parse_mode=HTML)


@Client.on_message(filters.command(["clearcaption"]) & filters.private & ~filters.forwarded)
async def clear_caption(client: Client, message: Message):
    try:
        await db.set_custom_caption(message.from_user.id, None)
        logger.info(f"Custom caption cleared for user {message.from_user.id}")
        await message.reply(
            "✅ <b>Custom caption cleared!</b>\n\n"
            "Files will now use their original caption (if any).",
            parse_mode=HTML
        )
    except Exception as e:
        logger.error(f"Failed to clear caption for {message.from_user.id}: {e}")
        await message.reply(f"❌ <b>Failed to clear caption.</b>\n\nError: <code>{e}</code>", parse_mode=HTML)


@Client.on_message(filters.command(["setthumb"]) & filters.private & ~filters.forwarded & filters.reply)
async def set_thumb(client: Client, message: Message):
    reply_msg = message.reply_to_message
    if not reply_msg or not reply_msg.photo:
        return await message.reply(
            "⚠️ <b>Please reply to a photo.</b>\n\n"
            "<b>Usage:</b> Reply to a <b>photo</b> with <code>/setthumb</code>\n\n"
            "<i>Tip: Use a square image for best results.</i>",
            parse_mode=HTML
        )
    try:
        file_id = reply_msg.photo.file_id
        await db.set_thumbnail(message.from_user.id, file_id)
        logger.info(f"Custom thumbnail set for user {message.from_user.id}")
        await message.reply(
            "✅ <b>Custom thumbnail saved!</b>\n\n"
            "🖼️ All videos, documents and audio files will now use this thumbnail.\n\n"
            "To remove: <code>/clearthumb</code>",
            parse_mode=HTML
        )
    except Exception as e:
        logger.error(f"Failed to set thumbnail for {message.from_user.id}: {e}")
        await message.reply(f"❌ <b>Failed to save thumbnail.</b>\n\nError: <code>{e}</code>", parse_mode=HTML)


@Client.on_message(filters.command(["setthumb"]) & filters.private & ~filters.forwarded)
async def set_thumb_no_reply(client: Client, message: Message):
    await message.reply(
        "⚠️ <b>Reply to a photo first.</b>\n\n"
        "<b>Usage:</b> Reply to a <b>photo</b> with <code>/setthumb</code>\n\n"
        "<i>Tip: Use a square image for best results.</i>",
        parse_mode=HTML
    )


@Client.on_message(filters.command(["clearthumb"]) & filters.private & ~filters.forwarded)
async def clear_thumb(client: Client, message: Message):
    try:
        await db.set_thumbnail(message.from_user.id, None)
        logger.info(f"Custom thumbnail cleared for user {message.from_user.id}")
        await message.reply(
            "✅ <b>Custom thumbnail cleared!</b>\n\n"
            "Files will now use their original thumbnails.",
            parse_mode=HTML
        )
    except Exception as e:
        logger.error(f"Failed to clear thumbnail for {message.from_user.id}: {e}")
        await message.reply(f"❌ <b>Failed to clear thumbnail.</b>\n\nError: <code>{e}</code>", parse_mode=HTML)


@Client.on_message(filters.command(["viewsettings", "settings"]) & filters.private & ~filters.forwarded)
async def view_settings(client: Client, message: Message):
    uid = message.from_user.id
    try:
        brand_name     = await db.get_brand_name(uid)
        custom_caption = await db.get_custom_caption(uid)
        thumbnail      = await db.get_thumbnail(uid)

        brand_display   = f"<code>{brand_name}</code>" if brand_name else "❌ Not set"
        caption_display = f"<code>{custom_caption}</code>" if custom_caption else "❌ Not set"
        thumb_display   = "✅ Custom thumbnail is set" if thumbnail else "❌ Not set"

        await message.reply(
            "⚙️ <b>Your Current Settings</b>\n\n"
            f"🏷️ <b>Extracted By Brand:</b>\n{brand_display}\n\n"
            f"✍️ <b>Custom Caption:</b>\n{caption_display}\n\n"
            f"🖼️ <b>Custom Thumbnail:</b>\n{thumb_display}\n\n"
            "──────────────────\n"
            "<b>To change settings:</b>\n"
            "• /setextracted &lt;text&gt; — Set brand name\n"
            "• /clearextracted — Remove brand name\n"
            "• /setcaption &lt;text&gt; — Set caption\n"
            "• /clearcaption — Remove caption\n"
            "• /setthumb (reply to photo) — Set thumbnail\n"
            "• /clearthumb — Remove thumbnail",
            parse_mode=HTML
        )
    except Exception as e:
        logger.error(f"Failed to fetch settings for {uid}: {e}")
        await message.reply(f"❌ <b>Failed to load settings.</b>\n\nError: <code>{e}</code>", parse_mode=HTML)


# Don't Remove Credit Tg - @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot https://youtube.com/@Tech_VJ
# Ask Doubt on telegram @KingVJ01
