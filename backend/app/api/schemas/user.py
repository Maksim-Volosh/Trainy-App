from pydantic import BaseModel

from app.domain.entities.user import UserEntity


class UserResponse(BaseModel):
    first_name: str
    is_admin: bool


class ErrorResponse(BaseModel):
    detail: str


def map_user_to_response(user: UserEntity, is_admin: bool) -> UserResponse:
    return UserResponse(first_name=user.first_name, is_admin=is_admin)
