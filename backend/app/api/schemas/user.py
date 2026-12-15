from pydantic import BaseModel

from app.domain.entities.user import UserEntity
from app.domain.services.consent import CONSENT_VERSION, consent_required


class UserResponse(BaseModel):
    first_name: str
    is_admin: bool
    # True until the user has agreed to the current documents; the app shows only that screen.
    consent_required: bool
    consent_version: str


class ConsentData(BaseModel):
    version: str
    terms: bool
    privacy: bool
    health: bool
    age: bool


class ErrorResponse(BaseModel):
    detail: str


def map_user_to_response(user: UserEntity, is_admin: bool) -> UserResponse:
    return UserResponse(
        first_name=user.first_name,
        is_admin=is_admin,
        consent_required=consent_required(user.consent_version),
        consent_version=CONSENT_VERSION,
    )
