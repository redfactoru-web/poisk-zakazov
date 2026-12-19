import asyncio
import html

from aiogram import Bot, Dispatcher, F, types
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.filters import Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from config import (
    BROTHER_TG_ID,
    CHECK_INTERVAL_SEC,
    DB_PATH,
    GROUP_CHAT_ID,
    MY_TG_ID,
    PROXY_URL,
    TELEGRAM_TOKEN,
)
from parsers import collect_all_leads
from store import LeadStore

STATUS_LABELS = {
    "new": "🆕 Новый",
    "me": "✅ Взял я",
    "brother": "🤝 Взял брат",
    "skip": "⏭ Пропуск",
}


def build_keyboard(lead_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Взял я", callback_data=f"lead:{lead_id}:me"),
                InlineKeyboardButton(text="Взял брат", callback_data=f"lead:{lead_id}:brother"),
                InlineKeyboardButton(text="Пропуск", callback_data=f"lead:{lead_id}:skip"),
            ]
        ]
    )


def format_lead(lead: dict, status: str = "new") -> str:
    label = STATUS_LABELS.get(status, status)
    title = html.escape(lead["title"])
    source = html.escape(lead["source"])
    link = html.escape(lead["link"])
    desc = html.escape((lead.get("description") or "")[:500])
    body = f"\n\n{desc}" if desc else ""
    return f"<b>{label}</b>\n<b>{title}</b>\nИсточник: {source}{body}\n{link}"


def target_chats() -> list[str]:
    chats = [GROUP_CHAT_ID, MY_TG_ID, BROTHER_TG_ID]
    return list(dict.fromkeys(c for c in chats if c))


async def scanner_loop(bot: Bot, store: LeadStore) -> None:
    while True:
        try:
            leads = await collect_all_leads()
            chats = target_chats()
            for lead in leads:
                lead_id = store.add_lead(
                    lead["link"], lead["source"], lead["title"], lead["description"]
                )
                if lead_id is None:
                    continue
                text = format_lead(lead, "new")
                kb = build_keyboard(lead_id)
                for chat_id in chats:
                    try:
                        msg = await bot.send_message(
                            chat_id=chat_id,
                            text=text,
                            parse_mode="HTML",
                            reply_markup=kb,
                            disable_web_page_preview=True,
                        )
                        store.save_message(lead_id, chat_id, msg.message_id)
                    except Exception as exc:
                        print(f"Ошибка отправки в {chat_id}: {exc}")
        except Exception as exc:
            print(f"Ошибка цикла поиска: {exc}")
        await asyncio.sleep(CHECK_INTERVAL_SEC)


async def main() -> None:
    if not TELEGRAM_TOKEN:
        raise RuntimeError("Заполни TELEGRAM_TOKEN в файле .env")

    session = AiohttpSession(proxy=PROXY_URL) if PROXY_URL else AiohttpSession()
    bot = Bot(token=TELEGRAM_TOKEN, session=session)
    dp = Dispatcher()
    store = LeadStore(DB_PATH)

    @dp.message(Command("id"))
    async def cmd_id(message: types.Message) -> None:
        info = f"chat_id={message.chat.id} | user_id={message.from_user.id}"
        print(info, flush=True)
        await message.answer(f"<code>{info}</code>", parse_mode="HTML")

    @dp.callback_query(F.data.startswith("lead:"))
    async def on_lead_action(call: types.CallbackQuery) -> None:
        _, raw_id, action = call.data.split(":", 2)
        lead_id = int(raw_id)
        clicker = str(call.from_user.id)

        if action in ("me", "brother"):
            if clicker == MY_TG_ID:
                status = "me"
            elif clicker == BROTHER_TG_ID:
                status = "brother"
            else:
                status = action
        else:
            status = "skip"

        lead = store.set_status(lead_id, status)
        if not lead:
            await call.answer("Заказ не найден")
            return

        new_text = format_lead(lead, status)
        kb = build_keyboard(lead_id)
        for chat_id, msg_id in store.get_messages(lead_id):
            try:
                await bot.edit_message_text(
                    chat_id=chat_id,
                    message_id=msg_id,
                    text=new_text,
                    parse_mode="HTML",
                    reply_markup=kb,
                    disable_web_page_preview=True,
                )
            except Exception:
                pass
        await call.answer(STATUS_LABELS.get(status, "Обновлено"))

    task = asyncio.create_task(scanner_loop(bot, store))
    try:
        await dp.start_polling(bot)
    finally:
        task.cancel()
        store.close()


if __name__ == "__main__":
    asyncio.run(main())
