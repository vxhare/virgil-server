"""Admin endpoints - management and monitoring."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update
from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
from models.database import get_db
from models.device import Device
from models.telemetry import TelemetryEvent
from models.error_report import ErrorReport
from .deps import verify_admin_key

router = APIRouter(prefix="/v1/admin", tags=["admin"])


# ============== Dashboard ==============

@router.get("/stats")
async def get_stats(
    _admin: bool = Depends(verify_admin_key),
    db: AsyncSession = Depends(get_db),
):
    """Get overall statistics."""
    now = datetime.utcnow()
    day_ago = now - timedelta(days=1)
    week_ago = now - timedelta(days=7)

    # Device counts
    total_devices = await db.scalar(select(func.count(Device.device_id)))
    active_today = await db.scalar(
        select(func.count(Device.device_id)).where(Device.last_seen > day_ago)
    )
    active_week = await db.scalar(
        select(func.count(Device.device_id)).where(Device.last_seen > week_ago)
    )

    # Error counts
    errors_today = await db.scalar(
        select(func.count(ErrorReport.id)).where(ErrorReport.timestamp > day_ago)
    )
    unresolved_errors = await db.scalar(
        select(func.count(ErrorReport.id)).where(ErrorReport.is_resolved == False)
    )

    # Telemetry counts
    events_today = await db.scalar(
        select(func.count(TelemetryEvent.id)).where(TelemetryEvent.timestamp > day_ago)
    )

    return {
        "devices": {
            "total": total_devices,
            "active_today": active_today,
            "active_week": active_week,
        },
        "errors": {
            "today": errors_today,
            "unresolved": unresolved_errors,
        },
        "telemetry": {
            "events_today": events_today,
        },
    }


# ============== Devices ==============

@router.get("/devices")
async def list_devices(
    skip: int = 0,
    limit: int = 50,
    active_only: bool = False,
    _admin: bool = Depends(verify_admin_key),
    db: AsyncSession = Depends(get_db),
):
    """List registered devices."""
    query = select(Device).offset(skip).limit(limit).order_by(Device.last_seen.desc())

    if active_only:
        day_ago = datetime.utcnow() - timedelta(days=1)
        query = query.where(Device.last_seen > day_ago)

    result = await db.execute(query)
    devices = result.scalars().all()

    return {
        "devices": [d.to_dict() for d in devices],
        "count": len(devices),
    }


class DeviceConfigUpdate(BaseModel):
    """Update device config overrides."""
    config_overrides: Dict[str, Any]


@router.put("/devices/{device_id}/config")
async def update_device_config(
    device_id: str,
    update_data: DeviceConfigUpdate,
    _admin: bool = Depends(verify_admin_key),
    db: AsyncSession = Depends(get_db),
):
    """Set device-specific config overrides."""
    result = await db.execute(
        select(Device).where(Device.device_id == device_id)
    )
    device = result.scalar_one_or_none()

    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    device.config_overrides = update_data.config_overrides
    await db.commit()

    return {"success": True, "message": "Config updated"}


@router.delete("/devices/{device_id}")
async def delete_device(
    device_id: str,
    _admin: bool = Depends(verify_admin_key),
    db: AsyncSession = Depends(get_db),
):
    """Delete a device (soft delete - mark inactive)."""
    result = await db.execute(
        select(Device).where(Device.device_id == device_id)
    )
    device = result.scalar_one_or_none()

    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    device.is_active = False
    await db.commit()

    return {"success": True, "message": "Device deactivated"}


# ============== Errors ==============

@router.get("/errors")
async def list_errors(
    skip: int = 0,
    limit: int = 50,
    unresolved_only: bool = True,
    _admin: bool = Depends(verify_admin_key),
    db: AsyncSession = Depends(get_db),
):
    """List error reports."""
    query = select(ErrorReport).offset(skip).limit(limit).order_by(ErrorReport.timestamp.desc())

    if unresolved_only:
        query = query.where(ErrorReport.is_resolved == False)

    result = await db.execute(query)
    errors = result.scalars().all()

    return {
        "errors": [e.to_dict() for e in errors],
        "count": len(errors),
    }


@router.get("/errors/{error_id}")
async def get_error(
    error_id: int,
    _admin: bool = Depends(verify_admin_key),
    db: AsyncSession = Depends(get_db),
):
    """Get full error report details."""
    result = await db.execute(
        select(ErrorReport).where(ErrorReport.id == error_id)
    )
    error = result.scalar_one_or_none()

    if not error:
        raise HTTPException(status_code=404, detail="Error not found")

    return {
        "id": error.id,
        "device_id": error.device_id,
        "error": error.error,
        "context": error.context,
        "client_version": error.client_version,
        "platform": error.platform,
        "is_resolved": error.is_resolved,
        "notes": error.notes,
        "timestamp": error.timestamp.isoformat(),
    }


class ErrorResolve(BaseModel):
    """Resolve error payload."""
    notes: Optional[str] = None


@router.post("/errors/{error_id}/resolve")
async def resolve_error(
    error_id: int,
    resolve_data: ErrorResolve,
    _admin: bool = Depends(verify_admin_key),
    db: AsyncSession = Depends(get_db),
):
    """Mark error as resolved."""
    result = await db.execute(
        select(ErrorReport).where(ErrorReport.id == error_id)
    )
    error = result.scalar_one_or_none()

    if not error:
        raise HTTPException(status_code=404, detail="Error not found")

    error.is_resolved = True
    error.notes = resolve_data.notes
    await db.commit()

    return {"success": True, "message": "Error resolved"}


# ============== Telemetry ==============

@router.get("/telemetry/summary")
async def telemetry_summary(
    days: int = 7,
    _admin: bool = Depends(verify_admin_key),
    db: AsyncSession = Depends(get_db),
):
    """Get telemetry summary by event type."""
    cutoff = datetime.utcnow() - timedelta(days=days)

    result = await db.execute(
        select(TelemetryEvent.event, func.count(TelemetryEvent.id))
        .where(TelemetryEvent.timestamp > cutoff)
        .group_by(TelemetryEvent.event)
        .order_by(func.count(TelemetryEvent.id).desc())
    )

    summary = {row[0]: row[1] for row in result.all()}

    return {
        "period_days": days,
        "events": summary,
    }
