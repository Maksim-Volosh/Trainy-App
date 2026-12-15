"""Is a program of the user enough, and what would make it better."""

from dataclasses import dataclass

from app.application.services.workout_view import RestRules
from app.domain.entities.exercise import ExerciseEntity
from app.domain.entities.preferences import UserSettingsEntity
from app.domain.entities.program import ProgramEntity
from app.domain.exceptions import ProgramNotFoundError
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.interfaces.preferences_repository import IPreferencesRepository
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.services.program_analysis import Analysis, analyze
from app.domain.services.program_norms import ProgramNorms
from app.engine.config import EngineConfig
from app.engine.day_plan import DayItem, estimate_minutes


@dataclass(frozen=True)
class ProgramAnalysisResult:
    analysis: Analysis
    minutes: dict[str, int]  # of each day by its name
    budget_minutes: int | None  # what the user said


class AnalyzeProgram:
    def __init__(
        self,
        preferences: IPreferencesRepository,
        exercises: IExerciseRepository,
        programs: IProgramRepository,
        rest_rules: RestRules,
        norms: ProgramNorms,
        config: EngineConfig,
    ) -> None:
        self._preferences = preferences
        self._exercises = exercises
        self._programs = programs
        self._rest_rules = rest_rules
        self._norms = norms
        self._config = config

    def _day_minutes(
        self,
        program: ProgramEntity,
        exercises: dict[int, ExerciseEntity],
        settings: UserSettingsEntity,
    ) -> dict[str, int]:
        minutes: dict[str, int] = {}
        for day in program.days:
            items = []
            for position, row in enumerate(day.exercises):
                exercise = exercises.get(row.plan.exercise_id)
                if exercise is None:
                    continue
                items.append(
                    DayItem(
                        position,
                        row.plan.sets,
                        self._rest_rules.working(
                            row.plan.rest_seconds, exercise.is_compound, settings
                        ),
                        0,
                        exercise.is_compound,
                        None,
                        exercise.primary_muscles,
                        exercise.secondary_muscles,
                    )
                )
            minutes[day.name] = estimate_minutes(items, self._config)
        return minutes

    async def execute(self, user_id: int, program_id: int) -> ProgramAnalysisResult:
        program = await self._programs.get(program_id, user_id)
        if program is None:
            raise ProgramNotFoundError
        profile = await self._preferences.get_profile(user_id)
        coach = await self._preferences.get_coach(user_id)
        settings = await self._preferences.get_settings(user_id)
        exercises = {e.id: e for e in await self._exercises.search(user_id, "", None, None)}
        minutes = self._day_minutes(program, exercises, settings)
        analysis = analyze(
            program,
            exercises,
            profile.experience,
            coach.accents,
            self._norms,
            profile.days_per_week,
            minutes,
            profile.minutes,
        )
        return ProgramAnalysisResult(analysis, minutes, profile.minutes)
