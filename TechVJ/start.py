# Don't Remove Credit Tg - @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot https://youtube.com/@Tech_VJ
# Ask Doubt on telegram @KingVJ01

import os
import asyncio
import logging
import pyrogram
from pyrogram import Client, filters, enums
from pyrogram.errors import FloodWait, UserIsBlocked, InputUserDeactivated, UserAlreadyParticipant, InviteHashExpired, UsernameNotOccupied
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton, Message
from config import API_ID, API_HASH, ERROR_MESSAGE, LOGIN_SYSTEM, STRING_SESSION, CHANNEL_ID, WAITING_TIME
from database.db import db
from TechVJ.strings import HELP_TXT
from bot import TechVJUser

logger = logging.getLogger(__name__)


class batch_temp(object):
    IS_BATCH = {}


# ── Transfer state machine ───────────────────────────────────────────────────
# transfer_state[user_id] = {
#   "step": 1 | 2 | 3,
#   "source": ...,
#   "target": ...,
#   "acc":    <pyrogram Client>
# }
transfer_state = {}

from TechVJ.state import settings_state


def parse_source_chat(text: str):
    text = text.strip()
    if "https://t.me/c/" in text:
        parts = text.split("/")
        return int("-100" + parts[4])
    elif "https://t.me/" in text:
        parts = text.rstrip("/").split("/")
        last = parts[-1]
        return last if not last.isdigit() else int(last)
    else:
        try:
            return int(text)
        except ValueError:
            return text.lstrip("@")


def parse_target_chat(text: str):
    text = text.strip()
    try:
        return int(text)
    except ValueError:
        if text.startswith("https://t.me/"):
            return text.rstrip("/").split("/")[-1]
        return text.lstrip("@")


def parse_message_ids(text: str):
    clean = text.strip().replace(" ", "")
    if "-" in clean:
        parts = clean.split("-", 1)
        try:
            return int(parts[0]), int(parts[1])
        except Exception:
            return None, None
    try:
        val = int(clean)
        return val, val
    except Exception:
        return None, None


