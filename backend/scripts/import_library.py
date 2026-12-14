# ruff: noqa: E501
"""Import an exercise list (markdown: # group, ## exercise, ### Техника/Ошибки/Советы) into the library.

Usage, from backend/:
    python scripts/import_library.py <exercises.md>            # dry run, prints the plan
    python scripts/import_library.py <exercises.md> --apply    # writes to the database in .env

The texts are not part of the repository: the file stays on the owner's computer.
Library exercises already in the database are renamed to the titles of RENAMES and get the new
texts; the rest are added. Rubber-band exercises are skipped, cardio is added but hidden.
Running it again changes nothing.
"""

import argparse
import asyncio
import hashlib
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from sqlalchemy import insert, select, update  # noqa: E402
from sqlalchemy.ext.asyncio import create_async_engine  # noqa: E402

from app.core.config import Settings  # noqa: E402
from app.domain.services.search_text import (  # noqa: E402
    build_search_text,
    normalize_search_text,
)
from app.infrastructure.models.exercise import ExerciseModel  # noqa: E402

SECTIONS = {"Техника выполнения": "steps", "Частые ошибки": "mistakes", "Советы": "tips"}
GROUP_MUSCLE = {
    "Грудь": "chest",
    "Спина": "lats",
    "Ноги": "quadriceps",
    "Плечи": "front_delt",
    "Бицепс": "biceps",
    "Трицепс": "triceps",
    "Ягодицы": "glutes",
    "Пресс": "abs",
    "Предплечья": None,
    "Икры": "calves",
}

