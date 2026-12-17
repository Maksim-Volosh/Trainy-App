"""The catalogue of ready programs and how well each fits a user.

The programs are the common, well-tried ways to organise training; each is written on
the exercises of the library. A day is a line of slugs; `slug@sets-low-high` sets its own
target. The order of the exercises in a day is their priority: compound ones go first.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from app.domain.entities.exercise import ExerciseEntity
from app.domain.entities.preferences import Area, Experience, Goal, ProfileEntity
from app.domain.services.program_templates import (
    Template,
    TemplateDay,
    TemplateExercise,
    adapt_day,
)
from app.domain.services.training_style import Style
from app.engine.types import Progression

_LEVELS = (
    Experience.BEGINNER,
    Experience.UP_TO_YEAR,
    Experience.ONE_TO_THREE,
    Experience.OVER_THREE,
)
# What is read from the fit: each reason is a part of the score.
_DAYS_POINTS = {0: 40, 1: 25, 2: 10}
_LEVEL_POINTS = 30
_GOAL_POINTS = 20
_TIME_POINTS = 10
_EXTRA_DAY_PENALTY = 10
_STYLE_POINTS = 25
_BEST = _DAYS_POINTS[0] + _LEVEL_POINTS + _GOAL_POINTS + _TIME_POINTS + _STYLE_POINTS
_SPARE_MINUTES = 10
_UNUSED_MINUTES = 20


@dataclass(frozen=True)
class CatalogProgram:
    id: str
    name: str
    tagline: str
    why: str
    days_per_week: int
    level_from: int  # an index in _LEVELS: the least experience it suits
    level_to: int
    goals: frozenset[Goal]
    progression: Progression
    sets: int
    reps_low: int
    reps_high: int
    days: tuple[tuple[str, str], ...]
    minutes: int  # a typical day, to tell the quick programs from the long ones
    style: Style


@dataclass(frozen=True)
class Fit:
    score: int  # 0..100
    reasons: tuple[str, ...]  # the parts that fit: days, level, goal, time


_ALL_GOALS = frozenset(Goal)

_FULL_A = (
    "squat bench-press lat-pulldown romanian-deadlift cable-lateral-raise rope-pushdown db-curl"
)
_FULL_B = (
    "leg-press barbell-row incline-db-press lying-leg-curl face-pull hammer-curl "
    "standing-calf-raise"
)
_FULL_C = (
    "bulgarian-split-squat db-bench-press pull-ups hip-thrust db-lateral-raise "
    "overhead-rope-extension cable-crunch"
)

CATALOG: tuple[CatalogProgram, ...] = (
    CatalogProgram(
        "full2",
        "Full Body, 2 дня",
        "Full Body: всё тело за занятие, два занятия в неделю",
        "Минимум, который реально двигает вперёд: по исследованиям, даже два занятия в "
        "неделю с работой около отказа дают рост. Удобно, если дни нельзя планировать.",
        2,
        0,
        3,
        _ALL_GOALS,
        Progression.REPS,
        3,
        8,
        12,
        (("День А", _FULL_A), ("День Б", _FULL_B)),
        55,
        Style.FULL_BODY,
    ),
    CatalogProgram(
        "full2_short",
        "Full Body, 2 дня: коротко",
        "Всё тело за 35–40 минут: четыре упражнения за занятие, только главное",
        "Для тех, у кого мало времени: в каждом занятии по четыре базовых упражнения и "
        "минимум лишнего. Обзоры по тренировкам при нехватке времени советуют именно это: "
        "многосуставные упражнения и от 4 подходов на мышцу в неделю.",
        2,
        0,
        1,
        _ALL_GOALS,
        Progression.REPS,
        3,
        8,
        12,
        (
            ("День А", "squat bench-press lat-pulldown db-lateral-raise"),
            ("День Б", "romanian-deadlift incline-db-press barbell-row rope-pushdown"),
        ),
        40,
        Style.FULL_BODY,
    ),
    CatalogProgram(
        "full2_upper",
        "Full Body, 2 дня: упор на верх",
        "Всё тело два раза в неделю, но больше объёма на грудь, спину, плечи и руки",
        "Ноги работают по одному базовому упражнению за занятие, а верх тела получает "
        "больше подходов. Подходит, если хочешь подтянуть верх, а ногам хватит меньшего объёма.",
        2,
        1,
        3,
        _ALL_GOALS,
        Progression.REPS,
        3,
        8,
        12,
        (
            (
                "День А",
                "bench-press barbell-row leg-press cable-lateral-raise rope-pushdown db-curl "
                "face-pull",
            ),
            (
                "День Б",
                "incline-db-press lat-pulldown squat db-lateral-raise overhead-rope-extension "
                "hammer-curl",
            ),
        ),
        60,
        Style.FULL_BODY,
    ),
    CatalogProgram(
        "full2_lower",
        "Full Body, 2 дня: упор на ноги и ягодицы",
        "Всё тело два раза в неделю, но больше объёма на ноги и ягодицы",
        "Каждое занятие начинается с ног и ягодиц, а верх тела получает по два-три "
        "упражнения. Подходит, если ноги и ягодицы для тебя в приоритете.",
        2,
        1,
        3,
        _ALL_GOALS,
        Progression.REPS,
        3,
        8,
        12,
        (
            (
                "День А",
                "squat romanian-deadlift lying-leg-curl standing-calf-raise bench-press "
                "lat-pulldown",
            ),
            (
                "День Б",
                "hip-thrust bulgarian-split-squat leg-press cable-crunch db-bench-press "
                "barbell-row",
            ),
        ),
        60,
        Style.FULL_BODY,
    ),
    CatalogProgram(
        "full3",
        "Full Body, 3 дня",
        "Три занятия на всё тело через день — самый понятный старт (Full Body 3×/нед)",
        "Full Body — на каждом занятии работает всё тело, "
        "каждая мышца три раза в неделю. Метаанализы показывают: при равном объёме "
        "«всё тело» и сплиты дают похожий рост, так что выбирай по расписанию. "
        "Для новичка это самый простой вариант.",
        3,
        0,
        3,
        _ALL_GOALS,
        Progression.REPS,
        3,
        8,
        12,
        (("День А", _FULL_A), ("День Б", _FULL_B), ("День В", _FULL_C)),
        60,
        Style.FULL_BODY,
    ),
    CatalogProgram(
        "linear",
        "Линейная прогрессия 3×5",
        "Как StrongLifts и Starting Strength: база и прибавка веса каждое занятие",
        "Классика силовых программ (Starting Strength, StrongLifts 5×5): приседание, жимы и "
        "тяги с прибавкой на каждой тренировке. Быстрее всего растёт сила у новичка. "
        "Когда прибавки встанут, программу пора менять.",
        3,
        0,
        1,
        frozenset((Goal.STRENGTH,)),
        Progression.EVERY,
        3,
        5,
        5,
        (
            ("День А", "squat bench-press barbell-row"),
            ("День Б", "squat ohp deadlift@1-5-5"),
        ),
        45,
        Style.FULL_BODY,
    ),
    CatalogProgram(
        "home",
        "Home: гантели и свой вес",
        "Для дома или зала без станков: гантели, отжимания, подтягивания",
        "Всё делается с гантелями и своим весом. Вес прибавляется маленькими шагами, а когда "
        "гантелей не хватает — добавляй повторения. Рост мышц от лёгкого веса такой же, "
        "если подходы идут близко к отказу.",
        3,
        0,
        2,
        _ALL_GOALS,
        Progression.REPS,
        3,
        8,
        15,
        (
            (
                "День А",
                "goblet-squat db-bench-press db-row db-romanian-deadlift db-lateral-raise db-curl",
            ),
            (
                "День Б",
                "db-lunge push-ups incline-db-row db-shoulder-press hammer-curl cable-crunch",
            ),
            ("День В", "bulgarian-split-squat incline-db-press pull-ups hip-thrust db-fly db-curl"),
        ),
        50,
        Style.FULL_BODY,
    ),
    CatalogProgram(
        "upper-lower",
        "Upper/Lower, 4 дня",
        "Верх и низ: два дня на верх, два на низ, каждая мышца дважды в неделю",
        "Исследования Шенфельда: мышцам лучше работать минимум два раза в неделю. Верх и низ "
        "даёт это при четырёх занятиях и оставляет время на отдых. Хорошо подходит тем, "
        "кто уже освоил базу.",
        4,
        1,
        3,
        frozenset((Goal.MUSCLE, Goal.STRENGTH)),
        Progression.REPS,
        3,
        8,
        12,
        (
            (
                "Upper 1",
                "bench-press barbell-row lat-pulldown db-shoulder-press cable-lateral-raise "
                "rope-pushdown db-curl",
            ),
            (
                "Lower 1",
                "squat romanian-deadlift leg-press lying-leg-curl standing-calf-raise "
                "cable-crunch leg-extension",
            ),
            (
                "Upper 2",
                "incline-db-press pull-ups cable-row db-lateral-raise face-pull "
                "overhead-rope-extension hammer-curl",
            ),
            (
                "Lower 2",
                "hack-squat hip-thrust bulgarian-split-squat seated-leg-curl seated-calf-raise "
                "hanging-leg-raise leg-extension",
            ),
        ),
        60,
        Style.UPPER_LOWER,
    ),
    CatalogProgram(
        "power-size",
        "PHUL, 4 дня",
        "Power Hypertrophy Upper Lower: два тяжёлых дня на силу и два на объём",
        "Тяжёлые базовые подходы по 3–5 повторений растят силу, а лёгкие по 8–12 — размер. "
        "Каждая мышца работает дважды в неделю и в двух разных режимах. "
        "Нужна уверенная техника базовых упражнений.",
        4,
        2,
        3,
        frozenset((Goal.STRENGTH, Goal.MUSCLE)),
        Progression.REPS,
        3,
        8,
        12,
        (
            (
                "Upper Power",
                "bench-press@4-3-5 barbell-row@4-3-5 ohp@3-5-8 lat-pulldown db-curl rope-pushdown",
            ),
            (
                "Lower Power",
                "squat@4-3-5 deadlift@3-3-5 leg-press lying-leg-curl standing-calf-raise",
            ),
            (
                "Upper Hypertrophy",
                "incline-db-press cable-row db-fly pull-ups db-lateral-raise hammer-curl "
                "overhead-rope-extension",
            ),
            (
                "Lower Hypertrophy",
                "hack-squat romanian-deadlift leg-extension seated-leg-curl hip-thrust "
                "seated-calf-raise",
            ),
        ),
        65,
        Style.UPPER_LOWER,
    ),
    CatalogProgram(
        "ppl",
        "PPL, 6 дней",
        "Push/Pull/Legs: жим, тяга и ноги, два круга за неделю",
        "Популярная схема опытных: толкающие, тянущие и ноги по очереди, и так два круга. "
        "Каждая мышца дважды в неделю, а объём большой — подходит, если есть время и силы "
        "восстанавливаться. Если не успеваешь отдыхать, возьми Upper/Lower.",
        6,
        2,
        3,
        frozenset((Goal.MUSCLE,)),
        Progression.REPS,
        3,
        8,
        12,
        (
            (
                "Push",
                "bench-press db-shoulder-press incline-db-press cable-lateral-raise rope-pushdown "
                "overhead-rope-extension",
            ),
            (
                "Pull",
                "barbell-row lat-pulldown cable-row face-pull db-curl hammer-curl",
            ),
            (
                "Legs",
                "squat romanian-deadlift leg-press "
                "lying-leg-curl leg-extension standing-calf-raise",
            ),
        ),
        60,
        Style.PPL,
    ),
    CatalogProgram(
        "five-day",
        "Upper/Lower + PPL, 5 дней",
        "Верх, низ, а затем Push, Pull, Legs — пять дней",
        "Гибрид, который любят опытные: два тяжёлых дня на силу и три на объём. Каждая мышца "
        "работает дважды, а один день в неделю свободен.",
        5,
        2,
        3,
        frozenset((Goal.MUSCLE, Goal.STRENGTH)),
        Progression.REPS,
        3,
        8,
        12,
        (
            (
                "Upper",
                "bench-press@4-4-6 barbell-row@4-4-6 ohp@3-5-8 lat-pulldown db-curl rope-pushdown",
            ),
            (
                "Lower",
                "squat@4-4-6 romanian-deadlift@3-5-8 leg-press lying-leg-curl standing-calf-raise",
            ),
            (
                "Push",
                "incline-db-press db-shoulder-press cable-crossover cable-lateral-raise "
                "overhead-rope-extension",
            ),
            ("Pull", "pull-ups cable-row db-row face-pull rear-db-raise hammer-curl"),
            (
                "Legs",
                "hack-squat bulgarian-split-squat hip-thrust "
                "leg-extension seated-leg-curl seated-calf-raise",
            ),
        ),
        60,
        Style.PPL,
    ),
    CatalogProgram(
        "bro",
        "Bro Split, 5 дней",
        "Классический сплит: грудь, спина, ноги, плечи, руки — по дню на группу",
        "Классика залов: одна группа за день. Минус по исследованиям — каждая мышца "
        "работает раз в неделю, а лучше два. Если любишь такой формат, объём в этом "
        "дне держи высоким; иначе возьми Upper/Lower.",
        5,
        2,
        3,
        frozenset((Goal.MUSCLE,)),
        Progression.REPS,
        3,
        8,
        12,
        (
            ("Chest", "bench-press incline-db-press machine-chest-press db-fly dips-chest"),
            ("Back", "barbell-row lat-pulldown cable-row db-row straight-arm-pulldown"),
            (
                "Legs",
                "squat leg-press romanian-deadlift "
                "leg-extension lying-leg-curl standing-calf-raise",
            ),
            ("Shoulders", "db-shoulder-press cable-lateral-raise rear-db-raise face-pull db-shrug"),
            (
                "Arms",
                "barbell-curl skull-crusher hammer-curl "
                "rope-pushdown preacher-curl overhead-rope-extension",
            ),
        ),
        60,
        Style.BRO_SPLIT,
    ),
    CatalogProgram(
        "express",
        "Минимум: Full Body за 30 минут",
        "Три коротких дня: четыре упражнения по два подхода",
        "Когда времени мало: по данным обзоров 2024 года, даже по одному-двум рабочим подходам "
        "на группу в неделю дают заметный результат, если идти близко к отказу. "
        "Лучше коротко, но регулярно.",
        3,
        0,
        3,
        _ALL_GOALS,
        Progression.REPS,
        2,
        8,
        12,
        (
            ("День А", "squat bench-press lat-pulldown cable-crunch"),
            ("День Б", "leg-press db-shoulder-press cable-row hammer-curl"),
            ("День В", "romanian-deadlift incline-db-press pull-ups rope-pushdown"),
        ),
        30,
        Style.FULL_BODY,
    ),
)

_BY_ID = {program.id: program for program in CATALOG}


def get_catalog_program(program_id: str) -> CatalogProgram | None:
    return _BY_ID.get(program_id)


def _level_index(experience: Experience | None) -> int:
    return _LEVELS.index(experience) if experience is not None else 1


def program_fit(
    program: CatalogProgram,
    profile: ProfileEntity,
    days_per_week: int | None = None,
    style: Style | None = None,
) -> Fit:
    """How well a program suits the user.

    `days_per_week` overrides the answer and `style` is the split of the history, if any.
    """
    reasons = []
    score = 0
    if style is not None and program.style == style:
        score += _STYLE_POINTS
        reasons.append("history")
    days = days_per_week or profile.days_per_week
    if days is not None:
        gap = program.days_per_week - days
        score += _DAYS_POINTS.get(abs(gap), 0)
        if gap > 0:  # a program with more days than there is time for is the worse miss
            score -= _EXTRA_DAY_PENALTY * gap
        if gap == 0:
            reasons.append("days")
    else:
        score += _DAYS_POINTS[1]
    level = _level_index(profile.experience)
    if program.level_from <= level <= program.level_to:
        score += _LEVEL_POINTS
        reasons.append("level")
    elif level < program.level_from:
        score -= _LEVEL_POINTS  # too hard to start with
    else:
        score += _LEVEL_POINTS // 3
    if profile.goal is None or profile.goal in program.goals:
        score += _GOAL_POINTS
        if profile.goal is not None:
            reasons.append("goal")
    else:
        score += _GOAL_POINTS // 4
    if profile.minutes is None:
        score += _TIME_POINTS
    elif program.minutes <= profile.minutes + _SPARE_MINUTES:
        # A program far shorter than the time there is leaves it unused.
        if profile.minutes - program.minutes <= _UNUSED_MINUTES:
            score += _TIME_POINTS
            reasons.append("time")
        else:
            score += _TIME_POINTS // 2
    return Fit(max(0, round(score * 100 / _BEST)), tuple(reasons))


def _parse(token: str, program: CatalogProgram) -> TemplateExercise:
    slug, _, own = token.partition("@")
    if own:
        sets, low, high = (int(x) for x in own.split("-"))
        return TemplateExercise(slug, sets, low, high, program.progression, True)
    return TemplateExercise(
        slug, program.sets, program.reps_low, program.reps_high, program.progression, False
    )


def build_catalog_program(
    program: CatalogProgram,
    profile: ProfileEntity,
    cautions: Iterable[Area],
    excluded: Iterable[Area],
    library: Mapping[str, ExerciseEntity],
) -> Template:
    """The program with the user's cautions and the time they have taken into account."""
    areas = set(cautions) | set(excluded)
    days = []
    for name, line in program.days:
        own = {token.partition("@")[0]: token for token in line.split()}
        slugs, changes = adapt_day(list(own), False, areas, excluded, library, profile.minutes)
        rows = tuple(_parse(own.get(s, s), program) for s in slugs)
        days.append(TemplateDay(name, rows, tuple(changes)))
    return Template(
        program.name,
        program.sets,
        program.reps_low,
        program.reps_high,
        program.progression,
        tuple(days),
    )
