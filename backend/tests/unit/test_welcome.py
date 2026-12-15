from app.infrastructure.bot.handlers import GREETING, WELCOME_PICTURE

# Telegram cuts a caption of a photo at this length.
CAPTION_LIMIT = 1024


def test_the_welcome_caption_fits_a_photo_and_the_picture_ships_with_the_bot() -> None:
    assert len(GREETING) <= CAPTION_LIMIT
    assert WELCOME_PICTURE.read_bytes().startswith(b"\x89PNG")
