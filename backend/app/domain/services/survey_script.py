"""The questions of the bot's survey, their order and the words, in Russian and English.

Four touches: the day after the first workout (t1), a week after it (t2a for those who
trained twice or more, t2b for the rest), three weeks after it (t3) and a person who has
gone quiet (gone). Every question is asked about facts, never about the future.
"""

from dataclasses import dataclass

from app.domain.entities.survey import (
    SurveyAnswerEntity,
    SurveyButton,
    SurveyChoiceStat,
    SurveyEllis,
    SurveyOverview,
    SurveyProblemStat,
    SurveyQuestionStat,
    SurveyReply,
    SurveyStep,
    SurveyTextRow,
    SurveyTotals,
    SurveyTouchStat,
)
from app.domain.services.bot_texts import pick

OFF = "off"
SKIP = "skip"
PREFIX = "sv"

Words = dict[str, str]


@dataclass(frozen=True)
class Choice:
    key: str
    label: Words
    ask_text: bool = False  # the bot then asks for a few words
    prompt: Words | None = None  # that ask, if it is not the usual one
    problem: int | None = None  # which of the six problems of docs/business.md 2.13 it points to


@dataclass(frozen=True)
class Question:
    key: str
    text: Words
    choices: tuple[Choice, ...]
    free_text: bool = False  # the answer is words; the only button skips


@dataclass(frozen=True)
class Script:
    touch: str
    label: Words  # for the owner
    questions: tuple[Question, ...]
    thanks: Words
    open_app: bool = False


PROBLEMS = {
    1: "Не растёт и не понимает почему",
    2: "Не понимает, что делать дальше",
    3: "Жизнь мешает, перерывы",
    4: "Не верит подсказкам",
    5: "Скучно тренироваться одному",
}

OFF_BUTTON = {"ru": "Не спрашивать больше", "en": "Stop asking"}
OFF_THANKS = {
    "ru": "Хорошо, больше не буду спрашивать. Приложение всегда на месте 💪",
    "en": "Okay, I will not ask any more. The app is always here 💪",
}
ASK_TEXT = {
    "ru": "Что именно? Напиши парой слов — я прочитаю лично",
    "en": "What exactly? Write a few words, I will read it myself",
}
SKIP_BUTTON = {"ru": "Пропустить", "en": "Skip"}
_THANKS = {
    "ru": "Спасибо! Удачной следующей тренировки 💪",
    "en": "Thanks! Have a good next workout 💪",
}
_THANKS_BREAK = {
    "ru": "Спасибо! Вернуться можно с любого дня — программа подстроится под перерыв",
    "en": "Thanks! You can come back on any day, the program will adjust to the break",
}
_THANKS_GONE = {
    "ru": "Спасибо. Захочешь вернуться — программа подстроится под перерыв",
    "en": "Thanks. If you want to come back, the program will adjust to the break",
}
_THANKS_PLAIN = {"ru": "Спасибо!", "en": "Thanks!"}

