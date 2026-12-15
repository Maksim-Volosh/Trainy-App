from pydantic import BaseModel

from app.api.schemas.program import AdjustmentData, map_adjustment_to_data
from app.application.use_cases.program_from_template import CatalogItem, ProgramPreview


class TemplateExerciseData(BaseModel):
    exercise_id: int
    name: str
    sets: int
    reps_low: int
    reps_high: int


class TemplateDayData(BaseModel):
    name: str
    minutes: int
    exercises: list[TemplateExerciseData]


class TemplatePreviewResponse(BaseModel):
    name: str
    days: list[TemplateDayData]
    adjustments: list[AdjustmentData]


class CatalogProgramResponse(BaseModel):
    id: str
    name: str
    tagline: str
    why: str
    days_per_week: int
    level_from: int  # 0 — from scratch, 1 — a year, 2 — one to three, 3 — over three
    sets: int
    reps_low: int
    reps_high: int
    fit: int
    reasons: list[str]
    is_current: bool  # the active program, untouched
    days: list[TemplateDayData]
    adjustments: list[AdjustmentData]


def map_preview_to_response(preview: ProgramPreview) -> TemplatePreviewResponse:
    return TemplatePreviewResponse(
        name=preview.name,
        days=[
            TemplateDayData(
                name=day.name,
                minutes=day.minutes,
                exercises=[
                    TemplateExerciseData(
                        exercise_id=row.exercise.id,
                        name=row.exercise.name,
                        sets=row.plan.sets,
                        reps_low=row.plan.reps_low,
                        reps_high=row.plan.reps_high,
                    )
                    for row in day.exercises
                ],
            )
            for day in preview.days
        ],
        adjustments=[map_adjustment_to_data(a) for a in preview.adjustments],
    )


def map_catalog_item_to_response(item: CatalogItem) -> CatalogProgramResponse:
    program = item.program
    return CatalogProgramResponse(
        id=program.id,
        name=program.name,
        tagline=program.tagline,
        why=program.why,
        days_per_week=program.days_per_week,
        level_from=program.level_from,
        sets=program.sets,
        reps_low=program.reps_low,
        reps_high=program.reps_high,
        fit=item.fit.score,
        reasons=list(item.fit.reasons),
        is_current=item.is_current,
        days=map_preview_to_response(item.preview).days,
        adjustments=[map_adjustment_to_data(a) for a in item.preview.adjustments],
    )
