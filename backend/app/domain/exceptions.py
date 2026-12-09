class InvalidInitDataError(Exception):
    message = "Telegram init data is missing, invalid or expired."

    def __init__(self) -> None:
        super().__init__(self.message)


class AccessDeniedError(Exception):
    message = "This Telegram account has no access yet."

    def __init__(self) -> None:
        super().__init__(self.message)