SCRIPTS: tuple[Script, ...] = (
    Script(
        "t0",
        {"ru": "день 3, без тренировки", "en": "day 3, no workout"},
        (
            Question(
                "q1",
                {
                    "ru": "Привет! Ты зашёл в Trainy, но первой тренировки пока нет. Что "
                    "остановило? Без оценок — просто хочу понять",
                    "en": "Hi! You opened Trainy, but there is no first workout yet. What "
                    "stopped you? No judgement, I just want to understand",
                },
                (
                    Choice(
                        "no_time",
                        {"ru": "Не было времени или сил", "en": "No time or energy"},
                        problem=3,
                    ),
                    Choice(
                        "unclear",
                        {"ru": "Не понял, как начать", "en": "I did not know how to start"},
                        ask_text=True,
                        prompt={
                            "ru": "Что было непонятно? Напиши парой слов — я прочитаю лично",
                            "en": "What was unclear? Write a few words, I will read it myself",
                        },
                        problem=2,
                    ),
                    Choice(
                        "no_exercises",
                        {
                            "ru": "Не нашёл нужных упражнений",
                            "en": "I could not find the exercises I need",
                        },
                        ask_text=True,
                        prompt={
                            "ru": "Каких упражнений не хватило? Напиши парой слов",
                            "en": "Which exercises were missing? Write a few words",
                        },
                    ),
                    Choice(
                        "looking", {"ru": "Зашёл просто посмотреть", "en": "I only came to look"}
                    ),
                    Choice(
                        "other",
                        {"ru": "Другое — напишу", "en": "Other, I will write"},
                        ask_text=True,
                    ),
                ),
            ),
        ),
        {
            "ru": "Спасибо! Начать можно в любой день, торопиться некуда",
            "en": "Thanks! You can start on any day, there is no rush",
        },
        open_app=True,
    ),
    Script(
        "t1",
        {"ru": "день 1", "en": "day 1"},
        (
            Question(
                "q1",
                {
                    "ru": "Вчера была твоя первая тренировка в Trainy. Один вопрос, чтобы я сделал "
                    "приложение лучше: всё было понятно?",
                    "en": "Yesterday was your first workout in Trainy. One question to help me "
                    "make the app better: was everything clear?",
                },
                (
                    Choice("clear", {"ru": "Да, всё понятно", "en": "Yes, all clear"}),
                    Choice(
                        "confused",
                        {"ru": "Кое-что запутало", "en": "Something confused me"},
                        ask_text=True,
                    ),
                    Choice(
                        "awkward",
                        {"ru": "Было неудобно записывать", "en": "Logging was awkward"},
                        ask_text=True,
                    ),
                ),
            ),
        ),
        _THANKS,
    ),
    Script(
        "t2a",
        {"ru": "день 7", "en": "day 7"},
        (
            Question(
                "q1",
                {
                    "ru": "Неделя с Trainy позади. Что тебе дало приложение на этой неделе?",
                    "en": "A week with Trainy is behind you. What did the app give you this week?",
                },
                (
                    Choice(
                        "weight", {"ru": "Знал, какой вес брать", "en": "I knew what weight to use"}
                    ),
                    Choice("why", {"ru": "Понял, почему такой вес", "en": "I saw why that weight"}),
                    Choice("easy", {"ru": "Просто удобно записывать", "en": "Just easy to log"}),
                    Choice(
                        "nothing",
                        {"ru": "Пока ничего особенного", "en": "Nothing special yet"},
                        ask_text=True,
                        prompt={
                            "ru": "Чего тебе не хватило? Напиши парой слов — я прочитаю лично",
                            "en": "What was missing? Write a few words, I will read it myself",
                        },
                        problem=2,
                    ),
                ),
            ),
            Question(
                "q2",
                {
                    "ru": "Было что-то неудобное или непонятное?",
                    "en": "Was there anything awkward or unclear?",
                },
                (
                    Choice("ok", {"ru": "Всё ок", "en": "All good"}),
                    Choice("write", {"ru": "Да, напишу", "en": "Yes, I will write"}, ask_text=True),
                ),
            ),
        ),
        _THANKS_PLAIN,
    ),
    Script(
        "t2b",
        {"ru": "день 7, одна тренировка", "en": "day 7, one workout"},
        (
            Question(
                "q1",
                {
                    "ru": "Привет! Неделю назад ты начал с Trainy. Что помешало потренироваться "
                    "ещё? Без оценок — просто хочу понять",
                    "en": "Hi! A week ago you started with Trainy. What got in the way of another "
                    "workout? No judgement, I just want to understand",
                },
                (
                    Choice(
                        "no_time",
                        {"ru": "Не было времени или сил", "en": "No time or energy"},
                        problem=3,
                    ),
                    Choice(
                        "not_logged",
                        {"ru": "Тренировался, но не записывал", "en": "I trained but did not log"},
                        ask_text=True,
                        prompt={
                            "ru": "Почему не записывал? Напиши парой слов — я прочитаю лично",
                            "en": "Why did you not log? Write a few words, I will read it myself",
                        },
                    ),
                    Choice(
                        "unclear",
                        {
                            "ru": "Не понял, что делать дальше",
                            "en": "I did not know what to do next",
                        },
                        problem=2,
                    ),
                    Choice(
                        "awkward",
                        {"ru": "Неудобно записывать", "en": "Logging is awkward"},
                        ask_text=True,
                    ),
                    Choice(
                        "other",
                        {"ru": "Другое — напишу", "en": "Other, I will write"},
                        ask_text=True,
                    ),
                ),
            ),
        ),
        _THANKS_BREAK,
    ),
    Script(
        "t3",
        {"ru": "день 21", "en": "day 21"},
        (
            Question(
                "q1",
                {
                    "ru": "Представь, что Trainy завтра исчез. Как тебе?",
                    "en": "Imagine Trainy disappears tomorrow. How would you feel?",
                },
                (
                    Choice("very", {"ru": "Очень расстроюсь", "en": "Very disappointed"}),
                    Choice("somewhat", {"ru": "Немного расстроюсь", "en": "Somewhat disappointed"}),
                    Choice("nothing", {"ru": "Всё равно", "en": "I would not mind"}),
                ),
            ),
            Question(
                "q2",
                {
                    "ru": "Одной фразой: за что ты пользуешься Trainy? "
                    "Просто ответь на это сообщение",
                    "en": "In one sentence: what do you use Trainy for? Just reply to this message",
                },
                (),
                free_text=True,
            ),
            Question(
                "q3",
                {
                    "ru": "Что помогло бы тренироваться с Trainy дольше?",
                    "en": "What would help you keep training with Trainy for longer?",
                },
                (
                    Choice(
                        "why_stuck",
                        {
                            "ru": "Понять, почему я не расту",
                            "en": "Understand why I am not growing",
                        },
                        problem=1,
                    ),
                    Choice(
                        "trust",
                        {"ru": "Больше верить подсказкам", "en": "Trust the tips more"},
                        problem=4,
                    ),
                    Choice(
                        "partner",
                        {"ru": "Тренироваться с кем-то", "en": "Train with someone"},
                        problem=5,
                    ),
                    Choice("enough", {"ru": "Мне всего хватает", "en": "I have all I need"}),
                    Choice(
                        "other",
                        {"ru": "Другое — напишу", "en": "Other, I will write"},
                        ask_text=True,
                    ),
                ),
            ),
        ),
        _THANKS_PLAIN,
    ),
    Script(
        "gone",
        {"ru": "ушёл", "en": "gone"},
        (
            Question(
                "q1",
                {
                    "ru": "Давно не виделись. Так бывает — это нормально. Скажи, что стало "
                    "причиной? Это поможет сделать Trainy лучше",
                    "en": "Long time no see. It happens, and that is fine. What was the reason? "
                    "It will help me make Trainy better",
                },
                (
                    Choice(
                        "break",
                        {
                            "ru": "Перерыв: болезнь, работа, отпуск",
                            "en": "A break: illness, work, holiday",
                        },
                        problem=3,
                    ),
                    Choice(
                        "other_app",
                        {
                            "ru": "Тренируюсь в другом приложении или в тетради",
                            "en": "I train in another app or a notebook",
                        },
                        ask_text=True,
                        prompt={
                            "ru": "В каком? Что там удобнее? Напиши парой слов",
                            "en": "Which one? What is better there? Write a few words",
                        },
                    ),
                    Choice(
                        "no_help",
                        {"ru": "Trainy мне не помог", "en": "Trainy did not help me"},
                        ask_text=True,
                    ),
                    Choice(
                        "awkward",
                        {"ru": "Неудобно пользоваться", "en": "It is awkward to use"},
                        ask_text=True,
                    ),
                    Choice(
                        "other",
                        {"ru": "Другое — напишу", "en": "Other, I will write"},
                        ask_text=True,
                    ),
                ),
            ),
        ),
        _THANKS_GONE,
        open_app=True,
    ),
)
_BY_TOUCH = {script.touch: script for script in SCRIPTS}


