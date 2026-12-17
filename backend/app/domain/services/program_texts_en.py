"""English names and texts of the ready programs (the catalogue and the templates).

The Russian text stays in the catalogue itself; this is what the app shows to a user whose
language is English. A name that is not here is shown as it is.
"""

from dataclasses import replace

from app.domain.services.program_catalog import CATALOG, CatalogProgram
from app.domain.services.program_templates import Template

# id -> (name, tagline, why)
CATALOG_EN: dict[str, tuple[str, str, str]] = {
    "full2": (
        "Full Body, 2 days",
        "Full Body: the whole body in a session, two sessions a week",
        "The minimum that really moves you forward: according to research, even two sessions a "
        "week with work close to failure give growth. Handy when you cannot plan your days.",
    ),
    "full2_short": (
        "Full Body, 2 days: short",
        "The whole body in 35-40 minutes: four exercises a session, only the main ones",
        "For those short on time: four compound exercises in every session and as little extra "
        "as possible. Reviews of training when time is short advise exactly this: compound "
        "exercises and at least 4 sets per muscle a week.",
    ),
    "full2_upper": (
        "Full Body, 2 days: upper body focus",
        "The whole body twice a week, with more volume for chest, back, shoulders and arms",
        "The legs get one main exercise a session, while the upper body gets more sets. Fits if "
        "you want to bring up the upper body and the legs are fine with less volume.",
    ),
    "full2_lower": (
        "Full Body, 2 days: legs and glutes focus",
        "The whole body twice a week, with more volume for legs and glutes",
        "Every session starts with legs and glutes, and the upper body gets two or three "
        "exercises. Fits if legs and glutes are your priority.",
    ),
    "full3": (
        "Full Body, 3 days",
        "Three whole-body sessions every other day: the clearest start (Full Body 3x/week)",
        "Full Body means the whole body works in every session, each muscle three times a week. "
        "Meta-analyses show that with equal volume 'whole body' and splits give similar growth, "
        "so choose by your schedule. For a beginner this is the simplest option.",
    ),
    "linear": (
        "Linear progression 3x5",
        "Like StrongLifts and Starting Strength: the basics and more weight every session",
        "The classic strength programs (Starting Strength, StrongLifts 5x5): squat, presses and "
        "rows with an increase every workout. Strength grows fastest for a beginner. When the "
        "increases stall, it is time to change the program.",
    ),
    "home": (
        "Home: dumbbells and body weight",
        "For home or a gym without machines: dumbbells, push-ups, pull-ups",
        "Everything is done with dumbbells and your own weight. Weight goes up in small steps, "
        "and when the dumbbells run out, add reps. Muscle growth from light weight is the same "
        "if the sets go close to failure.",
    ),
    "upper-lower": (
        "Upper/Lower, 4 days",
        "Upper and lower: two days for the upper body, two for the lower, each muscle twice a week",
        "Schoenfeld's research: muscles do better working at least twice a week. Upper/Lower "
        "gives this with four sessions and leaves time to rest. It suits those who already "
        "know the basics.",
    ),
    "power-size": (
        "PHUL, 4 days",
        "Power Hypertrophy Upper Lower: two heavy days for strength and two for size",
        "Heavy basic sets of 3-5 reps build strength, and lighter sets of 8-12 build size. "
        "Each muscle works twice a week in two different modes. You need confident technique "
        "in the basic exercises.",
    ),
    "ppl": (
        "PPL, 6 days",
        "Push/Pull/Legs: pushing, pulling and legs, two rounds a week",
        "A popular scheme for the experienced: pushing, pulling and legs in turn, two rounds. "
        "Each muscle twice a week and the volume is large: it suits you if you have the time "
        "and the strength to recover. If you cannot rest enough, take Upper/Lower.",
    ),
    "five-day": (
        "Upper/Lower + PPL, 5 days",
        "Upper, lower, then Push, Pull, Legs: five days",
        "A hybrid loved by the experienced: two heavy days for strength and three for volume. "
        "Each muscle works twice and one day a week is free.",
    ),
    "bro": (
        "Bro Split, 5 days",
        "The classic split: chest, back, legs, shoulders, arms, one day per group",
        "The gym classic: one group a day. The downside, according to research, is that each "
        "muscle works once a week, and twice is better. If you like this format, keep the volume "
        "of that day high; otherwise take Upper/Lower.",
    ),
    "express": (
        "Minimum: Full Body in 30 minutes",
        "Three short days: four exercises of two sets",
        "When time is short: according to 2024 reviews, even one or two working sets per group "
        "a week give a noticeable result if you go close to failure. Better short but regular.",
    ),
}

_DAYS = {
    "День А": "Day A",
    "День Б": "Day B",
    "День В": "Day C",
    "Верх 1": "Upper 1",
    "Низ 1": "Lower 1",
    "Верх 2": "Upper 2",
    "Низ 2": "Lower 2",
}

_TEMPLATES = {
    "Full Body, 2 дня": "Full Body, 2 days",
    "Full Body, 3 дня": "Full Body, 3 days",
    "Upper/Lower, 4 дня": "Upper/Lower, 4 days",
}


def day_name(name: str, language: str) -> str:
    return _DAYS.get(name, name) if language == "en" else name


def program_name(name: str, language: str) -> str:
    return _TEMPLATES.get(name, name) if language == "en" else name


def catalog_program(program: CatalogProgram, language: str) -> CatalogProgram:
    """The program with the texts of the language (the Russian ones stay for Russian)."""
    texts = CATALOG_EN.get(program.id)
    if language != "en" or texts is None:
        return program
    name, tagline, why = texts
    return replace(program, name=name, tagline=tagline, why=why)


def template(source: Template, language: str) -> Template:
    """The template with the name and the day names of the language."""
    if language != "en":
        return source
    return replace(
        source,
        name=_TEMPLATES.get(source.name, source.name),
        days=tuple(replace(day, name=day_name(day.name, language)) for day in source.days),
    )


def russian_name(name: str) -> str:
    """A program or day name of either language as the Russian one (to compare them)."""
    names = {english: russian for russian, english in {**_DAYS, **_TEMPLATES}.items()}
    names.update(
        {texts[0]: program.name for program in CATALOG for texts in [CATALOG_EN[program.id]]}
    )
    return names.get(name, name)
