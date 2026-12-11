from pydantic import BaseModel

from app.application.use_cases.program_from_template import ProgramPreview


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
    )
