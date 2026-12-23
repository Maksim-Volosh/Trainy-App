import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal

from app.domain.entities.exercise import Equipment, ExerciseEntity, RecordType
from app.domain.entities.suggestion import NewSuggestionEntity
from app.domain.entities.workout import HistoryEntry
from app.engine.config import ENGINE_VERSION, EngineConfig
from app.engine.sets import counted_sets, observed_step, working_weight
from app.engine.suggest import suggest
from app.engine.types import (
    Addons,
    BreakReason,
    Code,
    Facts,
    Kind,
    PersonalBreak,
    Session,
    SetFact,
    Suggestion,
    Target,
    WeightType,
)

# How much history the journal keeps with a suggestion; the rules look no further.
_JOURNAL_SESSIONS = 8
# Stacks differ from gym to gym; plates and dumbbells go by the library step.
_STACKS = (Equipment.MACHINE, Equipment.CABLE)
# The ordinary course of progression, where saying what comes next makes sense.
_LEADS_ON = (
    Code.ADD_REPS,
    Code.SETS_SHORT,
    Code.PROVEN,
    Code.SECURE_FIRST,
    Code.TOP_REACHED,
    Code.OFF_RANGE,
)


@dataclass(frozen=True)
class ExerciseSuggestion:
    decision: Suggestion
    previous_weight: Decimal | None  # the working weight of the last workout
    next_weight: Decimal | None = None  # what comes after the top of the range is reached
    # For the journal; the use case that starts or finishes a workout stores it.
    entry: NewSuggestionEntity | None = None


def map_history_to_sessions(history: list[HistoryEntry]) -> tuple[Session, ...]:
    """History comes newest first; the engine reads it oldest first."""
    return tuple(
        Session(
            entry.performed_on,
            tuple(SetFact(Kind(s.type), s.weight, s.reps, s.reps_in_reserve) for s in entry.sets),
            entry.imported,
        )
        for entry in reversed(history)
    )


class SuggestExercise:
    """Computes only: reading a suggestion must not write anything."""

    def __init__(self, config: EngineConfig) -> None:
        self._config = config

    def step_for(
        self,
        exercise: ExerciseEntity,
        own_step: Decimal | None,
        weight_type: WeightType,
        history: list[HistoryEntry],
    ) -> Decimal:
        """The one step for the suggestion and for the hints during the workout."""
        if own_step:
            return own_step
        if exercise.equipment not in _STACKS or weight_type != WeightType.TOTAL:
            return exercise.step
        return observed_step(map_history_to_sessions(history), exercise.step)

    def _entry(
        self,
        user_id: int,
        exercise_id: int,
        facts: Facts,
        made: Suggestion,
        step_is_own: bool,
    ) -> NewSuggestionEntity:
        # Decimals and dates become strings: the journal is read by people and scripts.
        stored_facts = json.loads(
            json.dumps(
                {
                    "history": [asdict(s) for s in facts.history[-_JOURNAL_SESSIONS:]],
                    "target": asdict(facts.target),
                    "step": facts.step,
                    "step_is_own": step_is_own,
                    "break_reason": facts.break_reason,
                    "addons": asdict(facts.addons),
                    "muscle_days": facts.muscle_days[-30:],
                    "unwell_days": facts.unwell_days[-8:],
                    "weight_type": facts.weight_type,
                    "felt_easier_last": facts.felt_easier_last,
                    "readiness_low": facts.readiness_low,
                    # Only when set, so the keys of earlier entries stay the same.
                    **({"range_kept": True} if facts.range_kept else {}),
                    **({"even_targets": True} if facts.even_targets else {}),
                    **({"excused_days": facts.excused_days[-8:]} if facts.excused_days else {}),
                    **({"pain_since": facts.pain_since} if facts.pain_since else {}),
                    **({"body": facts.body} if facts.body else {}),
                    **({"light_week": True} if facts.light_week else {}),
                    **({"light_days": facts.light_days[-8:]} if facts.light_days else {}),
                    "personal_break": (
                        None if facts.personal_break is None else asdict(facts.personal_break)
                    ),
                },
                default=str,
            )
        )
        decision = json.loads(json.dumps(asdict(made), default=str))
        key_source = json.dumps([ENGINE_VERSION, stored_facts, decision["weight"]], sort_keys=True)
        return NewSuggestionEntity(
            user_id=user_id,
            exercise_id=exercise_id,
            engine_version=ENGINE_VERSION,
            facts=stored_facts | {"today": facts.today.isoformat()},
            decision=decision,
            key=hashlib.sha256(key_source.encode()).hexdigest(),
        )

    def execute(
        self,
        user_id: int,
        exercise: ExerciseEntity,
        own_step: Decimal | None,
        history: list[HistoryEntry],
        muscle_days: list[date],
        today: date,
        *,
        unwell_days: list[date],
        target: Target,
        weight_type: WeightType,
        break_reason: BreakReason = BreakReason.REST,
        addons: Addons | None = None,
        personal_break: PersonalBreak | None = None,
        felt_easier_last: bool = False,
        readiness_low: bool = False,
        pain: bool = False,
        light_start: Decimal | None = None,
        range_kept: bool = False,
        pain_since: date | None = None,
        body: Decimal | None = None,
        even_targets: bool = False,
        excused_days: list[date] | None = None,
        light_week: bool = False,
        light_floor: Decimal | None = None,
    ) -> ExerciseSuggestion:
        if exercise.record_type != RecordType.WEIGHTED:
            # Time and cardio are only written down: the plan is shown, nothing is advised.
            made = Suggestion(
                None, target.reps_low, target.reps_high, target.sets, target.scheme, (), (), ()
            )
            return ExerciseSuggestion(made, None)
        # Light weeks say nothing about strength, unless the exercise was only done there.
        full = [entry for entry in history if not entry.light_week]
        light_days = tuple(sorted(e.performed_on for e in history if e.light_week))
        sessions = map_history_to_sessions(full or history)
        facts = Facts(
            sessions,
            target,
            self.step_for(exercise, own_step, weight_type, history),
            today,
            break_reason=break_reason,
            addons=addons or Addons(),
            muscle_days=tuple(muscle_days),
            unwell_days=tuple(unwell_days),
            weight_type=WeightType(weight_type),
            personal_break=personal_break,
            felt_easier_last=felt_easier_last,
            readiness_low=readiness_low,
            pain=pain,
            light_start=light_start,
            range_kept=range_kept,
            pain_since=pain_since,
            body=body,
            even_targets=even_targets,
            excused_days=tuple(excused_days or ()) if even_targets else (),
            light_days=light_days if full else (),
            light_week=light_week,
            light_floor=light_floor,
        )
        made = suggest(facts, self._config)
        done = [s for s in sessions if counted_sets(s)]
        if made.weight is None or not done:
            return ExerciseSuggestion(made, None)
        step = self.step_for(exercise, own_step, weight_type, history)
        return ExerciseSuggestion(
            made,
            working_weight(done[-1], target.scheme, target.reps_low, target.reps_high),
            next_weight=made.weight + step if made.main in _LEADS_ON else None,
            entry=self._entry(user_id, exercise.id, facts, made, own_step is not None),
        )