async def run_transfer(client: Client, user_id: int, source_chat, target_chat, from_id: int, to_id: int, acc):
    total = to_id - from_id + 1
    status_msg = await client.send_message(
        user_id,
        f"🚀 **Transfer Starting…**\n\n"
        f"📂 Source: `{source_chat}`\n"
        f"📤 Target: `{target_chat}`\n"
        f"📨 Messages: `{from_id}` → `{to_id}` ({total} msgs)\n\n"
        f"Use /cancel to stop."
    )

    batch_temp.IS_BATCH[user_id] = False
    success = 0
    failed = 0
    msg_id_map = {}
    
    # First pass: collect messages
    messages_data = []
    for msg_id in range(from_id, to_id + 1):
        if batch_temp.IS_BATCH.get(user_id):
            break
        try:
            msg = await acc.get_messages(source_chat, msg_id)
            if msg and not msg.empty:
                messages_data.append((msg_id, msg))
        except Exception as e:
            logger.warning(f"[Transfer] Failed to fetch msg {msg_id}: {e}")

    # Load user branding settings once before the loop
    user_brand   = await db.get_brand_name(user_id)
    user_caption = await db.get_custom_caption(user_id)
    thumb_file_id = await db.get_thumbnail(user_id)

    # Download thumbnail to a local path once (file_id can't be used directly as thumb)
    user_thumb = None
    if thumb_file_id:
        try:
            user_thumb = await client.download_media(thumb_file_id)
        except Exception as e:
            logger.warning(f"[Transfer] Failed to download user thumbnail: {e}")
            user_thumb = None

    def strip_extracted_by(text):
        if not text:
            return text
        lines = text.split("\n")
        cleaned = [l for l in lines if "extracted by" not in l.lower()]
        return "\n".join(cleaned).strip() or None

    def build_caption(base_caption, filename=""):
        clean_base = strip_extracted_by(base_caption)
        parts = [clean_base] if clean_base else []
        if user_brand:
            parts.append(f"<b>Extracted By {user_brand}</b>")
        if user_caption:
            tmpl = user_caption
            tmpl = tmpl.replace("{filename}", filename or "Unknown")
            tmpl = tmpl.replace("{brand}", user_brand or "")
            parts.append(tmpl)
        return "\n\n".join(parts) if parts else None

    for msg_id, msg in messages_data:
        if batch_temp.IS_BATCH.get(user_id):
            logger.info(f"[Transfer] Cancelled by user {user_id} at msg {msg_id}")
            break
        try:
            msg_type = get_message_type(msg)
            if not msg_type:
                failed += 1
                continue

            filename = ""
            try:
                if msg.document: filename = msg.document.file_name or ""
                elif msg.video:  filename = msg.video.file_name or ""
                elif msg.audio:  filename = msg.audio.file_name or ""
            except: pass

            final_caption = build_caption(msg.caption or None, filename)

            # Preserve original reply chain: if source 51→1, dest 51→1
            reply_to_dest_id = None
            if msg.reply_to_message_id and from_id <= msg.reply_to_message_id <= to_id:
                reply_to_dest_id = msg_id_map.get(msg.reply_to_message_id)

            # Fast path: copy_message — only when no custom thumbnail is set,
            # because copy_message always carries the source thumbnail.
            used_fast_path = False
            if not user_thumb and msg_type not in ("Text",):
                try:
                    sent = await client.copy_message(
                        target_chat, source_chat, msg_id,
                        caption=final_caption,
                        parse_mode=enums.ParseMode.HTML,
                        reply_to_message_id=reply_to_dest_id
                    )
                    msg_id_map[msg_id] = sent.id
                    success += 1
                    used_fast_path = True
                    logger.info(f"[Transfer] Copied msg {msg_id} via copy_message")
                except Exception:
                    pass

            if not used_fast_path:
                # Slow path: download via user account → re-upload via bot with custom thumb
                if msg_type == "Text":
                    text_out = build_caption(msg.text or "")
                    sent = await client.send_message(target_chat, text_out or msg.text, parse_mode=enums.ParseMode.HTML, reply_to_message_id=reply_to_dest_id)
                    msg_id_map[msg_id] = sent.id
                    success += 1
                else:
                    dl_note = await client.send_message(user_id, f"⬇️ Downloading msg `{msg_id}`…")
                    file = await acc.download_media(msg)
                    await dl_note.delete()

                    # Use user's custom thumbnail if set, else fall back to source thumb
                    if msg_type == "Video":
                        if user_thumb:
                            ph = user_thumb
                        else:
                            try: ph = await acc.download_media(msg.video.thumbs[0].file_id)
                            except: ph = None
                        sent = await client.send_video(target_chat, file, duration=msg.video.duration, width=msg.video.width, height=msg.video.height, thumb=ph, caption=final_caption, parse_mode=enums.ParseMode.HTML, reply_to_message_id=reply_to_dest_id)
                        msg_id_map[msg_id] = sent.id
                        if ph and ph != user_thumb and os.path.exists(ph): os.remove(ph)
                    elif msg_type == "Document":
                        if user_thumb:
                            ph = user_thumb
                        else:
                            try: ph = await acc.download_media(msg.document.thumbs[0].file_id)
                            except: ph = None
                        sent = await client.send_document(target_chat, file, thumb=ph, caption=final_caption, parse_mode=enums.ParseMode.HTML, reply_to_message_id=reply_to_dest_id)
                        msg_id_map[msg_id] = sent.id
                        if ph and ph != user_thumb and os.path.exists(ph): os.remove(ph)
                    elif msg_type == "Audio":
                        if user_thumb:
                            ph = user_thumb
                        else:
                            try: ph = await acc.download_media(msg.audio.thumbs[0].file_id)
                            except: ph = None
                        sent = await client.send_audio(target_chat, file, thumb=ph, caption=final_caption, parse_mode=enums.ParseMode.HTML, reply_to_message_id=reply_to_dest_id)
                        msg_id_map[msg_id] = sent.id
                        if ph and ph != user_thumb and os.path.exists(ph): os.remove(ph)
                    elif msg_type == "Photo":
                        sent = await client.send_photo(target_chat, file, caption=final_caption, parse_mode=enums.ParseMode.HTML, reply_to_message_id=reply_to_dest_id)
                        msg_id_map[msg_id] = sent.id
                    elif msg_type == "Voice":
                        sent = await client.send_voice(target_chat, file, caption=final_caption, parse_mode=enums.ParseMode.HTML, reply_to_message_id=reply_to_dest_id)
                        msg_id_map[msg_id] = sent.id
                    elif msg_type == "Animation":
                        sent = await client.send_animation(target_chat, file, reply_to_message_id=reply_to_dest_id)
                        msg_id_map[msg_id] = sent.id
                    elif msg_type == "Sticker":
                        sent = await client.send_sticker(target_chat, file, reply_to_message_id=reply_to_dest_id)
                        msg_id_map[msg_id] = sent.id

                    if file and os.path.exists(file):
                        os.remove(file)
                    success += 1
                    logger.info(f"[Transfer] Downloaded+uploaded msg {msg_id} ({msg_type})")

        except Exception as e:
            failed += 1
            logger.warning(f"[Transfer] Failed msg {msg_id}: {e}")

        await asyncio.sleep(WAITING_TIME)

    if LOGIN_SYSTEM:
        try:
            await acc.disconnect()
        except Exception:
            pass

    # Clean up downloaded thumbnail
    if user_thumb and os.path.exists(user_thumb):
        try:
            os.remove(user_thumb)
        except Exception:
            pass

    batch_temp.IS_BATCH[user_id] = True

    await status_msg.edit(
        f"✅ **Transfer Complete!**\n\n"
        f"✅ Success: `{success}`\n"
        f"❌ Failed: `{failed}`\n"
        f"📨 Total: `{total}`"
    )
    logger.info(f"[Transfer] Done for user {user_id}: {success}/{total} success")


