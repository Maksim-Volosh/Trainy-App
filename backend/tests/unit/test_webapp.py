from unittest.mock import AsyncMock

from app.infrastructure.bot.webapp import WebAppAddress, follow_tunnel


async def hostname(value: str) -> str:
    return value


async def test_the_menu_follows_a_new_tunnel_address_only_once() -> None:
    address, bot = WebAppAddress(), AsyncMock()
    await follow_tunnel(address, bot, lambda: hostname(""))
    assert address.keyboard() is None
    await follow_tunnel(address, bot, lambda: hostname("one.trycloudflare.com"))
    await follow_tunnel(address, bot, lambda: hostname("one.trycloudflare.com"))
    assert address.url == "https://one.trycloudflare.com"
    assert bot.set_chat_menu_button.await_count == 1


async def test_a_failed_update_is_tried_again() -> None:
    address, bot = WebAppAddress(), AsyncMock()
    bot.set_chat_menu_button.side_effect = [RuntimeError("no network"), None]
    await follow_tunnel(address, bot, lambda: hostname("two.trycloudflare.com"))
    assert address.url == ""
    await follow_tunnel(address, bot, lambda: hostname("two.trycloudflare.com"))
    assert address.url == "https://two.trycloudflare.com"
