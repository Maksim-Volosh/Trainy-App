from datetime import date, datetime
from typing import Any

from sqlalchemy import func, literal, select, text, update
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.survey import (
    NewSurveyAnswerEntity,
    SurveyAnswerEntity,
    SurveyState,
    SurveyTarget,
    SurveyTotals,
    SurveyWait,
)
from app.domain.interfaces.survey_repository import ISurveyRepository
from app.infrastructure.models import SurveyAnswerModel, UserModel
from app.infrastructure.repositories.preferences_repository import (
    map_json_to_coach,
    map_json_to_reminder_state,
)


def map_json_to_survey_state(data: dict[str, Any] | None) -> SurveyState:
    data = data or {}
    wait = data.get("survey_wait")
    return SurveyState(
        sent={k: date.fromisoformat(v) for k, v in (data.get("survey_sent") or {}).items()},
        off=bool(data.get("survey_off", False)),
        wait=None
        if not wait
        else SurveyWait(wait["touch"], wait["question"], datetime.fromisoformat(wait["until"])),
    )


def _coach_or_empty() -> Any:
    return func.coalesce(UserModel.coach, literal({}, JSONB))


def map_row_to_answer(model: SurveyAnswerModel, user_name: str) -> SurveyAnswerEntity:
    return SurveyAnswerEntity(
        id=model.id,
        user_id=model.user_id,
        user_name=user_name,
        touch=model.touch,
        question=model.question,
        choice=model.choice,
        text=model.text,
        created_at=model.created_at,
    )