async def run_transfer_all(client: Client, user_id: int, source_chat, target_chat, acc):
    finding_msg = await client.send_message(
        user_id,
        f"🔍 **Finding latest message…**\n\n"
        f"📂 Source: `{source_chat}`\n"
        f"Please wait…"
    )

    try:
        # Get the newest message ID (get_chat_history returns newest first)
        last_id = None
        async for msg in acc.get_chat_history(source_chat, limit=1):
            last_id = msg.id

        if last_id is None:
            await finding_msg.edit("❌ Could not access the source chat. Make sure the account is a member.")
            return

        # Start from message ID 1 — run_transfer skips empty/deleted IDs automatically
        first_id = 1
        logger.info(f"[Transfer-All] Range: {first_id} → {last_id} in {source_chat}")
        await finding_msg.delete()

    except Exception as e:
        logger.error(f"[Transfer-All] Failed to fetch latest message for {user_id}: {e}")
        await finding_msg.edit(f"❌ Error accessing source chat: `{e}`")
        return

    # Delegate to run_transfer which iterates oldest → newest (1 → last_id)
    await run_transfer(client, user_id, source_chat, target_chat, first_id, last_id, acc)
# ─────────────────────────────────────────────────────────────────────────────


async def downstatus(client, statusfile, message, chat):
    while True:
        if os.path.exists(statusfile):
            break
        await asyncio.sleep(3)
    while os.path.exists(statusfile):
        with open(statusfile, "r") as downread:
            txt = downread.read()
        try:
            await client.edit_message_text(chat, message.id, f"**Downloaded:** **{txt}**")
            await asyncio.sleep(10)
        except:
            await asyncio.sleep(5)


async def upstatus(client, statusfile, message, chat):
    while True:
        if os.path.exists(statusfile):
            break
        await asyncio.sleep(3)
    while os.path.exists(statusfile):
        with open(statusfile, "r") as upread:
            txt = upread.read()
        try:
            await client.edit_message_text(chat, message.id, f"**Uploaded:** **{txt}**")
            await asyncio.sleep(10)
        except:
            await asyncio.sleep(5)


def progress(current, total, message, type):
    with open(f'{message.id}{type}status.txt', "w") as fileup:
        fileup.write(f"{current * 100 / total:.1f}%")


# ── /start ───────────────────────────────────────────────────────────────────
@Client.on_message(filters.command(["start"]))
async def send_start(client: Client, message: Message):
    logger.info(f"/start from {message.from_user.first_name} (ID: {message.from_user.id})")
    if not await db.is_user_exist(message.from_user.id):
        await db.add_user(message.from_user.id, message.from_user.first_name)
    buttons = [[
        InlineKeyboardButton("❣️ Developer", url="https://t.me/kingvj01")
    ], [
        InlineKeyboardButton('🔍 sᴜᴘᴘᴏʀᴛ ɢʀᴏᴜᴘ', url='https://t.me/vj_bot_disscussion'),
        InlineKeyboardButton('🤖 ᴜᴘᴅᴀᴛᴇ ᴄʜᴀɴɴᴇʟ', url='https://t.me/vj_bots')
    ]]
    reply_markup = InlineKeyboardMarkup(buttons)
    await client.send_message(
        chat_id=message.chat.id,
        text=f"<b>👋 Hi {message.from_user.mention}, I am Save Restricted Content Bot, I can send you restricted content by its post link.\n\nFor downloading restricted content /login first.\n\nKnow how to use bot by - /help</b>",
        reply_markup=reply_markup,
        reply_to_message_id=message.id
    )