# The library exercises of the first version and their titles in the list. Missing slugs keep
# their own name and the texts written for them.
RENAMES: dict[str, str] = {
    "bench-press": "Жим штанги лежа",
    "incline-bench-press": "Жим штанги лежа на наклонной скамье",
    "decline-bench-press": "Жим штанги лежа на наклонной скамье (головой вниз)",
    "close-grip-bench": "Жим штанги лежа узким хватом",
    "db-bench-press": "Жим гантелей лежа",
    "incline-db-press": "Жим гантелей лежа на наклонной скамье",
    "decline-db-press": "Жим гантелей лежа на наклонной скамье (головой вниз)",
    "machine-chest-press": "Жим лежа в тренажере",
    "hammer-incline-press": "Жим на наклонной скамье в тренажере",
    "hammer-decline-press": "Жим на наклонной скамье в тренажере (головой вниз)",
    "smith-bench-press": "Жим лежа в машине Смита",
    "smith-incline-press": "Жим лежа на наклонной скамье в машине Смита",
    "dips-chest": "Отжимания на брусьях",
    "push-ups": "Отжимания от пола",
    "db-fly": "Разведения гантелей лежа",
    "incline-db-fly": "Разведения гантелей на наклонной скамье",
    "pec-deck": "Сведение рук в тренажере бабочка",
    "cable-crossover": "Сведение рук в верхнем кроссовере",
    "pull-ups": "Подтягивания",
    "chin-ups": "Подтягивания обратным хватом",
    "assisted-pull-ups": "Подтягивания с поддержкой",
    "lat-pulldown": "Тяга верхнего блока",
    "close-pulldown": "Тяга верхнего блока с V-рукояткой",
    "machine-pulldown": "Тяга верхнего блока в тренажере",
    "straight-arm-pulldown": "Пуловер в блочном тренажере на прямых руках",
    "db-pullover": "Пуловер с гантелью",
    "barbell-row": "Тяга штанги в наклоне",
    "tbar-row": "Тяга Т-грифа в тренажере",
    "db-row": "Тяга гантели одной рукой в наклоне",
    "incline-db-row": "Тяга гантелей на наклонной скамье",
    "cable-row": "Тяга нижнего блока сидя",
    "hammer-row": "Тяга в тренажере сидя",
    "face-pull": "Протяжка к лицу с канатом стоя в кроссовере",
    "barbell-shrug": "Шраги со штангой",
    "db-shrug": "Шраги с гантелями",
    "ohp": "Жим штанги над головой стоя",
    "seated-bb-press": "Жим штанги сидя над головой",
    "db-shoulder-press": "Жим гантелей на плечи сидя",
    "arnold-press": "Жим Арнольда",
    "machine-shoulder-press": "Жим на плечи сидя в тренажере",
    "smith-shoulder-press": "Жим на плечи в машине Смита",
    "upright-row": "Тяга штанги к подбородку",
    "db-lateral-raise": "Подъемы гантелей в стороны стоя",
    "cable-lateral-raise": "Подъем одной руки в сторону в кроссовере",
    "machine-lateral-raise": "Подъемы рук в стороны в тренажере",
    "front-db-raise": "Подъемы гантелей перед собой",
    "rear-db-raise": "Разведения на задние дельты с гантелями",
    "rear-machine-fly": "Обратные разведения сидя в тренажере",
    "barbell-curl": "Подъем штанги на бицепс",
    "ez-curl": "Подъем EZ-штанги на бицепс",
    "db-curl": "Подъем гантелей на бицепс",
    "incline-db-curl": "Поочередные сгибания на бицепс на наклонной скамье",
    "hammer-curl": "Молотковые сгибания с гантелями",
    "preacher-curl": "Подъем штанги на бицепс на скамье Скотта",
    "db-preacher-curl": "Подъем гантели на бицепс на скамье Скотта",
    "concentration-curl": "Концентрированные сгибания с гантелью",
    "cable-curl": "Подъем на бицепс в блочном тренажере",
    "machine-curl": "Сгибания на бицепс в тренажере",
    "rope-pushdown": "Разгибания на трицепс с канатом",
    "bar-pushdown": "Разгибания рук на блоке",
    "overhead-rope-extension": "Разгибания на трицепс в верхнем блоке над головой",
    "skull-crusher": "Французский жим лежа со штангой",
    "db-overhead-extension": "Разгибания над головой на наклонной скамье с гантелями",
    "kickback": "Разгибания рук с гантелью в наклоне",
    "bench-dips": "Обратные отжимания от скамьи",
    "squat": "Приседания со штангой на спине",
    "front-squat": "Фронтальные приседания со штангой",
    "smith-squat": "Приседания в машине Смита",
    "hack-squat": "Гакк-приседания",
    "leg-press": "Жим ногами под углом 45 градусов",
    "leg-press-machine": "Жим ногами сидя в тренажере",
    "goblet-squat": "Приседания с гантелями",
    "db-lunge": "Выпады с гантелями",
    "bulgarian-split-squat": "Болгарские приседания с гантелями",
    "step-up": "Зашагивания на платформу с гантелями",
    "leg-extension": "Разгибания ног в тренажере",
    "deadlift": "Становая тяга со штангой",
    "romanian-deadlift": "Румынская становая тяга",
    "db-romanian-deadlift": "Румынская становая тяга с гантелями",
    "sumo-deadlift": "Становая тяга сумо",
    "hip-thrust": "Ягодичный мостик со штангой",
    "good-morning": "Наклоны со штангой на плечах",
    "back-extension": "Гиперэкстензия",
    "glute-kickback": "Махи ногой назад в блочном тренажере",
    "lying-leg-curl": "Сгибания ног лежа в тренажере",
    "seated-leg-curl": "Сгибания ног сидя в тренажере",
    "hip-abduction": "Отведение бедер сидя в тренажере",
    "hip-adduction": "Приведение бедер сидя в тренажере",
    "standing-calf-raise": "Подъемы на носки стоя в тренажере",
    "seated-calf-raise": "Подъемы на носки сидя в тренажере",
    "leg-press-calf-raise": "Подъемы на носки в тренажере для жима ног",
    "crunch": "Скручивания",
    "cable-crunch": "Скручивания на коленях в блочном тренажере",
    "machine-crunch": "Скручивания в тренажере сидя",
    "hanging-leg-raise": "Подъемы ног в висе",
    "ab-rollout": "Прокат ролика",
    "plank": "Планка",
    "russian-twist": "Русские скручивания с гантелью",
}

BAND = re.compile(r"резинов|эспандер|\bлент(?:ой|ы|а|у)\b", re.I)
CARDIO = re.compile(
    r"^(?:бег |ходьба на |ходьба на степпере|велотренажер|горизонтальный велотренажер|"
    r"эллиптический|степпер|прыжки|гребля|лыжный эргометр|велосипед лежа|берпи|"
    r"упражнение на ручном велотренажере|упражнения с канатами)",
    re.I,
)


