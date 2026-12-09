from app.application.services.init_data import InitDataVerifier
from app.application.use_cases.register_user import RegisterUser
from app.domain.entities.user import UserEntity


class AuthenticateUser:
    def __init__(self, verifier: InitDataVerifier, register_user: RegisterUser) -> None:
        self._verifier = verifier
        self._register_user = register_user

    async def execute(self, init_data: str) -> UserEntity:
        return await self._register_user.execute(self._verifier.verify(init_data))
