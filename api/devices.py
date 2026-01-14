"""Devices endpoint - registration and management."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr
from typing import Optional
from models.database import get_db
from models.device import Device
from .deps import get_device_id, check_rate_limit

router = APIRouter(prefix="/v1/devices", tags=["devices"])


class DeviceRegistration(BaseModel):
    """Device registration payload."""
    device_id: str
    platform: str
    platform_version: str = ""
    client_version: str = "0.0.0"
    email: Optional[EmailStr] = None


@router.post("/register")
async def register_device(
    registration: DeviceRegistration,
    db: AsyncSession = Depends(get_db),
):
    """
    Register a new device or update existing.

    Devices are identified by their device_id (hashed machine info).
    Email is optional - can be used for support/license tracking.
    """
    # Check if device exists
    result = await db.execute(
        select(Device).where(Device.device_id == registration.device_id)
    )
    device = result.scalar_one_or_none()

    if device:
        # Update existing
        device.platform = registration.platform
        device.platform_version = registration.platform_version
        device.client_version = registration.client_version
        if registration.email:
            device.email = registration.email
        device.is_active = True
    else:
        # Create new
        device = Device(
            device_id=registration.device_id,
            platform=registration.platform,
            platform_version=registration.platform_version,
            client_version=registration.client_version,
            email=registration.email,
        )
        db.add(device)

    await db.commit()

    return {
        "success": True,
        "message": "Device registered",
        "device_id": registration.device_id[:8] + "...",
    }


@router.post("/heartbeat")
async def heartbeat(
    device_id: str = Depends(get_device_id),
    _rate_limit: bool = Depends(check_rate_limit),
    db: AsyncSession = Depends(get_db),
):
    """
    Heartbeat to track device online status.

    Called periodically by clients to indicate they're active.
    """
    result = await db.execute(
        select(Device).where(Device.device_id == device_id)
    )
    device = result.scalar_one_or_none()

    if device:
        device.is_active = True
        # last_seen updated automatically
        await db.commit()

    return {"success": True}
