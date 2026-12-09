from app.core.errors import ConflictError, ForbiddenError, UnauthorizedError
from app.core.security import (burn_password_check, create_access_token,
                               decode_access_token, hash_password, verify_password)
from app.modules.auth.models import ROLE_BUYER, User
from app.modules.auth.repository import UserRepository
from app.modules.auth.schemas import RegisterRequest, TokenResponse


class AuthService:
    def __init__(self, repo: UserRepository):
        self.repo = repo

    async def register(self, data: RegisterRequest) -> User:
        email = data.email.lower()
        if await self.repo.get_by_email(email):
            raise ConflictError("Email already registered")
        # Notun user shobsomoy buyer. Admin shudhu scripts/seed.py banay.
        return await self.repo.create(email=email, hashed_password=hash_password(data.password),
                                      full_name=data.full_name, role=ROLE_BUYER)

    async def login(self, email: str, password: str) -> TokenResponse:
        user = await self.repo.get_by_email(email.lower())
        if user is None:
            burn_password_check(password)
        # Email vul ba password vul: ek-i error (kono hint dei na)
        if user is None or not user.is_active or not verify_password(password, user.hashed_password):
            raise UnauthorizedError("Incorrect email or password")
        token, expires_in = create_access_token(user.id)
        return TokenResponse(access_token=token, expires_in=expires_in)

    async def user_from_token(self, token: str) -> User:
        user_id = decode_access_token(token)
        if user_id is None:
            raise UnauthorizedError("Invalid or expired token")
        user = await self.repo.get_by_id(user_id)     # role DB theke ashe, token theke na
        if user is None or not user.is_active:
            raise UnauthorizedError("Invalid or expired token")
        return user

    @staticmethod
    def require_role(user: User, *roles: str) -> User:
        if user.role not in roles:
            raise ForbiddenError()
        return user
