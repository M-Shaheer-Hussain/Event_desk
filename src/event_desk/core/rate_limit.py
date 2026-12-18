import asyncio
import math
import time
from collections import deque

from fastapi import HTTPException, Request, status

from src.event_desk.core.config import settings
from src.event_desk.core.security import hash_refresh_token


def get_client_ip(request: Request) -> str:
    if settings.TRUST_PROXY_HEADERS:
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            client_ip = forwarded_for.split(",")[0].strip()
            if client_ip:
                return client_ip
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


class SlidingWindowRateLimiter:

    def __init__(self, max_buckets: int = 10_000) -> None:
        self._buckets: dict[str, deque[float]] = {}
        self._bucket_windows: dict[str, int] = {}
        self._lock = asyncio.Lock()
        self._max_buckets = max_buckets

    async def consume(
        self,
        key: str,
        limit: int,
        window_seconds: int,
        detail: str,
    ) -> None:
        if limit <= 0 or window_seconds <= 0:
            return

        now = time.monotonic()
        cutoff = now - window_seconds

        async with self._lock:
            bucket = self._buckets.get(key)
            if bucket is None:
                if len(self._buckets) >= self._max_buckets:
                    self._prune_expired_buckets(now)
                bucket = deque()
                self._buckets[key] = bucket
            self._bucket_windows[key] = window_seconds

            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= limit:
                retry_after = max(1, math.ceil(bucket[0] + window_seconds - now))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=detail,
                    headers={"Retry-After": str(retry_after)},
                )

            bucket.append(now)

    async def reset(self) -> None:
        async with self._lock:
            self._buckets.clear()
            self._bucket_windows.clear()

    def _prune_expired_buckets(self, now: float) -> None:
        stale_keys = [
            bucket_key
            for bucket_key, timestamps in self._buckets.items()
            if not timestamps
            or timestamps[-1] <= now - self._bucket_windows.get(bucket_key, 60)
        ]
        for bucket_key in stale_keys:
            self._buckets.pop(bucket_key, None)
            self._bucket_windows.pop(bucket_key, None)


auth_rate_limiter = SlidingWindowRateLimiter()


def limit_auth_ip(action: str, limit_attr: str, detail: str):
    """Create a FastAPI dependency that enforces per-IP rate limits."""

    async def dependency(request: Request) -> None:
        client_ip = get_client_ip(request)
        limit = getattr(settings, limit_attr)
        await auth_rate_limiter.consume(
            key=f"{action}:ip:{client_ip}",
            limit=limit,
            window_seconds=settings.AUTH_RATE_LIMIT_WINDOW_SECONDS,
            detail=detail,
        )

    return dependency


async def check_login_email_limit(email: str) -> None:
    await auth_rate_limiter.consume(
        key=f"login:email:{email.strip().lower()}",
        limit=settings.AUTH_LOGIN_EMAIL_LIMIT,
        window_seconds=settings.AUTH_RATE_LIMIT_WINDOW_SECONDS,
        detail="Too many login attempts for this email. Please try again later.",
    )


async def check_register_email_limit(email: str) -> None:
    await auth_rate_limiter.consume(
        key=f"register:email:{email.strip().lower()}",
        limit=settings.AUTH_REGISTER_EMAIL_LIMIT,
        window_seconds=settings.AUTH_RATE_LIMIT_WINDOW_SECONDS,
        detail="Too many registration attempts for this email. Please try again later.",
    )


async def check_refresh_token_limit(raw_refresh_token: str) -> None:
    token_hash = hash_refresh_token(raw_refresh_token)
    await auth_rate_limiter.consume(
        key=f"refresh:token:{token_hash}",
        limit=settings.AUTH_REFRESH_TOKEN_LIMIT,
        window_seconds=settings.AUTH_RATE_LIMIT_WINDOW_SECONDS,
        detail="Too many token refresh attempts. Please try again later.",
    )
