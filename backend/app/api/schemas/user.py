from pydantic import BaseModel

from app.domain.entities.user import UserEntity


class UserResponse(BaseModel):
    first_name: str


class ErrorResponse(BaseModel):
    detail: str


def map_user_to_response(user: UserEntity) -> UserResponse:
    return UserResponse(first_name=user.first_name)
