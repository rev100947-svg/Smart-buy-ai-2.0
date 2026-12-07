from typing import Optional
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
import time
from collections import defaultdict

from app.core.database import get_db
from app.core.security import decode_token
from app.models.models import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    request: Request = None,
    db: Session = Depends(get_db),
) -> User:
    token = credentials.credentials if credentials else None
    if not token and request is not None:
        token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == int(user_id), User.is_deleted == False).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account inactive or not found")
    return user


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    request: Request = None,
    db: Session = Depends(get_db),
) -> Optional[User]:
    token = credentials.credentials if credentials else None
    if not token and request is not None:
        token = request.cookies.get("access_token")
    if not token:
        return None
    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        return None
    user_id = payload.get("sub")
    if not user_id:
        return None
    return db.query(User).filter(User.id == int(user_id), User.is_deleted == False, User.is_active == True).first()


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role not in ("admin", "moderator"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator access required")
    return user


class RateLimiter:
    """Simple sliding-window rate limiter per client IP."""

    def __init__(self, max_requests: int = 120, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, list[float]] = defaultdict(list)

    def check(self, client_key: str) -> None:
        now = time.time()
        cutoff = now - self.window_seconds
        recent = [t for t in self._hits[client_key] if t > cutoff]
        if len(recent) >= self.max_requests:
            raise HTTPException(status_code=429, detail="Rate limit exceeded. Please try again shortly.")
        recent.append(now)
        self._hits[client_key] = recent


api_rate_limiter = RateLimiter(max_requests=300, window_seconds=60)
ai_rate_limiter = RateLimiter(max_requests=45, window_seconds=60)
scan_rate_limiter = RateLimiter(max_requests=30, window_seconds=60)
feedback_rate_limiter = RateLimiter(max_requests=25, window_seconds=60)
