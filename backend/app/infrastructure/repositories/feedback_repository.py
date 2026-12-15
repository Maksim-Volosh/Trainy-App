from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.feedback import (
    AdminOverview,
    AdminUserEntity,
    FeedbackEntity,
    FeedbackKind,
    NewFeedbackEntity,
)
from app.domain.interfaces.feedback_repository import IFeedbackRepository
from app.infrastructure.models import FeedbackModel, UserModel, WorkoutModel


def map_row_to_entity(model: FeedbackModel, user_name: str) -> FeedbackEntity:
    return FeedbackEntity(
        id=model.id,
        user_id=model.user_id,
        user_name=user_name,
        kind=FeedbackKind(model.kind),
        text=model.text,
        app_version=model.app_version,
        created_at=model.created_at,
    )


class FeedbackRepository(IFeedbackRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def _name_of(self, user_id: int) -> str:
        name = await self._session.scalar(
            select(UserModel.first_name).where(UserModel.id == user_id)
        )
        return name or ""

    async def create(self, feedback: NewFeedbackEntity) -> FeedbackEntity:
        model = FeedbackModel(
            user_id=feedback.user_id,
            kind=feedback.kind.value,
            text=feedback.text,
            app_version=feedback.app_version,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return map_row_to_entity(model, await self._name_of(feedback.user_id))

    async def claim_unsent(self, now: datetime) -> list[FeedbackEntity]:
        claimed = (
            update(FeedbackModel)
            .where(FeedbackModel.notified_at.is_(None))
            .values(notified_at=now)
            .returning(FeedbackModel.id)
        )
        ids = list((await self._session.scalars(claimed)).all())
        if not ids:
            return []
        query = (
            select(FeedbackModel, UserModel.first_name)
            .join(UserModel, UserModel.id == FeedbackModel.user_id)
            .where(FeedbackModel.id.in_(ids))
            .order_by(FeedbackModel.created_at, FeedbackModel.id)
        )
        return [
            map_row_to_entity(m, name) for m, name in (await self._session.execute(query)).all()
        ]

    async def overview(self, since: datetime, feedback_limit: int) -> AdminOverview:
        users_total = await self._session.scalar(select(func.count(UserModel.id))) or 0
        users_week = (
            await self._session.scalar(
                select(func.count(UserModel.id)).where(UserModel.created_at >= since)
            )
            or 0
        )
        workouts_total = await self._session.scalar(select(func.count(WorkoutModel.id))) or 0
        workouts_week = (
            await self._session.scalar(
                select(func.count(WorkoutModel.id)).where(WorkoutModel.performed_on >= since.date())
            )
            or 0
        )
        counts = (
            select(WorkoutModel.user_id, func.count(WorkoutModel.id).label("n"))
            .group_by(WorkoutModel.user_id)
            .subquery()
        )
        rows = await self._session.execute(
            select(UserModel, func.coalesce(counts.c.n, 0))
            .outerjoin(counts, counts.c.user_id == UserModel.id)
            .order_by(UserModel.last_seen_at.desc().nulls_last(), UserModel.id)
        )
        users = tuple(
            AdminUserEntity(
                first_name=user.first_name,
                telegram_id=user.telegram_id,
                workouts=count,
                joined_at=user.created_at,
                last_seen_at=user.last_seen_at,
            )
            for user, count in rows.all()
        )
        latest = await self._session.execute(
            select(FeedbackModel, UserModel.first_name)
            .join(UserModel, UserModel.id == FeedbackModel.user_id)
            .order_by(FeedbackModel.created_at.desc(), FeedbackModel.id.desc())
            .limit(feedback_limit)
        )
        return AdminOverview(
            users_total=users_total,
            users_week=users_week,
            workouts_total=workouts_total,
            workouts_week=workouts_week,
            users=users,
            feedback=tuple(map_row_to_entity(m, name) for m, name in latest.all()),
        )
