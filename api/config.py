"""Config endpoint - distributes API keys and settings to clients."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from config import get_settings
from models.database import get_db
from models.device import Device
from .deps import get_device_id, check_rate_limit

router = APIRouter(prefix="/v1/config", tags=["config"])
settings = get_settings()


@router.get("")
async def get_config(
    device_id: str = Depends(get_device_id),
    _rate_limit: bool = Depends(check_rate_limit),
    db: AsyncSession = Depends(get_db),
):
    """
    Get configuration for client.

    Returns API keys and settings. Device-specific overrides
    are merged if the device is registered.
    """
    # Base config
    config = {
        "azure": {
            "speech_key": settings.azure_speech_key,
            "region": settings.azure_speech_region,
        },
        "anthropic": {
            "api_key": settings.anthropic_api_key,
        },
        "settings": {
            "wake_word": "hey virgil",
            "wake_word_timeout": 5,
            "silence_timeout": 2,
        },
        "features": {
            "computer_use_enabled": True,
            "telemetry_enabled": True,
        }
    }

    # Check for device-specific overrides
    result = await db.execute(
        select(Device).where(Device.device_id == device_id)
    )
    device = result.scalar_one_or_none()

    if device and device.config_overrides:
        # Deep merge overrides
        _deep_merge(config, device.config_overrides)

        # Update last seen
        device.last_seen = None  # Will trigger onupdate
        await db.commit()

    return {
        "success": True,
        "config": config,
    }


def _deep_merge(base: dict, override: dict):
    """Deep merge override into base dict."""
    for key, value in override.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