# ── /help ────────────────────────────────────────────────────────────────────
@Client.on_message(filters.command(["help"]))
async def send_help(client: Client, message: Message):
    await client.send_message(chat_id=message.chat.id, text=f"{HELP_TXT}")


# ── /cancel ──────────────────────────────────────────────────────────────────
@Client.on_message(filters.command(["cancel"]))
async def send_cancel(client: Client, message: Message):
    uid = message.from_user.id
    # Cancel any active transfer flow
    if uid in transfer_state:
        state = transfer_state.pop(uid)
        if LOGIN_SYSTEM:
            try:
                await state["acc"].disconnect()
            except Exception:
                pass
        logger.info(f"[Transfer] Flow cancelled by user {uid}")
    batch_temp.IS_BATCH[uid] = True
    await client.send_message(chat_id=message.chat.id, text="**Cancelled successfully.**")


# ── /transfer ────────────────────────────────────────────────────────────────
@Client.on_message(filters.command(["transfer"]) & filters.private)
async def transfer_command(client: Client, message: Message):
    uid = message.from_user.id
    logger.info(f"/transfer from {message.from_user.first_name} (ID: {uid})")

    # Clear any previous transfer state
    if uid in transfer_state:
        old = transfer_state.pop(uid)
        if LOGIN_SYSTEM:
            try: await old["acc"].disconnect()
            except: pass

    if LOGIN_SYSTEM:
        session = await db.get_session(uid)
        if session is None:
            await message.reply("**You need to /login first before using /transfer.**")
            return
        api_id = int(await db.get_api_id(uid))
        api_hash = await db.get_api_hash(uid)
        try:
            acc = Client("transfer_session", session_string=session, api_hash=api_hash, api_id=api_id)
            await acc.connect()
        except Exception as e:
            logger.error(f"[Transfer] Session connect failed for {uid}: {e}")
            await message.reply("**Your session has expired. Please /logout and /login again.**")
            return
    else:
        if TechVJUser is None:
            await message.reply("**String session is not set. Cannot transfer.**")
            return
        acc = TechVJUser

    transfer_state[uid] = {"step": 1, "acc": acc}

    await message.reply(
        "📥 **Step 1/3 — SOURCE CHAT**\n\n"
        "Send the source chat link or ID to download **FROM**:\n"
        "• Public link: `https://t.me/channelname`\n"
        "• Private link: `https://t.me/c/1234567890/1`\n"
        "• Channel ID: `-1001234567890`\n"
        "• Username: `@channelname`\n\n"
        "Send /cancel to abort."
    )


# ── Callback: All Messages button in transfer step 3 ─────────────────────────
@Client.on_callback_query(filters.regex(r"^transfer_all:(\d+)$"))
async def transfer_all_callback(client: Client, callback_query):
    uid = callback_query.from_user.id
    owner_id = int(callback_query.matches[0].group(1))

    if uid != owner_id:
        await callback_query.answer("This button is not for you.", show_alert=True)
        return

    if uid not in transfer_state or transfer_state[uid].get("step") != 3:
        await callback_query.answer("Session expired. Please run /transfer again.", show_alert=True)
        return

    state = transfer_state.pop(uid)
    acc = state["acc"]
    source_chat = state["source"]
    target_chat = state["target"]

    await callback_query.answer("Starting transfer of ALL messages…")
    await callback_query.message.edit_reply_markup(reply_markup=None)

    logger.info(f"[Transfer-All] Starting (button): {source_chat} → {target_chat}")
    asyncio.create_task(run_transfer_all(client, uid, source_chat, target_chat, acc))


