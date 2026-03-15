import os
import sys

TOKEN = os.environ.get("TELEGRAM_TOKEN", "8567578486:AAFVxpzrIDXIGf8K5eD7x5uGbyDM9Fnd00c")
DATA_FILE = "bot/data.json"
KEEP_ALIVE_PORT = 5000

import asyncio
import logging
import random

from telegram import Update
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    filters, ContextTypes
)
from telegram.constants import ParseMode

import storage
import forum
import crypto
import video
import ai

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)


def bot_name_for(chat_id) -> str:
    data = storage.load(DATA_FILE)
    return storage.get_bot_name(data, chat_id)


async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    data = storage.load(DATA_FILE)
    chat = storage.get_chat(data, chat_id)
    chat["active"] = True
    storage.save(data, DATA_FILE)
    name = storage.get_bot_name(data, chat_id)
    await update.message.reply_text(
        f"✅ <b>Чат подключён к уведомлениям!</b>\n\n"
        f"Теперь ты будешь получать уведомления о новых жалобах на форуме.\n\n"
        f"Используй /help для просмотра всех команд.\n\n"
        f"Привет, я <b>{name}</b> — пиши мне что угодно, я всегда здесь 👋",
        parse_mode=ParseMode.HTML
    )


async def cmd_stop(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    data = storage.load(DATA_FILE)
    chat = storage.get_chat(data, chat_id)
    chat["active"] = False
    storage.save(data, DATA_FILE)
    await update.message.reply_text("🔴 Уведомления отключены. Напиши /start чтобы включить снова.")


async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    name = bot_name_for(update.effective_chat.id)
    text = (
        f"📋 <b>Доступные команды:</b>\n\n"
        "🔌 <b>Подключение:</b>\n"
        "/start — подключить этот чат/группу\n"
        "/stop — отключить уведомления\n\n"
        "🔍 <b>Наблюдение за игроками:</b>\n"
        "/watch &lt;ник&gt; — следить в обе стороны\n"
        "/watchauthor &lt;ник&gt; — если он пишет жалобу\n"
        "/watchtarget &lt;ник&gt; — если жалуются на него\n"
        "/unwatch &lt;ник&gt; — удалить из списка\n"
        "/mute &lt;ник&gt; — отключить уведомления по игроку\n"
        "/unmute &lt;ник&gt; — включить уведомления по игроку\n"
        "/list — список наблюдения\n\n"
        "🎯 <b>Режим фокуса:</b>\n"
        "/focus — переключить режим фокуса\n"
        "  🟢 Включён — только наблюдаемые\n"
        "  🔴 Выключен — все жалобы\n\n"
        "💰 <b>Крипта:</b>\n"
        "/crypto — текущие курсы\n"
        "/convert 1 BTC USD — конвертер\n\n"
        f"🤖 <b>ИИ {name}:</b>\n"
        "/reset — сбросить историю разговора\n\n"
        "✏️ <b>Имя бота:</b>\n"
        "/setname &lt;пароль&gt; &lt;имя&gt; — сменить имя бота\n"
        "/setpassword &lt;старый&gt; &lt;новый&gt; — сменить пароль\n"
        "/myname — узнать текущее имя\n\n"
        "📹 <b>Видео:</b>\n"
        "Просто кинь ссылку YouTube/Instagram!\n\n"
        "💬 <b>В группах:</b>\n"
        f"Упомяни @бот или ответь на сообщение {name} чтобы поговорить\n\n"
        "/help — это сообщение"
    )
    await update.message.reply_text(text, parse_mode=ParseMode.HTML)


async def cmd_setname(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if len(ctx.args) < 2:
        await update.message.reply_text(
            "✏️ Использование: /setname &lt;пароль&gt; &lt;новое_имя&gt;\n\n"
            "Пример: /setname maks2024 Алекс",
            parse_mode=ParseMode.HTML
        )
        return
    password = ctx.args[0]
    new_name = " ".join(ctx.args[1:]).strip()
    data = storage.load(DATA_FILE)
    correct_pass = data.get("bot_name_password", "maks2024")
    if password != correct_pass:
        await update.message.reply_text("❌ Неверный пароль.")
        return
    chat = storage.get_chat(data, update.effective_chat.id)
    chat["bot_name"] = new_name
    storage.save(data, DATA_FILE)
    await update.message.reply_text(
        f"✅ Имя бота изменено на <b>{new_name}</b> для этого чата!",
        parse_mode=ParseMode.HTML
    )


async def cmd_setpassword(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if len(ctx.args) < 2:
        await update.message.reply_text(
            "🔑 Использование: /setpassword &lt;текущий_пароль&gt; &lt;новый_пароль&gt;",
            parse_mode=ParseMode.HTML
        )
        return
    old_pass = ctx.args[0]
    new_pass = ctx.args[1]
    data = storage.load(DATA_FILE)
    correct_pass = data.get("bot_name_password", "maks2024")
    if old_pass != correct_pass:
        await update.message.reply_text("❌ Неверный пароль.")
        return
    data["bot_name_password"] = new_pass
    storage.save(data, DATA_FILE)
    await update.message.reply_text("✅ Пароль успешно обновлён!")


async def cmd_myname(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    data = storage.load(DATA_FILE)
    chat_name = storage.get_chat(data, update.effective_chat.id).get("bot_name", "")
    global_name = data.get("bot_name", "МАКС")
    current = chat_name or global_name
    if chat_name:
        await update.message.reply_text(
            f"Меня зовут <b>{current}</b> в этом чате 😊\n"
            f"(Глобальное имя: <b>{global_name}</b>)",
            parse_mode=ParseMode.HTML
        )
    else:
        await update.message.reply_text(
            f"Меня зовут <b>{current}</b> 😊\n"
            f"(Используется глобальное имя)",
            parse_mode=ParseMode.HTML
        )


async def cmd_watch(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text("Использование: /watch <ник>")
        return
    nick = " ".join(ctx.args).strip()
    data = storage.load(DATA_FILE)
    chat = storage.get_chat(data, update.effective_chat.id)
    chat["watch"][nick] = "both"
    storage.save(data, DATA_FILE)
    await update.message.reply_text(f"👁 Слежу за <b>{nick}</b> в обе стороны.", parse_mode=ParseMode.HTML)


async def cmd_watchauthor(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text("Использование: /watchauthor <ник>")
        return
    nick = " ".join(ctx.args).strip()
    data = storage.load(DATA_FILE)
    chat = storage.get_chat(data, update.effective_chat.id)
    chat["watch"][nick] = "author"
    storage.save(data, DATA_FILE)
    await update.message.reply_text(
        f"👁 Слежу за <b>{nick}</b> только если он пишет жалобу.",
        parse_mode=ParseMode.HTML
    )


async def cmd_watchtarget(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text("Использование: /watchtarget <ник>")
        return
    nick = " ".join(ctx.args).strip()
    data = storage.load(DATA_FILE)
    chat = storage.get_chat(data, update.effective_chat.id)
    chat["watch"][nick] = "target"
    storage.save(data, DATA_FILE)
    await update.message.reply_text(
        f"👁 Слежу за <b>{nick}</b> только если жалуются на него.",
        parse_mode=ParseMode.HTML
    )


async def cmd_unwatch(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text("Использование: /unwatch <ник>")
        return
    nick = " ".join(ctx.args).strip()
    data = storage.load(DATA_FILE)
    chat = storage.get_chat(data, update.effective_chat.id)
    removed = chat["watch"].pop(nick, None)
    storage.save(data, DATA_FILE)
    if removed:
        await update.message.reply_text(f"🗑 <b>{nick}</b> удалён из списка наблюдения.", parse_mode=ParseMode.HTML)
    else:
        await update.message.reply_text(f"❌ <b>{nick}</b> не был в списке наблюдения.", parse_mode=ParseMode.HTML)


async def cmd_mute(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text("Использование: /mute <ник>")
        return
    nick = " ".join(ctx.args).strip()
    data = storage.load(DATA_FILE)
    chat = storage.get_chat(data, update.effective_chat.id)
    if nick not in chat["muted"]:
        chat["muted"].append(nick)
    storage.save(data, DATA_FILE)
    await update.message.reply_text(f"🔕 Уведомления по <b>{nick}</b> отключены.", parse_mode=ParseMode.HTML)


async def cmd_unmute(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text("Использование: /unmute <ник>")
        return
    nick = " ".join(ctx.args).strip()
    data = storage.load(DATA_FILE)
    chat = storage.get_chat(data, update.effective_chat.id)
    if nick in chat["muted"]:
        chat["muted"].remove(nick)
    storage.save(data, DATA_FILE)
    await update.message.reply_text(f"🔔 Уведомления по <b>{nick}</b> включены.", parse_mode=ParseMode.HTML)


async def cmd_list(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    data = storage.load(DATA_FILE)
    chat = storage.get_chat(data, update.effective_chat.id)
    watch = chat.get("watch", {})
    muted = chat.get("muted", [])
    focus = chat.get("focus", False)

    if not watch:
        await update.message.reply_text(
            "📋 Список наблюдения пуст.\n\nИспользуй /watch <ник> чтобы добавить игрока."
        )
        return

    lines = [f"👁 <b>Список наблюдения</b> (фокус: {'🟢 вкл' if focus else '🔴 выкл'}):\n"]
    mode_map = {"both": "обе стороны", "author": "только автор", "target": "только цель"}
    for nick, mode in watch.items():
        muted_str = " 🔕" if nick in muted else ""
        lines.append(f"• <b>{nick}</b> — {mode_map.get(mode, mode)}{muted_str}")

    await update.message.reply_text("\n".join(lines), parse_mode=ParseMode.HTML)


async def cmd_focus(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    data = storage.load(DATA_FILE)
    chat = storage.get_chat(data, update.effective_chat.id)
    chat["focus"] = not chat.get("focus", False)
    storage.save(data, DATA_FILE)
    state = "🟢 ВКЛЮЧЁН" if chat["focus"] else "🔴 ВЫКЛЮЧЕН"
    await update.message.reply_text(
        f"🎯 Режим фокуса: <b>{state}</b>\n"
        f"{'Только наблюдаемые игроки' if chat['focus'] else 'Все жалобы'}",
        parse_mode=ParseMode.HTML
    )


async def cmd_crypto(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("⏳ Загружаю курсы...")
    result = crypto.get_top_prices()
    await update.message.reply_text(result, parse_mode=ParseMode.HTML)


async def cmd_convert(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    args = ctx.args
    if len(args) < 3:
        await update.message.reply_text(
            "💱 <b>Конвертер крипты</b>\n\n"
            "Использование: /convert <сумма> <откуда> <куда>\n\n"
            "Примеры:\n"
            "/convert 1 BTC USD\n"
            "/convert 100 USD ETH\n"
            "/convert 0.5 ETH BNB",
            parse_mode=ParseMode.HTML
        )
        return
    try:
        amount = float(args[0].replace(",", "."))
        from_sym = args[1]
        to_sym = args[2]
        await update.message.reply_text("⏳ Конвертирую...")
        result = crypto.convert(amount, from_sym, to_sym)
        await update.message.reply_text(result)
    except ValueError:
        await update.message.reply_text("❌ Неверный формат суммы. Пример: /convert 1 BTC USD")


async def cmd_reset(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    ai.clear_history(update.effective_chat.id)
    await update.message.reply_text("🔄 История разговора сброшена. Начинаем с чистого листа! 👋")


async def handle_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    chat_id = update.effective_chat.id
    chat_type = update.effective_chat.type
    user = update.effective_user
    username = user.username or user.first_name or ""
    text = update.message.text.strip()

    is_group = chat_type in ("group", "supergroup")
    if is_group:
        bot_username = ctx.bot.username
        replied_to_bot = (
            update.message.reply_to_message is not None
            and update.message.reply_to_message.from_user is not None
            and update.message.reply_to_message.from_user.id == ctx.bot.id
        )
        mentioned = (f"@{bot_username}" in text) if bot_username else False
        if not replied_to_bot and not mentioned:
            return
        if bot_username:
            text = text.replace(f"@{bot_username}", "").strip()

    data = storage.load(DATA_FILE)
    name = storage.get_bot_name(data, chat_id)

    url = video.extract_url(text)
    if url:
        msg = await update.message.reply_text("⏳ Скачиваю видео... подожди немного")
        try:
            fpath, title_or_err = await asyncio.get_event_loop().run_in_executor(
                None, video.download_video, url
            )
            if fpath and os.path.exists(fpath):
                await msg.delete()
                with open(fpath, "rb") as f:
                    await update.message.reply_video(
                        video=f,
                        caption=f"📹 {title_or_err or 'Видео'}",
                        supports_streaming=True
                    )
                import shutil
                shutil.rmtree(os.path.dirname(fpath), ignore_errors=True)
            else:
                await msg.edit_text(f"❌ {title_or_err or 'Не удалось скачать видео.'}")
        except Exception as e:
            logger.error(f"Video error: {e}")
            await msg.edit_text("❌ Ошибка при скачивании видео.")
        return

    try:
        reply = await asyncio.get_event_loop().run_in_executor(
            None, ai.get_response, chat_id, text, username, name
        )
        await update.message.reply_text(reply)
    except Exception as e:
        logger.error(f"AI error: {e}")
        await update.message.reply_text("Хм, что-то пошло не так... попробуй ещё раз 🤷")


async def forum_monitor_task(app: Application):
    while True:
        try:
            data = storage.load(DATA_FILE)
            new_threads = forum.get_all_new_threads(data["seen_threads"])

            for thread in new_threads:
                storage.add_seen(data, thread["id"])
                if thread.get("_skip_notify"):
                    continue
                message = forum.format_thread_message(thread)

                for cid, chat_cfg in data["chats"].items():
                    if not chat_cfg.get("active"):
                        continue
                    if forum.should_notify(thread, chat_cfg):
                        try:
                            await app.bot.send_message(
                                chat_id=int(cid),
                                text=message,
                                parse_mode=ParseMode.HTML,
                                disable_web_page_preview=True
                            )
                        except Exception as e:
                            logger.warning(f"Failed to notify chat {cid}: {e}")

            storage.save(data, DATA_FILE)
        except Exception as e:
            logger.error(f"Forum monitor error: {e}")

        await asyncio.sleep(60)


async def random_greeting_task(app: Application):
    while True:
        wait_hours = random.uniform(4, 12)
        await asyncio.sleep(wait_hours * 3600)
        try:
            data = storage.load(DATA_FILE)
            for cid, chat_cfg in data["chats"].items():
                if chat_cfg.get("active"):
                    try:
                        name = storage.get_bot_name(data, int(cid))
                        greeting = ai.get_greeting(name)
                        await app.bot.send_message(chat_id=int(cid), text=greeting)
                    except Exception:
                        pass
        except Exception as e:
            logger.error(f"Greeting task error: {e}")


async def post_init(app: Application):
    asyncio.create_task(forum_monitor_task(app))
    asyncio.create_task(random_greeting_task(app))


def main():
    from keep_alive import start_keep_alive
    start_keep_alive(KEEP_ALIVE_PORT)

    app = (
        Application.builder()
        .token(TOKEN)
        .post_init(post_init)
        .build()
    )

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("stop", cmd_stop))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("watch", cmd_watch))
    app.add_handler(CommandHandler("watchauthor", cmd_watchauthor))
    app.add_handler(CommandHandler("watchtarget", cmd_watchtarget))
    app.add_handler(CommandHandler("unwatch", cmd_unwatch))
    app.add_handler(CommandHandler("mute", cmd_mute))
    app.add_handler(CommandHandler("unmute", cmd_unmute))
    app.add_handler(CommandHandler("list", cmd_list))
    app.add_handler(CommandHandler("focus", cmd_focus))
    app.add_handler(CommandHandler("crypto", cmd_crypto))
    app.add_handler(CommandHandler("convert", cmd_convert))
    app.add_handler(CommandHandler("reset", cmd_reset))
    app.add_handler(CommandHandler("setname", cmd_setname))
    app.add_handler(CommandHandler("setpassword", cmd_setpassword))
    app.add_handler(CommandHandler("myname", cmd_myname))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info(f"МАКС бот запускается (порт {KEEP_ALIVE_PORT})...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
