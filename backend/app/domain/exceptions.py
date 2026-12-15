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


class ExerciseInUseError(Exception):
    message = "The exercise is used in your history or programs."

    def __init__(self) -> None:
        super().__init__(self.message)


class InvalidImportFileError(Exception):
    message = "This is not a FitNotes export."

    def __init__(self) -> None:
        super().__init__(self.message)


class ImportNotFoundError(Exception):
    message = "Import not found."

    def __init__(self) -> None:
        super().__init__(self.message)


class IncompleteMappingError(Exception):
    message = "Every exercise of the file needs a choice."

    def __init__(self) -> None:
        super().__init__(self.message)


class ProgramNotFoundError(Exception):
    message = "Program not found."

    def __init__(self) -> None:
        super().__init__(self.message)


class ProgramTooLongError(Exception):
    message = "A day of the program is longer than the time there is."

    def __init__(self) -> None:
        super().__init__(self.message)


class WorkoutNotFoundError(Exception):
    message = "Workout not found."

    def __init__(self) -> None:
        super().__init__(self.message)


class AccessDeniedError(Exception):
    message = "This Telegram account has no access yet."

    def __init__(self) -> None:
        super().__init__(self.message)


class LimitNotFoundError(Exception):
    message = "Limit not found."

    def __init__(self) -> None:
        super().__init__(self.message)


class FeedbackTooLongError(Exception):
    message = "The message is too long."

    def __init__(self) -> None:
        super().__init__(self.message)


class EmptyFeedbackError(Exception):
    message = "The message is empty."

    def __init__(self) -> None:
        super().__init__(self.message)


class BodyWeightNotFoundError(Exception):
    message = "The weighing was not found."

    def __init__(self) -> None:
        super().__init__(self.message)


class ConsentNotCompleteError(Exception):
    message = "Every item must be agreed to, for the current version of the documents."

    def __init__(self) -> None:
        super().__init__(self.message)