class SurveyRepository(ISurveyRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_targets(self) -> list[SurveyTarget]:
        rows = await self._session.execute(
            select(
                UserModel.id,
                UserModel.telegram_id,
                UserModel.first_name,
                UserModel.coach,
                UserModel.language,
                UserModel.last_seen_at,
                UserModel.created_at,
            ).where(UserModel.coach["survey_off"].astext.is_distinct_from("true"))
        )
        return [
            SurveyTarget(
                user_id,
                telegram_id,
                name,
                map_json_to_coach(coach),
                map_json_to_survey_state(coach),
                map_json_to_reminder_state(coach),
                language or "ru",
                last_seen_at,
                created_at,
            )
            for user_id, telegram_id, name, coach, language, last_seen_at, created_at in rows
        ]

    async def claim_touch(self, user_id: int, slot: str, day: date) -> bool:
        sent = func.coalesce(UserModel.coach["survey_sent"], literal({}, JSONB)).concat(
            {slot: day.isoformat()}
        )
        statement = (
            update(UserModel)
            .where(UserModel.id == user_id, UserModel.coach["survey_sent"][slot].astext.is_(None))
            .values(coach=_coach_or_empty().concat(func.jsonb_build_object("survey_sent", sent)))
            .returning(UserModel.id)
        )
        return await self._session.scalar(statement) is not None

    async def stop(self, user_id: int) -> None:
        await self._session.execute(
            update(UserModel)
            .where(UserModel.id == user_id)
            .values(coach=_coach_or_empty().concat({"survey_off": True}))
        )

    async def set_wait(self, user_id: int, wait: SurveyWait | None) -> None:
        if wait is None:
            value = _coach_or_empty().op("-")(literal("survey_wait"))
        else:
            value = _coach_or_empty().concat(
                {
                    "survey_wait": {
                        "touch": wait.touch,
                        "question": wait.question,
                        "until": wait.until.isoformat(),
                    }
                }
            )
        await self._session.execute(
            update(UserModel).where(UserModel.id == user_id).values(coach=value)
        )

    async def take_wait(self, user_id: int, now: datetime) -> SurveyWait | None:
        coach = await self._session.scalar(select(UserModel.coach).where(UserModel.id == user_id))
        wait = map_json_to_survey_state(coach).wait
        if wait is None:
            return None
        # Cleared in the same statement: of two messages at once only one is taken.
        statement = (
            update(UserModel)
            .where(UserModel.id == user_id, UserModel.coach["survey_wait"].is_not(None))
            .values(coach=_coach_or_empty().op("-")(literal("survey_wait")))
            .returning(UserModel.id)
        )
        if await self._session.scalar(statement) is None:
            return None
        return wait if wait.until > now else None

    async def add_answer(self, answer: NewSurveyAnswerEntity) -> bool:
        statement = (
            pg_insert(SurveyAnswerModel)
            .values(
                user_id=answer.user_id,
                touch=answer.touch,
                question=answer.question,
                choice=answer.choice,
                text=answer.text,
            )
            .on_conflict_do_nothing(constraint="uq_survey_answers_question")
            .returning(SurveyAnswerModel.id)
        )
        return await self._session.scalar(statement) is not None

    async def save_text(self, user_id: int, touch: str, question: str, text_: str) -> None:
        statement = (
            pg_insert(SurveyAnswerModel)
            .values(user_id=user_id, touch=touch, question=question, text=text_)
            .on_conflict_do_update(
                constraint="uq_survey_answers_question",
                set_={"text": text_},
                where=SurveyAnswerModel.text.is_(None),
            )
        )
        await self._session.execute(statement)

    async def claim_unsent_texts(self, now: datetime) -> list[SurveyAnswerEntity]:
        claimed = (
            update(SurveyAnswerModel)
            .where(
                SurveyAnswerModel.text.is_not(None), SurveyAnswerModel.sent_to_owner_at.is_(None)
            )
            .values(sent_to_owner_at=now)
            .returning(SurveyAnswerModel.id)
        )
        ids = list((await self._session.scalars(claimed)).all())
        if not ids:
            return []
        query = (
            select(SurveyAnswerModel, UserModel.first_name)
            .join(UserModel, UserModel.id == SurveyAnswerModel.user_id)
            .where(SurveyAnswerModel.id.in_(ids))
            .order_by(SurveyAnswerModel.created_at, SurveyAnswerModel.id)
        )
        return [
            map_row_to_answer(m, name) for m, name in (await self._session.execute(query)).all()
        ]

    async def totals(self, excluded: frozenset[int], texts_limit: int) -> SurveyTotals:
        params = {"ex": sorted(excluded)}
        people = "SELECT id FROM users WHERE telegram_id <> ALL(CAST(:ex AS bigint[]))"
        sent = await self._session.execute(
            text(
                f"""SELECT k, count(*) FROM users u, jsonb_object_keys(u.coach->'survey_sent') k
                    WHERE u.id IN ({people}) GROUP BY k"""
            ),
            params,
        )
        answered = await self._session.execute(
            text(
                f"""SELECT touch, count(DISTINCT user_id) FROM survey_answers
                    WHERE user_id IN ({people}) GROUP BY touch"""
            ),
            params,
        )
        choices = await self._session.execute(
            text(
                f"""SELECT touch, question, choice, count(*) FROM survey_answers
                    WHERE choice IS NOT NULL AND user_id IN ({people})
                    GROUP BY touch, question, choice"""
            ),
            params,
        )
        off = await self._session.scalar(
            text(
                f"""SELECT count(*) FROM users
                    WHERE coach->>'survey_off' = 'true' AND id IN ({people})"""
            ),
            params,
        )
        started = await self._session.scalar(
            text(
                f"""SELECT count(DISTINCT user_id) FROM workouts
                    WHERE source <> 'import' AND user_id IN ({people})"""
            ),
            params,
        )
        latest = await self._session.execute(
            select(SurveyAnswerModel, UserModel.first_name)
            .join(UserModel, UserModel.id == SurveyAnswerModel.user_id)
            .where(
                SurveyAnswerModel.text.is_not(None),
                UserModel.telegram_id.not_in(excluded or {0}),
            )
            .order_by(SurveyAnswerModel.created_at.desc(), SurveyAnswerModel.id.desc())
            .limit(texts_limit)
        )
        return SurveyTotals(
            sent={str(k): int(n) for k, n in sent},
            answered={str(k): int(n) for k, n in answered},
            choices=[(str(t), str(q), str(c), int(n)) for t, q, c, n in choices],
            off=int(off or 0),
            started=int(started or 0),
            texts=[map_row_to_answer(m, name) for m, name in latest.all()],
        )
