from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.event_desk.core.security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)

@dataclass(frozen=True)
class AuthenticatedUser:
    id: UUID
    email: str


async def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),) -> AuthenticatedUser:  # noqa: B008
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authorization header")

    try:
        payload = decode_access_token(credentials.credentials)
        return AuthenticatedUser(id=UUID(payload["sub"]),email=payload["email"])
    
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="Invalid or expired access token") from exc