# ── Main private message handler (save + transfer steps) ─────────────────────
@Client.on_message(filters.text & filters.private)
async def save(client: Client, message: Message):
    uid = message.from_user.id
    text = message.text.strip()

    logger.info(f"Message from {message.from_user.first_name} (ID: {uid}): {text[:80]}")

    # ── Route to transfer state machine if user is mid-flow ──────────────────
    if uid in transfer_state:
        state = transfer_state[uid]
        step = state["step"]

        if step == 1:
            source = parse_source_chat(text)
            state["source"] = source
            state["step"] = 2
            logger.info(f"[Transfer] Step 1 done for {uid}: source={source}")
            await message.reply(
                "📤 **Step 2/3 — TARGET CHANNEL**\n\n"
                "Send the target channel/group to upload **TO**:\n"
                "• Channel ID: `-1001234567890`\n"
                "• Username: `@mychannel`\n\n"
                "⚠️ Make sure the bot is admin in the target channel!\n\n"
                "Send /cancel to abort."
            )

        elif step == 2:
            target = parse_target_chat(text)
            state["target"] = target
            state["step"] = 3
            logger.info(f"[Transfer] Step 2 done for {uid}: target={target}")
            await message.reply(
                "🔢 **Step 3/3 — MESSAGE IDs**\n\n"
                "Send the message ID(s) to transfer:\n"
                "• Single: `42`\n"
                "• Range: `100 - 120`\n"
                "• All: type `all` or press the button below\n\n"
                "Send /cancel to abort.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("📋 All Messages", callback_data=f"transfer_all:{uid}")]
                ])
            )

        elif step == 3:
            if text.strip().lower() == "all":
                acc = state["acc"]
                source_chat = state["source"]
                target_chat = state["target"]
                del transfer_state[uid]
                logger.info(f"[Transfer-All] Starting (text): {source_chat} → {target_chat}")
                asyncio.create_task(run_transfer_all(client, uid, source_chat, target_chat, acc))
            else:
                from_id, to_id = parse_message_ids(text)
                if from_id is None:
                    await message.reply(
                        "⚠️ **Invalid format.**\n\n"
                        "Send a single ID like `42`, a range like `100 - 120`, or type `all` to transfer everything."
                    )
                    return

                acc = state["acc"]
                source_chat = state["source"]
                target_chat = state["target"]

                # Remove state before running so /cancel works via IS_BATCH
                del transfer_state[uid]

                logger.info(f"[Transfer] Starting: {source_chat} → {target_chat}, msgs {from_id}-{to_id}")
                asyncio.create_task(run_transfer(client, uid, source_chat, target_chat, from_id, to_id, acc))

        return
    # ─────────────────────────────────────────────────────────────────────────

    # ── Settings state machine ────────────────────────────────────────────────
    if uid in settings_state:
        action = settings_state.pop(uid)

        if action == "waiting_brand":
            try:
                await db.set_brand_name(uid, text)
                logger.info(f"Brand name set (interactive) for {uid}: {text}")
                await message.reply(
                    f"✅ <b>Brand name saved!</b>\n\n"
                    f"🏷️ <b>Extracted By:</b> <code>{text}</code>\n\n"
                    f"All sent files will include <i>\"Extracted By {text}\"</i> in their captions.",
                    parse_mode=enums.ParseMode.HTML
                )
            except Exception as e:
                logger.error(f"Failed to save brand (interactive) for {uid}: {e}")
                await message.reply(f"❌ <b>Failed to save brand name.</b>\n\nError: <code>{e}</code>", parse_mode=enums.ParseMode.HTML)
            return

        if action == "waiting_caption":
            try:
                await db.set_custom_caption(uid, text)
                logger.info(f"Custom caption set (interactive) for {uid}: {text}")
                await message.reply(
                    f"✅ <b>Custom caption saved!</b>\n\n"
                    f"✍️ <b>Caption:</b> <code>{text}</code>\n\n"
                    f"This will be appended to all sent files.",
                    parse_mode=enums.ParseMode.HTML
                )
            except Exception as e:
                logger.error(f"Failed to save caption (interactive) for {uid}: {e}")
                await message.reply(f"❌ <b>Failed to save caption.</b>\n\nError: <code>{e}</code>", parse_mode=enums.ParseMode.HTML)
            return
    # ─────────────────────────────────────────────────────────────────────────

    # ── Original save logic ───────────────────────────────────────────────────
    if not text.startswith("/") and "https://t.me/" not in text:
        await message.reply(
            "ℹ️ <b>I only process Telegram post links.</b>\n\n"
            "Send me a link like:\n"
            "• <code>https://t.me/channelname/123</code>\n"
            "• <code>https://t.me/c/1234567890/123</code>\n\n"
            "Use /help for full instructions or /transfer to move messages between chats.",
            parse_mode=enums.ParseMode.HTML
        )
        return

    if ("https://t.me/+" in text or "https://t.me/joinchat/" in text) and LOGIN_SYSTEM == False:
        if TechVJUser is None:
            await client.send_message(message.chat.id, "String Session is not Set", reply_to_message_id=message.id)
            return
        try:
            try:
                await TechVJUser.join_chat(text)
            except Exception as e:
                await client.send_message(message.chat.id, f"Error : {e}", reply_to_message_id=message.id)
                return
            await client.send_message(message.chat.id, "Chat Joined", reply_to_message_id=message.id)
        except UserAlreadyParticipant:
            await client.send_message(message.chat.id, "Chat already Joined", reply_to_message_id=message.id)
        except InviteHashExpired:
            await client.send_message(message.chat.id, "Invalid Link", reply_to_message_id=message.id)
        return

    if "https://t.me/" in text:
        if batch_temp.IS_BATCH.get(uid) == False:
            return await message.reply_text("**One Task Is Already Processing. Wait For Complete It. If You Want To Cancel This Task Then Use - /cancel**")
        datas = text.split("/")
        temp = datas[-1].replace("?single", "").split("-")
        fromID = int(temp[0].strip())
        try:
            toID = int(temp[1].strip())
        except:
            toID = fromID

        if LOGIN_SYSTEM == True:
            user_data = await db.get_session(uid)
            if user_data is None:
                await message.reply("**For Downloading Restricted Content You Have To /login First.**")
                return
            api_id = int(await db.get_api_id(uid))
            api_hash = await db.get_api_hash(uid)
            try:
                acc = Client("saverestricted", session_string=user_data, api_hash=api_hash, api_id=api_id)
                await acc.connect()
            except:
                return await message.reply("**Your Login Session Expired. So /logout First Then Login Again By - /login**")
        else:
            if TechVJUser is None:
                await client.send_message(message.chat.id, f"**String Session is not Set**", reply_to_message_id=message.id)
                return
            acc = TechVJUser

        batch_temp.IS_BATCH[uid] = False
        msg_id_map = {}
        
        # First pass: collect all messages
        messages_data = []
        if "https://t.me/c/" in text:
            chatid = int("-100" + datas[4])
            for msgid in range(fromID, toID + 1):
                try:
                    src_msg = await acc.get_messages(chatid, msgid)
                    if src_msg and not src_msg.empty:
                        messages_data.append((msgid, src_msg))
                except: pass
        elif "https://t.me/b/" in text:
            username = datas[4]
            for msgid in range(fromID, toID + 1):
                try:
                    src_msg = await acc.get_messages(username, msgid)
                    if src_msg and not src_msg.empty:
                        messages_data.append((msgid, src_msg))
                except: pass
        else:
            username = datas[3]
            for msgid in range(fromID, toID + 1):
                try:
                    src_msg = await client.get_messages(username, msgid)
                    if src_msg and not src_msg.empty:
                        messages_data.append((msgid, src_msg))
                except: pass

        # Build map: for each msg, find who replies TO it
        replies_to_map = {}
        for msgid, src_msg in messages_data:
            if src_msg.reply_to_message_id and fromID <= src_msg.reply_to_message_id <= toID:
                target = src_msg.reply_to_message_id
                if target not in replies_to_map:
                    replies_to_map[target] = []
                replies_to_map[target].append(msgid)

        # Second pass: send in normal order, preserve original reply chain
        for msgid, src_msg in messages_data:
            if batch_temp.IS_BATCH.get(uid): break

            # Preserve original reply chain: if source 51→1, dest 51→1
            reply_to_destination_id = None
            if src_msg.reply_to_message_id and fromID <= src_msg.reply_to_message_id <= toID:
                reply_to_destination_id = msg_id_map.get(src_msg.reply_to_message_id)

            # Check if this message has answers (other messages reply to it)
            answer_msg_id = None
            if msgid in replies_to_map:
                answers = replies_to_map[msgid]
                if answers:
                    answer_msg_id = max(answers)  # Get the latest answer

            if "https://t.me/c/" in text:
                chatid = int("-100" + datas[4])
                try:
                    dest_id = await handle_private(client, acc, message, chatid, msgid, reply_to_destination_id, answer_msg_id)
                    if dest_id:
                        msg_id_map[msgid] = dest_id
                except Exception as e:
                    if ERROR_MESSAGE:
                        await client.send_message(message.chat.id, f"Error: {e}", reply_to_message_id=message.id)

            elif "https://t.me/b/" in text:
                username = datas[4]
                try:
                    dest_id = await handle_private(client, acc, message, username, msgid, reply_to_destination_id, answer_msg_id)
                    if dest_id:
                        msg_id_map[msgid] = dest_id
                except Exception as e:
                    if ERROR_MESSAGE:
                        await client.send_message(message.chat.id, f"Error: {e}", reply_to_message_id=message.id)

            else:
                try:
                    sent = await client.copy_message(message.chat.id, src_msg.chat.id, src_msg.id, reply_to_message_id=reply_to_destination_id if reply_to_destination_id else message.id)
                    msg_id_map[msgid] = sent.id
                    # Add answer button if exists
                    if answer_msg_id and msg_id_map.get(answer_msg_id):
                        try:
                            await client.edit_message_reply_markup(
                                message.chat.id, sent.id,
                                reply_markup=InlineKeyboardMarkup([
                                    [InlineKeyboardButton(f"💬 Answer ({answer_msg_id})", callback_data=f"jump_{msg_id_map[answer_msg_id]}")]
                                ])
                            )
                        except: pass
                except:
                    try:
                        dest_id = await handle_private(client, acc, message, username, msgid, reply_to_destination_id, answer_msg_id)
                        if dest_id:
                            msg_id_map[msgid] = dest_id
                    except Exception as e:
                        if ERROR_MESSAGE:
                            await client.send_message(message.chat.id, f"Error: {e}", reply_to_message_id=message.id)

            await asyncio.sleep(WAITING_TIME)

        if LOGIN_SYSTEM:
            try:
                await acc.disconnect()
            except:
                pass
        batch_temp.IS_BATCH[uid] = True


