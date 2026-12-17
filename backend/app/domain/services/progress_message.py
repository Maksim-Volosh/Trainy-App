from app.domain.services.bot_texts import (
    PROGRESS_LINE,
    PROGRESS_NEW,
    PROGRESS_STATUS,
    PROGRESS_TITLE,
    pick,
)

# More lines than this do not read as a message.
_MOST = 8


def progress_message(changes: list[tuple[str, str, str]], language: str) -> str | None:
    """`changes` are (name, before, after) with the values of the status; None when empty."""
    if not changes:
        return None
    words = pick(PROGRESS_STATUS, language)
    lines = []
    for name, before, after in changes[:_MOST]:
        if before == "low_data":
            lines.append(pick(PROGRESS_NEW, language).format(name=name, after=words[after]))
        else:
            lines.append(
                pick(PROGRESS_LINE, language).format(
                    name=name, before=words[before], after=words[after]
                )
            )
    return "\n".join([pick(PROGRESS_TITLE, language), *(f"• {line}" for line in lines)])
