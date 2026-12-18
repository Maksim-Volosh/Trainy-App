"""The public address of the app: fixed in the settings, or taken from the tunnel.

A free tunnel gets a new address on every start, so the bot reads it from the tunnel
and points its menu button there.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable

import aiohttp
from aiogram import Bot
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, MenuButtonWebApp, WebAppInfo

from app.domain.services.bot_texts import OPEN_BUTTON, pick

_logger = logging.getLogger(__name__)
_PAUSE_SECONDS = 20
MENU_BUTTON = "Trainy"


class WebAppAddress:
    def __init__(self, url: str = "") -> None:
        self.url = url

    def keyboard(self, language: str = "ru") -> InlineKeyboardMarkup | None:
        if not self.url:
            return None
        # The app skips its own question about the language when the bot has asked already.
        separator = "&" if "?" in self.url else "?"
        url = f"{self.url}{separator}lang={language}"
        button = InlineKeyboardButton(text=pick(OPEN_BUTTON, language), web_app=WebAppInfo(url=url))
        return InlineKeyboardMarkup(inline_keyboard=[[button]])

    async def show_in_menu(self, bot: Bot) -> None:
        if self.url:
            web_app = WebAppInfo(url=self.url)
            await bot.set_chat_menu_button(
                menu_button=MenuButtonWebApp(text=MENU_BUTTON, web_app=web_app)
            )


async def read_tunnel_hostname(metrics_url: str) -> str:
    """cloudflared answers with {"hostname": "..."}; empty until the tunnel is up."""
    timeout = aiohttp.ClientTimeout(total=5)
    async with aiohttp.ClientSession(timeout=timeout) as session, session.get(metrics_url) as reply:
        return str((await reply.json(content_type=None)).get("hostname", ""))


async def follow_tunnel(
    address: WebAppAddress, bot: Bot, read_hostname: Callable[[], Awaitable[str]]
) -> None:
    """Point the menu button at the tunnel if its address changed."""
    try:
        hostname = await read_hostname()
        url = f"https://{hostname}" if hostname else ""
        if not url or url == address.url:
            return
        previous, address.url = address.url, url
        try:
            await address.show_in_menu(bot)
        except Exception:
            address.url = previous  # try again on the next pass
            raise
        _logger.info("The app address changed")
    except Exception as error:
        _logger.warning("Could not follow the tunnel yet: %s", error)


async def run_tunnel_watcher(address: WebAppAddress, bot: Bot, metrics_url: str) -> None:
    while True:
        await follow_tunnel(address, bot, lambda: read_tunnel_hostname(metrics_url))
        await asyncio.sleep(_PAUSE_SECONDS)
