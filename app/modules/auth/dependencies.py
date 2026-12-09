from typing import Annotated, Optional

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from app.core.database import SessionDep
from app.core.errors import UnauthorizedError
from app.modules.auth.models import ROLE_ADMIN, User
from app.modules.auth.repository import UserRepository
from app.modules.auth.service import AuthService

# Swagger "Authorize" button ei URL e login kore
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


def get_auth_service(session: SessionDep) -> AuthService:
    return AuthService(UserRepository(session))


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


async def get_current_user(token: Annotated[Optional[str], Depends(oauth2_scheme)],
                           service: AuthServiceDep) -> User:
    if not token:
        raise UnauthorizedError()
    return await service.user_from_token(token)


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_current_admin(user: CurrentUser) -> User:
    return AuthService.require_role(user, ROLE_ADMIN)     # 401 = ke tumi? 403 = permission nai


CurrentAdmin = Annotated[User, Depends(get_current_admin)]
