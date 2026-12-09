class InvalidInitDataError(Exception):
    message = "Telegram init data is missing, invalid or expired."

    def __init__(self) -> None:
        super().__init__(self.message)


class ExerciseNotFoundError(Exception):
    message = "Exercise not found."

    def __init__(self) -> None:
        super().__init__(self.message)


class DuplicateExerciseNameError(Exception):
    message = "You already have an exercise with this name."

    def __init__(self) -> None:
        super().__init__(self.message)


class AccessDeniedError(Exception):
    message = "This Telegram account has no access yet."

    def __init__(self) -> None:
        super().__init__(self.message)
