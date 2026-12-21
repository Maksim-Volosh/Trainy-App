from app.domain.services.bot_texts import GREETING
from app.infrastructure.bot.handlers import WELCOME_PICTURE

# Telegram cuts a caption of a photo at this length.
CAPTION_LIMIT = 1024


def test_the_welcome_caption_fits_a_photo_and_the_picture_ships_with_the_bot() -> None:
    assert all(len(text) <= CAPTION_LIMIT for text in GREETING.values())
    assert WELCOME_PICTURE.read_bytes().startswith(b"\x89PNG")


def test_profile_texts_fit_the_limits_of_telegram() -> None:
    from app.domain.services.bot_texts import BOT_DESCRIPTION, BOT_SHORT_DESCRIPTION

    assert all(len(text) <= 512 for text in BOT_DESCRIPTION.values())
    assert all(len(text) <= 120 for text in BOT_SHORT_DESCRIPTION.values())