@dataclass
class Entry:
    title: str
    groups: list[str] = field(default_factory=list)
    steps: list[str] = field(default_factory=list)
    mistakes: list[str] = field(default_factory=list)
    tips: list[str] = field(default_factory=list)


def parse(path: Path) -> list[Entry]:
    """The unique exercises in the order of the file; the groups an exercise was listed in."""
    entries: dict[str, Entry] = {}
    group = current = section = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            group = line[2:].strip()
        elif line.startswith("## "):
            title = line[3:].strip()
            current = entries.setdefault(title, Entry(title))
            if group and group not in current.groups:
                current.groups.append(group)
            section = None
            fresh = not (current.steps or current.mistakes or current.tips)
            current = current if fresh else Entry(title)  # a repeat: keep the first texts
        elif line.startswith("### "):
            section = SECTIONS.get(line[4:].strip())
        elif current and section and line.strip():
            text = re.sub(r"^(\d+\.\s+|-\s+)", "", line.strip())
            getattr(current, section).append(text)
    return list(entries.values())


@dataclass
class Props:
    equipment: str
    movement: str
    compound: bool
    weight_type: str
    step: Decimal
    primary: list[str]
    secondary: list[str]


def _has(title: str, pattern: str) -> bool:
    return re.search(pattern, title, re.I) is not None


def equipment_of(title: str) -> str:
    if _has(title, r"с поддержкой") and _has(title, r"подтягивани|отжимани|брусьях"):
        return "machine"
    if _has(title, r"на мине|армейский жим стоя|французский жим на наклонной"):
        return "barbell"
    if _has(title, r"молотков|зоттмана|скотта") and not _has(
        title, r"штанг|ez|тренажер|блок|канат|кроссовер"
    ):
        return "dumbbell"
    if _has(title, r"поочередные (?:молотковые )?сгибания на наклонной"):
        return "dumbbell"
    if _has(title, r"смита"):
        return "smith"
    if _has(title, r"кроссовер|блок|канат|блочн"):
        return "cable"
    if _has(title, r"тренажер|гакк|жим ногами|гравитрон|жим носками"):
        return "machine"
    if _has(title, r"штанг|EZ|т-гриф|лэндмайн|v-гриф"):
        return "barbell"
    if _has(title, r"гантел"):
        return "dumbbell"
    if _has(title, r"ролик|фитбол|bosu|медицинск|колес"):
        return "other"
    return "bodyweight"


def movement_of(title: str, groups: list[str]) -> str:
    t = title.lower()
    if _has(t, r"шраг"):
        return "other"
    if _has(t, r"прямыми руками|прямых руках"):
        return "vertical_pull"
    if _has(
        t,
        r"разведени\w* ног|супермен|удержание гиперэкстензии|поочередный подъем противоположных|разгибания спины",
    ):
        return "other"
    is_abs = "пресс" in groups[0].lower() or _has(
        t, r"скручиван|планк|подъем(?:ы)? (?:прямых )?ног|подъем туловища|ролик|колес"
    )
    if is_abs and not _has(t, r"тяга|жим|мостик"):
        return "abs"
    if _has(t, r"жим ногами|присед|выпад|зашагив|гакк|сисси|трастер|пистолет"):
        return "squat"
    if _has(t, r"подъем штанги перед собой"):
        return "raise"
    if _has(t, r"тяга к подбородку|к подбородку"):
        return "raise"
    if _has(
        t,
        r"становая|румынск|мостик|ягодичный мост|гуд морнинг|наклоны (?:сидя )?со штангой|гиперэкстензия|протяжка между|толчки бедрами",
    ):
        return "hip_hinge"
    if _has(
        t,
        r"махи ногой|отведение (?:ноги|бедр)|приведение|сгибани[яе] ног|разгибани[яе] ног|разгибание бедра|подъемы? на нос(?:ки|ок)|жим носками|отведение бедра",
    ):
        return "leg_isolation"
    if _has(
        t,
        r"сгибани[яе] на бицепс|на бицепс|молотков|сгибания зоттмана|концентрированн|скотта|подъем (?:ez-)?(?:штанги|гантел\w+) на бицепс",
    ):
        return "elbow_flexion"
    if _has(
        t,
        r"разгибани[яе] .*трицепс|французск|разгибани[яе] (?:одной )?рук|обратные отжимания|отжимания в тренажере сидя|трицепс",
    ):
        return "elbow_extension"
    if _has(
        t,
        r"подтягивани|тяга верхнего|тяга сверху|высокая тяга|пуловер|тяга каната сверху|жим вниз|жим каната вниз",
    ):
        return "vertical_pull"
    if _has(t, r"разведени|сведени") and not _has(t, r"обратн|задн"):
        return "fly"
    if _has(
        t,
        r"обратн\w+ разведен|задн\w+ дельт|подъемы? .*(?:в стороны|перед собой)|подъем штанги перед|махи|подъем одной руки|протяжка к лицу|y-подъем",
    ):
        return "raise"
    if _has(t, r"над головой|на плечи|армейск|арнольд|лэндмайн|из-за головы|швунг|жим сидя"):
        return "vertical_press"
    if _has(t, r"отжимани|жим"):
        return "horizontal_press"
    if _has(t, r"тяга|гребл"):
        return "horizontal_pull"
    if _has(t, r"шраг"):
        return "other"
    return "other"


