import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal

from app.domain.entities.exercise import ExerciseEntity
from app.domain.entities.suggestion import NewSuggestionEntity
from app.domain.entities.workout import HistoryEntry
from app.domain.interfaces.program_repository import IProgramRepository
from app.domain.interfaces.suggestion_repository import ISuggestionRepository
from app.domain.interfaces.unit_of_work import IUnitOfWork
from app.engine.config import ENGINE_VERSION, EngineConfig
from app.engine.sets import working_weight
from app.engine.suggest import default_target, suggest
from app.engine.types import (
    Addons,
    BreakReason,
    Facts,
    Kind,
    Session,
    SetFact,
    Suggestion,
    Target,
)

# How much history the journal keeps with a suggestion; the rules look no further.
_JOURNAL_SESSIONS = 8


@dataclass(frozen=True)
class ExerciseSuggestion:
    decision: Suggestion
    previous_weight: Decimal | None  # the working weight of the last workout
    journal_id: int | None = None


def map_history_to_sessions(history: list[HistoryEntry]) -> tuple[Session, ...]:
    """History comes newest first; the engine reads it oldest first."""
    return tuple(
        Session(
            entry.performed_on,
            tuple(SetFact(Kind(s.type), s.weight, s.reps, s.reps_in_reserve) for s in entry.sets),
        )
        for entry in reversed(history)
    )


class SuggestExercise:
    def __init__(
        self,
        journal: ISuggestionRepository,
        programs: IProgramRepository,
        uow: IUnitOfWork,
        config: EngineConfig,
    ) -> None:
        self._journal = journal
        self._programs = programs
        self._uow = uow
        self._config = config

    async def _record(self, user_id: int, exercise_id: int, facts: Facts, made: Suggestion) -> int:
        # Decimals and dates become strings: the journal is read by people and scripts.
        stored_facts = json.loads(
            json.dumps(
                {
                    "history": [asdict(s) for s in facts.history[-_JOURNAL_SESSIONS:]],
                    "target": asdict(facts.target),
                    "step": facts.step,
                    "break_reason": facts.break_reason,
                    "addons": asdict(facts.addons),
                    "muscle_days": facts.muscle_days[-30:],
                    "unwell_days": facts.unwell_days[-8:],
                },
                default=str,
            )
        )
        decision = json.loads(json.dumps(asdict(made), default=str))
        key_source = json.dumps([ENGINE_VERSION, stored_facts, decision["weight"]], sort_keys=True)
        journal_id, added = await self._journal.add_if_new(
            NewSuggestionEntity(
                user_id=user_id,
                exercise_id=exercise_id,
                engine_version=ENGINE_VERSION,
                facts=stored_facts | {"today": facts.today.isoformat()},
                decision=decision,
                key=hashlib.sha256(key_source.encode()).hexdigest(),
            )
        )
        if added:
            await self._uow.commit()
        return journal_id

    async def execute(
        self,
        user_id: int,
        exercise: ExerciseEntity,
        step: Decimal,
        history: list[HistoryEntry],
        muscle_days: list[date],
        today: date,
        *,
        unwell_days: list[date],
        target: Target | None = None,
        break_reason: BreakReason = BreakReason.REST,
        addons: Addons | None = None,
    ) -> ExerciseSuggestion:
        sessions = map_history_to_sessions(history)
        if target is None:
            plan = await self._programs.find_plan(user_id, exercise.id)
            target = (
                default_target(sessions, exercise.is_compound, self._config)
                if plan is None
                else Target(plan.scheme, plan.sets, plan.reps_low, plan.reps_high, plan.progression)
            )
        facts = Facts(
            sessions,
            target,
            step,
            today,
            break_reason=break_reason,
            addons=addons or Addons(),
            muscle_days=tuple(muscle_days),
            unwell_days=tuple(unwell_days),
        )
        made = suggest(facts, self._config)
        if made.weight is None:
            return ExerciseSuggestion(made, None)
        journal_id = await self._record(user_id, exercise.id, facts, made)
        return ExerciseSuggestion(made, working_weight(sessions[-1], target.scheme), journal_id)
