"""API dependencies - auth, rate limiting, etc."""
from fastapi import Header, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from config import get_settings
from models.database import get_db

settings = get_settings()


async def get_device_id(x_device_id: str = Header(None)) -> str:
    """Extract device ID from header."""
    if not x_device_id:
        raise HTTPException(status_code=400, detail="X-Device-ID header required")
    return x_device_id


async def get_client_version(x_client_version: str = Header(default="0.0.0")) -> str:
    """Extract client version from header."""
    return x_client_version


async def verify_admin_key(x_admin_key: str = Header(None)) -> bool:
    """Verify admin API key for management endpoints."""
    if not x_admin_key or x_admin_key != settings.admin_api_key:
        raise HTTPException(status_code=403, detail="Invalid admin API key")
    return True


class RateLimiter:
    """Simple in-memory rate limiter."""

    def __init__(self, requests_per_minute: int = 60):
        self.rpm = requests_per_minute
        self._requests: dict = {}

    async def check(self, device_id: str) -> bool:
        """Check if device is rate limited."""
        import time
        now = time.time()
        minute_ago = now - 60

        # Clean old entries
        if device_id in self._requests:
            self._requests[device_id] = [
                t for t in self._requests[device_id] if t > minute_ago
            ]
        else:
            self._requests[device_id] = []

        # Check limit
        if len(self._requests[device_id]) >= self.rpm:
            raise HTTPException(status_code=429, detail="Rate limit exceeded")

        # Record request
        self._requests[device_id].append(now)
        return True


rate_limiter = RateLimiter(requests_per_minute=60)


async def check_rate_limit(device_id: str = Depends(get_device_id)) -> bool:
    """Rate limit dependency."""
    return await rate_limiter.check(device_id)
