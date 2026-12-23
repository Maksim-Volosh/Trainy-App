"""The words of the bot in the language of the user's interface (Russian or English)."""

REST_OVER = {"ru": "Отдых закончен, можешь продолжать", "en": "Rest is over, you can continue"}
OPEN_BUTTON = {"ru": "Открыть Trainy", "en": "Open Trainy"}
# Several phrases per language: the reminder takes the next one each day, so it does not get stale.
# Upbeat and concrete, no guilt, and not a word about skipping.
REMINDER_DAY = {
    "ru": [
        "Сегодня «{name}». Вес для первого подхода уже посчитан, осталось начать 💪",
        "«{name}» ждёт тебя. Ещё одна тренировка в копилку: так и строится результат.",
        "Время «{name}». Разомнись, открой приложение, и первый подход за тобой.",
        "Сегодня «{name}». Каждая тренировка делает следующую легче. Начнём?",
        "«{name}» по плану. Ты уже на пути, осталось сделать сегодняшний шаг.",
        "Привет! Сегодня «{name}». Подходы записываются за пару касаний, заходи 🔥",
    ],
    "en": [
        'Today is "{name}". Your first-set weight is already worked out, just start 💪',
        '"{name}" is waiting for you. One more workout in the bank: that is how results are built.',
        'Time for "{name}". Warm up, open the app, and the first set is yours.',
        'Today is "{name}". Every workout makes the next one easier. Shall we start?',
        '"{name}" is on the plan. You are already on your way, just take today\'s step.',
        'Hi! Today is "{name}". Sets are logged in a couple of taps, come on in 🔥',
    ],
}
REMINDER_AWAY = {
    "ru": [
        "Пора вернуться в ритм! Открой Trainy: подсказка на первый подход уже ждёт 💪",
        "Давно не виделись. Одна тренировка, и ты снова в деле. Начнём?",
        "Сегодня хороший день, чтобы начать заново. Всё, что нужно, уже в приложении.",
    ],
    "en": [
        "Time to get back in the groove! Open Trainy: your first-set tip is ready 💪",
        "Long time no see. One workout and you are back in business. Shall we start?",
        "Today is a good day for a fresh start. Everything you need is already in the app.",
    ],
}
INACTIVE_WARNING = {
    "ru": "Ты давно не заходил в Trainy. Через {days} дней аккаунт и все твои данные "
    "будут удалены. Чтобы сохранить их, просто открой приложение.",
    "en": "You have not opened Trainy for a long time. In {days} days your account and all "
    "your data will be deleted. To keep them, just open the app.",
}
COMING_SOON = {"ru": "Trainy скоро откроется.", "en": "Trainy opens soon."}
CHOOSE_LANGUAGE = "Выбери язык · Choose your language"
LANGUAGE_NAMES = {"ru": "Русский", "en": "English"}
ACCESS_CLOSED = {
    "ru": "Trainy пока работает по приглашениям. Отправь запрос: "
    "владелец посмотрит и ответит здесь.",
    "en": "Trainy is invite-only for now. Send a request: "
    "the owner will look at it and reply here.",
}
REQUEST_BUTTON = {"ru": "Запросить доступ", "en": "Request access"}
REQUEST_SENT = {
    "ru": "Запрос отправлен. Как только владелец ответит, я напишу тебе здесь.",
    "en": "Request sent. As soon as the owner answers, I will write to you here.",
}
REQUEST_PENDING = {
    "ru": "Твой запрос уже отправлен и ждёт ответа. Я напишу, когда он придёт.",
    "en": "Your request is already sent and waiting. I will write when there is an answer.",
}
REQUEST_DENIED = {
    "ru": "Сейчас доступ закрыт. Можно отправить запрос снова через {days} дн.",
    "en": "Access is closed for now. You can send a request again in {days} days.",
}
ACCESS_GRANTED = {
    "ru": "Доступ открыт, добро пожаловать! 🎉",
    "en": "Access granted, welcome! 🎉",
}
ACCESS_REFUSED = {
    "ru": "Спасибо за интерес к Trainy. Сейчас доступ открыть не получилось: "
    "мы пока принимаем ограниченное число людей. Можно попробовать снова через {days} дн.",
    "en": "Thank you for your interest in Trainy. We could not open access right now: "
    "we are taking a limited number of people for now. You can try again in {days} days.",
}
# For the owner, who reads Russian.
ACCESS_REQUEST_FOR_OWNER = (
    "Запрос доступа к Trainy\n"
    "Имя: {name}\nЮзернейм: {username}\nTelegram ID: {telegram_id}\nЯзык: {language}"
)
OWNER_ONLY = "Решает только владелец."
OWNER_ALREADY_DECIDED = "Это уже решено."
OWNER_APPROVED_MARK = "✅ Принято"
OWNER_DENIED_MARK = "❌ Отклонено"
OWNER_APPROVE_BUTTON = "Принять"
OWNER_DENY_BUTTON = "Отклонить"
NOT_CONFIGURED = {
    "ru": "Адрес приложения ещё не настроен.",
    "en": "The address of the app is not set yet.",
}
GREETING = {
    "ru": (
        "<b>Trainy — тренер, который объясняет каждый совет "
        "и не бросает, когда жизнь мешает.</b>\n\n"
        "⚡ Подход записывается за пару касаний\n"
        "🎯 На следующую тренировку получишь вес и повторения по своей истории\n"
        "🧠 К каждому совету есть объяснение, почему именно так. "
        "Цифры считает алгоритм, а не ИИ\n"
        "🤝 Пропустил, заболел, уехал — не страшно: подскажу, как вернуться без травмы\n"
        "🏆 Рекорды и нагрузка по мышцам всегда перед глазами\n\n"
        "Решаешь всегда ты. Начнём?"
    ),
    "en": (
        "<b>Trainy is a coach that explains every tip "
        "and does not give up on you when life gets in the way.</b>\n\n"
        "⚡ A set is logged in a couple of taps\n"
        "🎯 For the next workout you get the weight and reps from your own history\n"
        "🧠 Every tip comes with an explanation of why. "
        "The numbers are calculated by an algorithm, not by AI\n"
        "🤝 Missed a week, got sick, went away? No problem: I will show how to come back "
        "without getting hurt\n"
        "🏆 Records and the load on your muscles are always in front of you\n\n"
        "You always decide. Shall we start?"
    ),
}
# Shown on the empty chat before «Start» (up to 512 characters) and in the profile of the bot
# (up to 120): the face of the product, in the words of its main promise.
BOT_DESCRIPTION = {
    "ru": (
        "Trainy — тренер, который объясняет каждый совет и не бросает, когда жизнь мешает.\n\n"
        "Записывай подходы за пару касаний и получай вес и повторения на следующую "
        "тренировку по своей истории. Пропустил, заболел, уехал — не страшно: подскажу, "
        "как вернуться без травмы. Цифры считает алгоритм, а не ИИ."
    ),
    "en": (
        "Trainy is a coach that explains every tip and does not give up on you when life gets "
        "in the way.\n\n"
        "Log sets in a couple of taps and get the weight and reps for your next workout from "
        "your own history. Missed a week, got sick, went away? No problem: I will show how to "
        "come back without getting hurt. The numbers are calculated by an algorithm, not by AI."
    ),
}
BOT_SHORT_DESCRIPTION = {
    "ru": "Тренер, который объясняет каждый совет и не бросает, когда жизнь мешает",
    "en": "A coach that explains every tip and stays with you when life gets in the way",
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

# The messages about progress and the week are sent as HTML (see `messenger.send_reminder`).
SUMMARY = {
    "ru": {
        "title": "📅 <b>Итоги недели</b>",
        "time": "⏱ {duration}",
        "growing": "🟢 <b>Растёт</b>",
        "holding": "🟡 <b>Держится</b>",
        "attention": "🔍 <b>Нужно внимание</b>",
        "enough": "в норме",
        "low": "пока маловато",
        "high": "многовато",
        "muscles": "💪 <b>Мышцы</b>",
        "more": "и ещё {rest}",
        "hours": "{hours} ч {minutes} мин",
        "minutes": "{minutes} мин",
        "light": "🌿 Лёгкая неделя. Так и задумано: вес и подходы были меньше специально.",
        "end": "Неделя в копилке. Отдыхай 💙",
    },
    "en": {
        "title": "📅 <b>Your week</b>",
        "time": "⏱ {duration}",
        "growing": "🟢 <b>Growing</b>",
        "holding": "🟡 <b>Holding</b>",
        "attention": "🔍 <b>Needs attention</b>",
        "enough": "enough",
        "low": "a little low",
        "high": "a lot",
        "muscles": "💪 <b>Muscles</b>",
        "more": "and {rest} more",
        "hours": "{hours} h {minutes} min",
        "minutes": "{minutes} min",
        "light": "🌿 A light week. Just as planned: less weight and fewer sets on purpose.",
        "end": "Another week in the bank. Rest well 💙",
    },
}

SUMMARY_WORKOUTS = {
    "ru": {
        "one": "🏋️ {count} тренировка",
        "few": "🏋️ {count} тренировки",
        "many": "🏋️ {count} тренировок",
    },
    "en": {"one": "🏋️ {count} workout", "many": "🏋️ {count} workouts"},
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


# The progress of an exercise changed after a workout; a status is told with the same words as
# in the app (the keys status.* of the frontend), so that the message and the screen agree.
PROGRESS_STATUS = {
    "ru": {
        "growing": "уверенный рост",
        "slow": "рост",
        "holding": "держится",
        "plateau": "плато",
        "decline": "спад",
        "low_data": "мало данных",
    },
    "en": {
        "growing": "confident growth",
        "slow": "growth",
        "holding": "holding",
        "plateau": "plateau",
        "decline": "declining",
        "low_data": "little data",
    },
}
# After the first and the second workout of a newcomer: what was written down and what is next.
FIRST_WORKOUT = {
    "ru": (
        "Записал первую тренировку. Это твоя точка отсчёта: от неё считаем рост. "
        "После следующей покажу первое сравнение."
    ),
    "en": (
        "Your first workout is saved. It is the starting point: growth is counted from it. "
        "After the next one I will show the first comparison."
    ),
}
SECOND_WORKOUT = {
    "ru": (
        "Вторая тренировка записана, первое сравнение уже есть на вкладке «Прогресс». "
        "Полный разбор появится, когда у упражнения будет 6 тренировок."
    ),
    "en": (
        "Your second workout is saved and the first comparison is in the Progress tab. "
        "The full review comes when an exercise has 6 workouts."
    ),
}
PROGRESS_MESSAGE = {
    "ru": {
        "title": "📊 <b>Прогресс после тренировки</b>",
        "better": "🟢 <b>Стало лучше</b>",
        "worse": "🟡 <b>Немного просело</b>",
        "steady": "🟡 <b>Держится</b>",
        "steady_up": "повторов на том же весе больше",
        "steady_flat": "повторы на том же весе не упали",
        "first": "🎉 <b>Первый разбор готов</b>",
        "unclear": "⚪ <b>Пока мало данных</b>",
        # The typical result as a weight for one repetition, when it moved the same way.
        "level": "уровень {start} → {end} {unit} на один раз",
        "more": "И ещё {rest} — в приложении.",
        "calm": "Так бывает у всех: одна тренировка ничего не решает 🤝",
    },
    "en": {
        "title": "📊 <b>Progress after the workout</b>",
        "better": "🟢 <b>Got better</b>",
        "worse": "🟡 <b>Dipped a little</b>",
        "steady": "🟡 <b>Holding</b>",
        "steady_up": "more reps at the same weight",
        "steady_flat": "reps at the same weight did not fall",
        "first": "🎉 <b>The first review is ready</b>",
        "unclear": "⚪ <b>Little data so far</b>",
        "level": "level {start} → {end} {unit} for one rep",
        "more": "And {rest} more in the app.",
        "calm": "It happens to everyone: one workout decides nothing 🤝",
    },
}
UNIT_WORD = {"ru": {"kg": "кг", "lb": "фнт"}, "en": {"kg": "kg", "lb": "lb"}}
