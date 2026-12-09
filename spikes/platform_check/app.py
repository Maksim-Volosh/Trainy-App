"""Этап 0: проверка возможностей Telegram Mini App на телефоне владельца.

Одноразовый прототип, не основа приложения. Проверяет тему, вибрацию, кнопку «Назад»,
поведение при сворачивании и таймер отдыха через сообщение бота.
Запуск и результаты: docs/progress.md, этап 0.
"""

import asyncio
import hashlib
import hmac
import json
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import parse_qsl

from aiogram import Bot, Dispatcher
from aiogram.filters import CommandStart
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MenuButtonWebApp,
    Message,
    WebAppInfo,
)
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
LOG_FILE = HERE / "events.log"


def load_env() -> dict[str, str]:
    env = {}
    for line in (ROOT / ".env").read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            key, value = line.split("=", 1)
            env[key.strip()] = value.strip()
    env.update({k: v for k, v in os.environ.items() if k in ("BOT_TOKEN", "WEBAPP_URL")})
    return env


ENV = load_env()
BOT_TOKEN = ENV["BOT_TOKEN"]
WEBAPP_URL = ENV.get("WEBAPP_URL", "")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("spike")

bot = Bot(BOT_TOKEN)
dp = Dispatcher()
pending: dict[int, asyncio.Task] = {}
sent_messages: dict[int, int] = {}


def write_event(user_id: int | None, kind: str, data: dict) -> None:
    record = {"t": round(time.time(), 3), "user": user_id, "kind": kind, **data}
    with LOG_FILE.open("a") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def check_init_data(init_data: str) -> dict:
    """Проверка подписи initData по документации Telegram Mini Apps."""
    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = pairs.pop("hash", "")
    check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
    expected = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
    if not received_hash or not hmac.compare_digest(expected, received_hash):
        raise HTTPException(status_code=401, detail="bad initData")
    if time.time() - int(pairs.get("auth_date", "0")) > 24 * 3600:
        raise HTTPException(status_code=401, detail="initData expired")
    return json.loads(pairs.get("user", "{}"))


@dp.message(CommandStart())
async def on_start(message: Message) -> None:
    write_event(message.from_user.id, "bot_start", {"username": message.from_user.username})
    log.info("Telegram ID владельца: %s", message.from_user.id)
    if not WEBAPP_URL:
        await message.answer("Адрес приложения ещё не настроен.")
        return
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="Открыть проверку", web_app=WebAppInfo(url=WEBAPP_URL))]]
    )
    await message.answer(
        f"Trainy — проверка платформы.\nТвой Telegram ID: {message.from_user.id}",
        reply_markup=keyboard,
    )


async def delete_later(chat_id: int, message_id: int, delay: float) -> None:
    await asyncio.sleep(delay)
    try:
        await bot.delete_message(chat_id, message_id)
    except Exception as exc:  # сообщение могли уже удалить
        log.info("delete skipped: %s", exc)


async def rest_timer(user_id: int, seconds: int, label: str) -> None:
    await asyncio.sleep(seconds)
    msg = await bot.send_message(user_id, f"⏱ Отдых закончен — {label}")
    sent_messages[user_id] = msg.message_id
    write_event(user_id, "bot_timer_sent", {"label": label})
    asyncio.create_task(delete_later(user_id, msg.message_id, 600))


@asynccontextmanager
async def lifespan(_: FastAPI):
    if WEBAPP_URL:
        await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="Trainy", web_app=WebAppInfo(url=WEBAPP_URL)))
    polling = asyncio.create_task(dp.start_polling(bot, handle_signals=False))
    log.info("WEBAPP_URL=%s", WEBAPP_URL or "(не задан)")
    yield
    polling.cancel()
    await bot.session.close()


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(HERE / "index.html", headers={"Cache-Control": "no-store"})


@app.post("/api/timer")
async def start_timer(request: Request) -> dict:
    body = await request.json()
    user = check_init_data(request.headers.get("X-Init-Data", ""))
    user_id = user["id"]
    seconds = max(5, min(int(body.get("seconds", 30)), 600))
    if old := pending.pop(user_id, None):
        old.cancel()
    pending[user_id] = asyncio.create_task(rest_timer(user_id, seconds, body.get("label", "тест")))
    ends_at = time.time() + seconds
    write_event(user_id, "timer_start", {"seconds": seconds})
    return {"ends_at": ends_at, "server_now": time.time()}


@app.post("/api/back")
async def user_back(request: Request) -> dict:
    """Пользователь вернулся в приложение: убираем сообщение таймера из чата."""
    user = check_init_data(request.headers.get("X-Init-Data", ""))
    message_id = sent_messages.pop(user["id"], None)
    if message_id:
        asyncio.create_task(delete_later(user["id"], message_id, 0))
    return {"deleted": bool(message_id)}


@app.post("/api/event")
async def client_event(request: Request) -> dict:
    body = await request.json()
    user = check_init_data(request.headers.get("X-Init-Data", ""))
    write_event(user.get("id"), "client_" + str(body.get("kind", "unknown")), body.get("data", {}))
    return {"ok": True}
