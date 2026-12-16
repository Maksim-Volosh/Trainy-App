"""What the user agrees to when they enter, and which version of the documents it was."""

# Change when the terms, the privacy policy or the list below change: everybody is asked again.
CONSENT_VERSION = "2026-12-16.2"

# Each item is a separate answer; the app does not open until all of them are given.
CONSENT_ITEMS = ("terms", "privacy", "health", "age")


def consent_required(accepted_version: str | None) -> bool:
    return accepted_version != CONSENT_VERSION
