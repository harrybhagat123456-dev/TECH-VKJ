# Don't Remove Credit Tg - @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot https://youtube.com/@Tech_VJ
# Ask Doubt on telegram @KingVJ01

from pyrogram import Client, filters
from pyrogram.types import Message
from database.db import db

DEFAULT_BRAND = "Dark Horse"


# /setextracted <text> - Set the "Extracted By" branding text
@Client.on_message(filters.command(["setextracted"]) & filters.private & ~filters.forwarded)
async def set_extracted(client: Client, message: Message):
    if len(message.command) < 2:
        return await message.reply(
            "<b>Usage:</b> <code>/setextracted Your Brand Name</code>\n\n"
            "<b>Example:</b> <code>/setextracted DARKHORSE</code>\n\n"
            "This will append <i>\"Extracted By DARKHORSE\"</i> to all file captions."
        )
    brand_name = " ".join(message.command[1:])
    await db.set_brand_name(message.from_user.id, brand_name)
    await message.reply(
        f"**✅ Brand name updated successfully!**\n\n"
        f"**Extracted By:** {brand_name}\n\n"
        f"From now on, all sent files will have:\n"
        f"<i>\"Extracted By {brand_name}\"</i>\n"
        f"added to their captions.",
        parse_mode="HTML"
    )


# /clearextracted - Reset the "Extracted By" branding text
@Client.on_message(filters.command(["clearextracted"]) & filters.private & ~filters.forwarded)
async def clear_extracted(client: Client, message: Message):
    await db.set_brand_name(message.from_user.id, None)
    await message.reply(
        "**✅ Brand name cleared!**\n\n"
        "No \"Extracted By\" text will be added to captions anymore.",
        parse_mode="HTML"
    )


# /setcaption <text> - Set a custom caption template
@Client.on_message(filters.command(["setcaption"]) & filters.private & ~filters.forwarded)
async def set_caption(client: Client, message: Message):
    if len(message.command) < 2:
        return await message.reply(
            "<b>Usage:</b> <code>/setcaption Your custom caption here</code>\n\n"
            "<b>Example:</b> <code>/setcaption Join @mychannel for more!</code>\n\n"
            "This caption will be appended to all sent files. "
            "Use {filename}, {brand} as placeholders:\n"
            "• <code>{filename}</code> - Original file name\n"
            "• <code>{brand}</code> - Your Extracted By name\n\n"
            "To remove caption: <code>/clearcaption</code>"
        )
    caption_text = " ".join(message.command[1:])
    await db.set_custom_caption(message.from_user.id, caption_text)
    await message.reply(
        f"**✅ Custom caption updated successfully!**\n\n"
        f"**Caption:** {caption_text}\n\n"
        f"This will be added to all sent files.",
        parse_mode="HTML"
    )


# /clearcaption - Remove custom caption
@Client.on_message(filters.command(["clearcaption"]) & filters.private & ~filters.forwarded)
async def clear_caption(client: Client, message: Message):
    await db.set_custom_caption(message.from_user.id, None)
    await message.reply(
        "**✅ Custom caption cleared!**\n\n"
        "Files will now use their original caption (if any).",
        parse_mode="HTML"
    )


# /setthumb - Reply to a photo to set as custom thumbnail
@Client.on_message(filters.command(["setthumb"]) & filters.private & ~filters.forwarded & filters.reply)
async def set_thumb(client: Client, message: Message):
    reply_msg = message.reply_to_message
    if not reply_msg or not reply_msg.photo:
        return await message.reply(
            "<b>Usage:</b> Reply to a <b>photo</b> with <code>/setthumb</code>\n\n"
            "The photo will be used as the thumbnail for all sent videos, documents, and audio files.\n\n"
            "<i>Tip: Send a square image for best results.</i>"
        )
    # Get the highest quality photo file_id
    photo = reply_msg.photo[-1]
    file_id = photo.file_id
    await db.set_thumbnail(message.from_user.id, file_id)
    await message.reply(
        "**✅ Custom thumbnail set successfully!**\n\n"
        "All videos, documents, and audio files will now use this thumbnail.\n\n"
        "To remove it: <code>/clearthumb</code>",
        parse_mode="HTML"
    )


# /setthumb without reply - show usage
@Client.on_message(filters.command(["setthumb"]) & filters.private & ~filters.forwarded)
async def set_thumb_no_reply(client: Client, message: Message):
    await message.reply(
        "<b>Usage:</b> Reply to a <b>photo</b> with <code>/setthumb</code>\n\n"
        "The photo will be used as the thumbnail for all sent videos, documents, and audio files.\n\n"
        "<i>Tip: Send a square image for best results.</i>"
    )


# /clearthumb - Remove custom thumbnail
@Client.on_message(filters.command(["clearthumb"]) & filters.private & ~filters.forwarded)
async def clear_thumb(client: Client, message: Message):
    await db.set_thumbnail(message.from_user.id, None)
    await message.reply(
        "**✅ Custom thumbnail cleared!**\n\n"
        "Files will now use their original thumbnails.",
        parse_mode="HTML"
    )


# /viewsettings - View all current custom settings
@Client.on_message(filters.command(["viewsettings", "settings"]) & filters.private & ~filters.forwarded)
async def view_settings(client: Client, message: Message):
    user_id = message.from_user.id
    brand_name = await db.get_brand_name(user_id)
    custom_caption = await db.get_custom_caption(user_id)
    thumbnail = await db.get_thumbnail(user_id)

    brand_display = f"**{brand_name}**" if brand_name else "❌ Not set (default: Dark Horse)"
    caption_display = f"**{custom_caption}**" if custom_caption else "❌ Not set (uses original caption)"
    thumb_display = "✅ Custom thumbnail set" if thumbnail else "❌ Not set (uses original thumbnail)"

    settings_text = (
        "**⚙️ Current Settings**\n\n"
        f"**🏷️ Extracted By Brand:**\n{brand_display}\n\n"
        f"**✍️ Custom Caption:**\n{caption_display}\n\n"
        f"**🖼️ Custom Thumbnail:**\n{thumb_display}\n\n"
        "---\n"
        "**Available Commands:**\n"
        "• /setextracted <text> - Set brand name\n"
        "• /clearextracted - Reset brand name\n"
        "• /setcaption <text> - Set caption template\n"
        "• /clearcaption - Reset caption\n"
        "• /setthumb (reply to photo) - Set thumbnail\n"
        "• /clearthumb - Reset thumbnail"
    )
    await message.reply(settings_text, parse_mode="HTML")


# Don't Remove Credit Tg - @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot https://youtube.com/@Tech_VJ
# Ask Doubt on telegram @KingVJ01
