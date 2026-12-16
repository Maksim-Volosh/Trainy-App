"""The words of the bot in the language of the user's interface (Russian or English)."""

REST_OVER = {"ru": "Отдых закончен, можешь продолжать", "en": "Rest is over, you can continue"}
OPEN_BUTTON = {"ru": "Открыть Trainy", "en": "Open Trainy"}
REMINDER_DAY = {
    "ru": "Сегодня по плану «{name}». "
    "Если сегодня не получится, ничего страшного: просто пропусти.",
    "en": 'Today the plan says "{name}". If today does not work out, no problem: just skip it.',
}
REMINDER_AWAY = {
    "ru": "Давно не тренировался. Если есть силы, сегодня хороший день. Если нет, пропусти.",
    "en": "You have not trained for a while. If you have the energy, today is a good day. "
    "If not, skip it.",
}
INACTIVE_WARNING = {
    "ru": "Ты давно не заходил в Trainy. Через {days} дней аккаунт и все твои данные "
    "будут удалены. Чтобы сохранить их, просто открой приложение.",
    "en": "You have not opened Trainy for a long time. In {days} days your account and all "
    "your data will be deleted. To keep them, just open the app.",
}
COMING_SOON = {"ru": "Trainy скоро откроется.", "en": "Trainy opens soon."}
NOT_CONFIGURED = {
    "ru": "Адрес приложения ещё не настроен.",
    "en": "The address of the app is not set yet.",
}
GREETING = {
    "ru": (
        "<b>Trainy — журнал тренировок, который думает вместе с тобой.</b>\n\n"
        "⚡ Подход записывается за пару касаний\n"
        "🎯 На следующую тренировку получишь вес и повторения по своей истории\n"
        "🧠 К каждому совету есть объяснение, почему именно так. "
        "Цифры считает алгоритм, а не ИИ\n"
        "🏆 Рекорды и нагрузка по мышцам всегда перед глазами\n\n"
        "Решаешь всегда ты. Начнём?"
    ),
    "en": (
        "<b>Trainy is a workout log that thinks together with you.</b>\n\n"
        "⚡ A set is logged in a couple of taps\n"
        "🎯 For the next workout you get the weight and reps from your own history\n"
        "🧠 Every tip comes with an explanation of why. "
        "The numbers are calculated by an algorithm, not by AI\n"
        "🏆 Records and the load on your muscles are always in front of you\n\n"
        "You always decide. Shall we start?"
    ),
}
FILE_RECEIVED = {
    "ru": "Файл получен: тренировок {workouts}, подходов {sets}.\n"
    "Открой Trainy → «Импорт из другого приложения», чтобы проверить упражнения и загрузить.",
    "en": "File received: {workouts} workouts, {sets} sets.\n"
    'Open Trainy → "Import from another app" to check the exercises and upload.',
}
BAD_FILE = {
    "ru": "Это не похоже на экспорт FitNotes, Hevy или Lifta. Нужен CSV из одного из них.",
    "en": "This does not look like an export of FitNotes, Hevy or Lifta. "
    "A CSV from one of them is needed.",
}

SUMMARY = {
    "ru": {
        "title": "Итоги недели",
        "workouts": "Тренировок: {count}",
        "total": ", всего {duration}.",
        "growing": "Растёт: {names}.",
        "stuck": "Стоит на месте или идёт тяжело: {names}.",
        "enough": "в норме",
        "low": "пока маловато",
        "high": "многовато",
        "muscles": "Мышцы: {parts}.",
        "more": " и ещё {rest}",
        "hours": "{hours} ч {minutes} мин",
        "minutes": "{minutes} мин",
    },
    "en": {
        "title": "Summary of the week",
        "workouts": "Workouts: {count}",
        "total": ", {duration} in total.",
        "growing": "Growing: {names}.",
        "stuck": "Holding or going hard: {names}.",
        "enough": "enough",
        "low": "a little low",
        "high": "a lot",
        "muscles": "Muscles: {parts}.",
        "more": " and {rest} more",
        "hours": "{hours} h {minutes} min",
        "minutes": "{minutes} min",
    },
}

MUSCLES_EN = {
    "chest": "chest",
    "lats": "lats",
    "upper_back": "upper back",
    "front_delt": "front delts",
    "side_delt": "side delts",
    "rear_delt": "rear delts",
    "biceps": "biceps",
    "triceps": "triceps",
    "quadriceps": "quads",
    "hamstrings": "hamstrings",
    "glutes": "glutes",
    "adductors": "adductors",
    "calves": "calves",
    "abs": "abs",
}


def pick[T](texts: dict[str, T], language: str) -> T:
    return texts["en" if language == "en" else "ru"]