async def handle_private(client: Client, acc, message: Message, chatid, msgid: int, reply_to_destination_id: int = None, answer_msg_id: int = None):
    msg: Message = await acc.get_messages(chatid, msgid)
    if msg.empty: return None
    msg_type = get_message_type(msg)
    if not msg_type: return None
    if CHANNEL_ID:
        try:
            chat = int(CHANNEL_ID)
        except:
            chat = message.chat.id
    else:
        chat = message.chat.id
    if batch_temp.IS_BATCH.get(message.from_user.id): return None

    reply_to_id = reply_to_destination_id if reply_to_destination_id else message.id
    
    # Build inline keyboard for answer button
    reply_markup = None
    if answer_msg_id:
        reply_markup = InlineKeyboardMarkup([
            [InlineKeyboardButton(f"💬 Answer ({answer_msg_id})", callback_data=f"jump_{answer_msg_id}")]
        ])

    # ── Load per-user branding settings ──────────────────────────────────────
    uid = message.from_user.id
    user_brand   = await db.get_brand_name(uid)
    user_caption = await db.get_custom_caption(uid)
    user_thumb   = await db.get_thumbnail(uid)

    original_filename = ""
    try:
        if msg.document:   original_filename = msg.document.file_name or ""
        elif msg.video:    original_filename = msg.video.file_name or ""
        elif msg.audio:    original_filename = msg.audio.file_name or ""
    except: pass

    def strip_extracted_by(text):
        if not text:
            return text
        lines = text.split("\n")
        cleaned = [l for l in lines if "extracted by" not in l.lower()]
        return "\n".join(cleaned).strip() or None

    def build_caption(base_caption):
        clean_base = strip_extracted_by(base_caption)
        parts = [clean_base] if clean_base else []
        if user_brand:
            parts.append(f"<b>Extracted By {user_brand}</b>")
        if user_caption:
            tmpl = user_caption
            tmpl = tmpl.replace("{filename}", original_filename or "Unknown")
            tmpl = tmpl.replace("{brand}", user_brand or "")
            parts.append(tmpl)
        return "\n\n".join(parts) if parts else None
    # ─────────────────────────────────────────────────────────────────────────

    dest_id = None
    if "Text" == msg_type:
        text_out = build_caption(msg.text or "")
        try:
            sent = await client.send_message(chat, text_out or msg.text, reply_to_message_id=reply_to_id, parse_mode=enums.ParseMode.HTML)
            dest_id = sent.id
        except Exception as e:
            if ERROR_MESSAGE:
                await client.send_message(message.chat.id, f"Error: {e}", reply_to_message_id=message.id, parse_mode=enums.ParseMode.HTML)
            return dest_id

    smsg = await client.send_message(message.chat.id, '**Downloading**', reply_to_message_id=message.id)
    asyncio.create_task(downstatus(client, f'{message.id}downstatus.txt', smsg, chat))
    try:
        file = await acc.download_media(msg, progress=progress, progress_args=[message, "down"])
        os.remove(f'{message.id}downstatus.txt')
    except Exception as e:
        if ERROR_MESSAGE:
            await client.send_message(message.chat.id, f"Error: {e}", reply_to_message_id=message.id, parse_mode=enums.ParseMode.HTML)
        return await smsg.delete()
    if batch_temp.IS_BATCH.get(message.from_user.id): return
    asyncio.create_task(upstatus(client, f'{message.id}upstatus.txt', smsg, chat))

    final_caption = build_caption(msg.caption or None)
    if batch_temp.IS_BATCH.get(message.from_user.id): return

    if "Document" == msg_type:
        if user_thumb:
            ph_path = None
        else:
            try: ph_path = await acc.download_media(msg.document.thumbs[0].file_id)
            except: ph_path = None
        try:
            sent = await client.send_document(chat, file, thumb=user_thumb or ph_path, caption=final_caption, reply_to_message_id=reply_to_id, parse_mode=enums.ParseMode.HTML, progress=progress, progress_args=[message, "up"])
            dest_id = sent.id
        except Exception as e:
            if ERROR_MESSAGE:
                await client.send_message(message.chat.id, f"Error: {e}", reply_to_message_id=message.id, parse_mode=enums.ParseMode.HTML)
        if ph_path: os.remove(ph_path)

    elif "Video" == msg_type:
        if user_thumb:
            ph_path = None
        else:
            try: ph_path = await acc.download_media(msg.video.thumbs[0].file_id)
            except: ph_path = None
        try:
            sent = await client.send_video(chat, file, duration=msg.video.duration, width=msg.video.width, height=msg.video.height, thumb=user_thumb or ph_path, caption=final_caption, reply_to_message_id=reply_to_id, parse_mode=enums.ParseMode.HTML, progress=progress, progress_args=[message, "up"])
            dest_id = sent.id
        except Exception as e:
            if ERROR_MESSAGE:
                await client.send_message(message.chat.id, f"Error: {e}", reply_to_message_id=message.id, parse_mode=enums.ParseMode.HTML)
        if ph_path: os.remove(ph_path)

    elif "Animation" == msg_type:
        try:
            sent = await client.send_animation(chat, file, reply_to_message_id=reply_to_id, parse_mode=enums.ParseMode.HTML)
            dest_id = sent.id
        except Exception as e:
            if ERROR_MESSAGE:
                await client.send_message(message.chat.id, f"Error: {e}", reply_to_message_id=message.id, parse_mode=enums.ParseMode.HTML)

    elif "Sticker" == msg_type:
        try:
            sent = await client.send_sticker(chat, file, reply_to_message_id=reply_to_id)
            dest_id = sent.id
        except Exception as e:
            if ERROR_MESSAGE:
                await client.send_message(message.chat.id, f"Error: {e}", reply_to_message_id=message.id, parse_mode=enums.ParseMode.HTML)

    elif "Voice" == msg_type:
        try:
            sent = await client.send_voice(chat, file, caption=final_caption, caption_entities=msg.caption_entities, reply_to_message_id=reply_to_id, parse_mode=enums.ParseMode.HTML, progress=progress, progress_args=[message, "up"])
            dest_id = sent.id
        except Exception as e:
            if ERROR_MESSAGE:
                await client.send_message(message.chat.id, f"Error: {e}", reply_to_message_id=message.id, parse_mode=enums.ParseMode.HTML)

    elif "Audio" == msg_type:
        if user_thumb:
            ph_path = None
        else:
            try: ph_path = await acc.download_media(msg.audio.thumbs[0].file_id)
            except: ph_path = None
        try:
            sent = await client.send_audio(chat, file, thumb=user_thumb or ph_path, caption=final_caption, reply_to_message_id=reply_to_id, parse_mode=enums.ParseMode.HTML, progress=progress, progress_args=[message, "up"])
            dest_id = sent.id
        except Exception as e:
            if ERROR_MESSAGE:
                await client.send_message(message.chat.id, f"Error: {e}", reply_to_message_id=message.id, parse_mode=enums.ParseMode.HTML)
        if ph_path: os.remove(ph_path)

    elif "Photo" == msg_type:
        try:
            sent = await client.send_photo(chat, file, caption=final_caption, reply_to_message_id=reply_to_id, parse_mode=enums.ParseMode.HTML)
            dest_id = sent.id
        except Exception as e:
            if ERROR_MESSAGE:
                await client.send_message(message.chat.id, f"Error: {e}", reply_to_message_id=message.id, parse_mode=enums.ParseMode.HTML)

    if os.path.exists(f'{message.id}upstatus.txt'):
        os.remove(f'{message.id}upstatus.txt')
        os.remove(file)
    await client.delete_messages(message.chat.id, [smsg.id])
    return dest_id


def get_message_type(msg: pyrogram.types.messages_and_media.message.Message):
    try:
        msg.document.file_id
        return "Document"
    except: pass
    try:
        msg.video.file_id
        return "Video"
    except: pass
    try:
        msg.animation.file_id
        return "Animation"
    except: pass
    try:
        msg.sticker.file_id
        return "Sticker"
    except: pass
    try:
        msg.voice.file_id
        return "Voice"
    except: pass
    try:
        msg.audio.file_id
        return "Audio"
    except: pass
    try:
        msg.photo.file_id
        return "Photo"
    except: pass
    try:
        msg.text
        return "Text"
    except: pass


# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01
