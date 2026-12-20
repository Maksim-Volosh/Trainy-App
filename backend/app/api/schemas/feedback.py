from datetime import datetime

from pydantic import BaseModel

from app.domain.entities.feedback import AdminOverview, FeedbackEntity, FeedbackKind


class FeedbackData(BaseModel):
    kind: FeedbackKind
    text: str
    app_version: str


class EventData(BaseModel):
    name: str
    detail: str | None = None


class FeedbackItemData(BaseModel):
    id: int
    user_name: str
    kind: FeedbackKind
    text: str
    app_version: str
    created_at: datetime


class AdminUserData(BaseModel):
    first_name: str
    telegram_id: int
    workouts: int
    joined_at: datetime
    last_seen_at: datetime | None


class AdminOverviewResponse(BaseModel):
    users_total: int
    users_week: int
    workouts_total: int
    workouts_week: int
    users: list[AdminUserData]
    feedback: list[FeedbackItemData]


def _map_feedback(item: FeedbackEntity) -> FeedbackItemData:
    return FeedbackItemData(
        id=item.id,
        user_name=item.user_name,
        kind=item.kind,
        text=item.text,
        app_version=item.app_version,
        created_at=item.created_at,
    )


def map_overview_to_response(overview: AdminOverview) -> AdminOverviewResponse:
    return AdminOverviewResponse(
        users_total=overview.users_total,
        users_week=overview.users_week,
        workouts_total=overview.workouts_total,
        workouts_week=overview.workouts_week,
        users=[
            AdminUserData(
                first_name=u.first_name,
                telegram_id=u.telegram_id,
                workouts=u.workouts,
                joined_at=u.joined_at,
                last_seen_at=u.last_seen_at,
            )
            for u in overview.users
        ],
        feedback=[_map_feedback(item) for item in overview.feedback],
    )