def muscles_of(title: str, groups: list[str], movement: str) -> tuple[list[str], list[str]]:
    t = title.lower()
    base = GROUP_MUSCLE[groups[0]]
    if _has(
        t,
        r"супермен|удержание гиперэкстензии|поочередный подъем противоположных|разгибания спины|разведени\w* ног",
    ):
        return (["glutes"] if _has(t, r"разведени\w* ног") else []), []
    if movement == "horizontal_press":
        if _has(t, r"узким хватом|обратные отжимания|трицепс"):
            return ["triceps"], ["chest", "front_delt"]
        return ["chest"], ["triceps", "front_delt"]
    if movement == "vertical_press":
        if _has(t, r"отжимания на брусьях"):
            return ["triceps"], ["chest", "front_delt"]
        return ["front_delt"], ["side_delt", "triceps"]
    if movement == "fly":
        return ["chest"], ["front_delt"]
    if movement == "vertical_pull":
        if _has(t, r"пуловер"):
            return ["lats"], ["chest", "triceps"]
        return ["lats"], ["biceps", "upper_back"]
    if movement == "horizontal_pull":
        if _has(t, r"к лицу|задн"):
            return ["rear_delt"], ["upper_back"]
        return ["upper_back"], ["lats", "biceps", "rear_delt"]
    if movement == "raise":
        if _has(t, r"задн|обратн|к лицу|на заднюю"):
            return ["rear_delt"], ["upper_back"]
        if _has(t, r"перед собой|фронтальн|подъем штанги перед"):
            return ["front_delt"], []
        return ["side_delt"], []
    if movement == "elbow_flexion":
        return ["biceps"], []
    if movement == "elbow_extension":
        return ["triceps"], []
    if movement == "squat":
        if _has(t, r"ягодичн|жим ногами.*широк|сумо|реверанс"):
            return ["quadriceps"], ["glutes", "hamstrings", "adductors"]
        return ["quadriceps"], ["glutes", "hamstrings"]
    if movement == "hip_hinge":
        if _has(t, r"румынск|наклоны|гиперэкстензия|гуд морнинг"):
            return ["hamstrings"], ["glutes"]
        return ["glutes"], ["hamstrings"]
    if movement == "leg_isolation":
        if _has(t, r"носк|носок"):
            return ["calves"], []
        if _has(t, r"сгибани[яе] ног"):
            return ["hamstrings"], []
        if _has(t, r"разгибани[яе] ног"):
            return ["quadriceps"], []
        if _has(t, r"приведени"):
            return ["adductors"], []
        return ["glutes"], []
    if movement == "abs":
        return ["abs"], []
    if _has(t, r"шраг"):
        return ["upper_back"], []
    return ([base] if base else []), []


def props_of(entry: Entry) -> Props:
    title = entry.title
    equipment = equipment_of(title)
    movement = movement_of(title, entry.groups)
    primary, secondary = muscles_of(title, entry.groups, movement)
    compound = movement in {
        "horizontal_press",
        "vertical_press",
        "horizontal_pull",
        "vertical_pull",
        "squat",
        "hip_hinge",
    } and not _has(title, r"разведен|сведен|пуловер|протяжка к лицу|прямых руках|супермен")
    if equipment == "dumbbell":
        weight_type = "per_dumbbell"
    elif equipment == "machine" and _has(title, r"с поддержкой|гравитрон"):
        weight_type = "assisted"
    elif equipment in {"bodyweight", "other"}:
        weight_type = "added"
    else:
        weight_type = "total"
    step = Decimal("5") if equipment in {"machine", "cable"} else Decimal("2.5")
    return Props(equipment, movement, compound, weight_type, step, primary, secondary)