def script_of(touch: str) -> Script | None:
    return _BY_TOUCH.get(touch)


def slot_of(touch: str) -> str:
    """The week touch is one slot for both of its variants."""
    return "t2" if touch in ("t2a", "t2b") else touch


def _data(touch: str, question: str, choice: str) -> str:
    return f"{PREFIX}:{touch}:{question}:{choice}"


def question_step(script: Script, index: int, language: str) -> SurveyStep:
    question = script.questions[index]
    text = pick(question.text, language)
    if question.free_text:
        button = SurveyButton(pick(SKIP_BUTTON, language), _data(script.touch, question.key, SKIP))
        return SurveyStep(text, (button,), language=language)
    buttons = [
        SurveyButton(pick(c.label, language), _data(script.touch, question.key, c.key))
        for c in question.choices
    ]
    if index == 0:
        buttons.append(
            SurveyButton(pick(OFF_BUTTON, language), _data(script.touch, question.key, OFF))
        )
    return SurveyStep(text, tuple(buttons), language=language)


def opening(touch: str, language: str) -> SurveyStep | None:
    script = script_of(touch)
    return None if script is None else question_step(script, 0, language)


def _advance(script: Script, index: int, language: str) -> tuple[SurveyStep, str | None]:
    """The message after the question `index` is done, and the question that waits for words."""
    if index + 1 < len(script.questions):
        following = script.questions[index + 1]
        return question_step(script, index + 1, language), (
            following.key if following.free_text else None
        )
    thanks = SurveyStep(pick(script.thanks, language), open_app=script.open_app, language=language)
    return thanks, None


def _index_of(script: Script, question: str) -> int | None:
    for index, candidate in enumerate(script.questions):
        if candidate.key == question:
            return index
    return None


def reply_to_choice(touch: str, question: str, choice: str, language: str) -> SurveyReply | None:
    """None for a button the script does not have."""
    script = script_of(touch)
    index = None if script is None else _index_of(script, question)
    if script is None or index is None:
        return None
    asked = script.questions[index]
    if choice == OFF and index == 0:
        label = pick(OFF_BUTTON, language)
        return SurveyReply(
            label, SurveyStep(pick(OFF_THANKS, language), language=language), off=True
        )
    if choice == SKIP and asked.free_text:
        label = pick(SKIP_BUTTON, language)
        step, waits_for = _advance(script, index, language)
        return SurveyReply(label, step, waits_for)
    picked = next((c for c in asked.choices if c.key == choice), None)
    if picked is None:
        return None
    label = pick(picked.label, language)
    if picked.ask_text:
        ask = SurveyStep(pick(picked.prompt or ASK_TEXT, language), language=language)
        return SurveyReply(label, ask, waits_for=asked.key)
    step, waits_for = _advance(script, index, language)
    return SurveyReply(label, step, waits_for)


def reply_to_text(touch: str, question: str, language: str) -> SurveyReply | None:
    """The message after the words of an answer; its `chosen` is empty."""
    script = script_of(touch)
    index = None if script is None else _index_of(script, question)
    if script is None or index is None:
        return None
    step, waits_for = _advance(script, index, language)
    return SurveyReply("", step, waits_for)


def _question_of(touch: str, question: str) -> Question | None:
    script = script_of(touch)
    index = None if script is None else _index_of(script, question)
    return None if script is None or index is None else script.questions[index]


def _choice_label(touch: str, question: str, choice: str | None) -> str | None:
    if choice is None:
        return None
    if choice == OFF:
        return OFF_BUTTON["ru"]
    if choice == SKIP:
        return SKIP_BUTTON["ru"]
    asked = _question_of(touch, question)
    picked = None if asked is None else next((c for c in asked.choices if c.key == choice), None)
    return choice if picked is None else picked.label["ru"]


def _touch_label(touch: str) -> str:
    script = script_of(touch)
    return touch if script is None else script.label["ru"]


def _question_text(touch: str, question: str) -> str:
    asked = _question_of(touch, question)
    return question if asked is None else asked.text["ru"]


def owner_message(answer: SurveyAnswerEntity) -> str:
    """For the owner, who reads Russian."""
    head = f"Опрос, {_touch_label(answer.touch)}, от {answer.user_name}"
    chosen = _choice_label(answer.touch, answer.question, answer.choice)
    reply = f"«{chosen}»: " if chosen else ""
    return f"{head}\n{_question_text(answer.touch, answer.question)}\n→ {reply}{answer.text}"


def build_overview(totals: SurveyTotals) -> SurveyOverview:
    touches = [
        SurveyTouchStat(
            "день 7" if slot == "t2" else _touch_label(slot),
            totals.sent.get(slot, 0),
            totals.answered.get(slot, 0)
            if slot != "t2"
            else totals.answered.get("t2a", 0) + totals.answered.get("t2b", 0),
        )
        for slot in ("t0", "t1", "t2", "t3", "gone")
    ]
    counts = {(t, q, c): n for t, q, c, n in totals.choices}
    questions = []
    problems = dict.fromkeys(PROBLEMS, 0)
    for script in SCRIPTS:
        for question in script.questions:
            if question.free_text:
                continue
            stats = []
            for choice in question.choices:
                count = counts.get((script.touch, question.key, choice.key), 0)
                stats.append(SurveyChoiceStat(choice.label["ru"], count))
                if choice.problem is not None:
                    problems[choice.problem] += count
            if question.key == script.questions[0].key:
                count = counts.get((script.touch, question.key, OFF), 0)
                stats.append(SurveyChoiceStat(OFF_BUTTON["ru"], count))
            questions.append(
                SurveyQuestionStat(script.touch, script.label["ru"], question.text["ru"], stats)
            )
    texts = [
        SurveyTextRow(
            a.user_name,
            _touch_label(a.touch),
            _question_text(a.touch, a.question),
            _choice_label(a.touch, a.question, a.choice),
            a.text,
            a.created_at,
        )
        for a in totals.texts
        if a.text
    ]
    return SurveyOverview(
        touches,
        questions,
        [
            SurveyProblemStat(n, PROBLEMS[n], c)
            for n, c in sorted(problems.items(), key=lambda item: -item[1])
        ],
        SurveyEllis(
            counts.get(("t3", "q1", "very"), 0),
            counts.get(("t3", "q1", "somewhat"), 0),
            counts.get(("t3", "q1", "nothing"), 0),
            totals.started,
        ),
        texts,
        totals.off,
    )