def slug_of(title: str) -> str:
    return "g-" + hashlib.md5(title.encode()).hexdigest()[:10]


def plan(entries: list[Entry]) -> tuple[list[Entry], list[Entry], list[Entry]]:
    """(to add, hidden among them, skipped bands)."""
    claimed = set(RENAMES.values())
    skipped = [e for e in entries if BAND.search(e.title)]
    kept = [e for e in entries if not BAND.search(e.title)]
    new = [e for e in kept if e.title not in claimed]
    hidden = [e for e in new if CARDIO.search(e.title)]
    return new, hidden, skipped


async def apply(entries: list[Entry]) -> None:
    by_title = {e.title: e for e in entries}
    missing = [title for title in RENAMES.values() if title not in by_title]
    if missing:
        raise SystemExit(f"Titles of RENAMES not in the list: {missing}")
    engine = create_async_engine(Settings().database_url)
    added = renamed = 0
    async with engine.begin() as connection:
        rows = (
            await connection.execute(select(ExerciseModel).where(ExerciseModel.owner_id.is_(None)))
        ).all()
        by_slug = {row.slug: row for row in rows}
        by_key = {row.name_key: row for row in rows}
        for slug, title in RENAMES.items():
            row = by_slug.get(slug)
            if row is None:
                continue
            entry = by_title[title]
            synonyms = list(row.synonyms)
            if row.name_ru != title and row.name_ru not in synonyms:
                synonyms.append(row.name_ru)
            await connection.execute(
                update(ExerciseModel)
                .where(ExerciseModel.id == row.id)
                .values(
                    name_ru=title,
                    name_key=normalize_search_text(title),
                    synonyms=synonyms,
                    search_text=build_search_text(title, row.name_en, synonyms),
                    technique=entry.steps,
                    technique_mistakes=entry.mistakes,
                    technique_tips=entry.tips,
                )
            )
            renamed += 1
        new, hidden, _ = plan(entries)
        hidden_titles = {e.title for e in hidden}
        for entry in new:
            key = normalize_search_text(entry.title)
            if key in by_key:
                continue
            p = props_of(entry)
            await connection.execute(
                insert(ExerciseModel).values(
                    owner_id=None,
                    slug=slug_of(entry.title),
                    name_ru=entry.title,
                    name_en=None,
                    synonyms=[],
                    name_key=key,
                    search_text=build_search_text(entry.title, None, []),
                    primary_muscles=p.primary,
                    secondary_muscles=p.secondary,
                    equipment=p.equipment,
                    movement_type=p.movement,
                    is_compound=p.compound,
                    weight_type=p.weight_type,
                    step=p.step,
                    images=[],
                    technique=entry.steps,
                    technique_mistakes=entry.mistakes,
                    technique_tips=entry.tips,
                    hidden=entry.title in hidden_titles,
                )
            )
            added += 1
    await engine.dispose()
    print(f"renamed {renamed}, added {added}")


def report(entries: list[Entry]) -> None:
    new, hidden, skipped = plan(entries)
    print(
        f"in the list {len(entries)}, bands skipped {len(skipped)}, to add {len(new)} "
        f"(hidden cardio {len(hidden)}), renamed {len(RENAMES)}"
    )
    counts: dict[str, int] = defaultdict(int)
    for entry in new:
        p = props_of(entry)
        counts[f"{p.equipment}/{p.movement}"] += 1
    for key, number in sorted(counts.items()):
        print(f"  {key}: {number}")
    for entry in new:
        p = props_of(entry)
        mark = "H" if entry in hidden else " "
        print(
            f"{mark} {entry.title} | {p.equipment} {p.movement} "
            f"{'C' if p.compound else 'i'} {p.weight_type} {p.primary}+{p.secondary}"
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    entries = parse(args.file)
    if args.apply:
        asyncio.run(apply(entries))
    else:
        report(entries)


if __name__ == "__main__":
    main()
