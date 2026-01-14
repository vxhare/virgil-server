"""Telemetry endpoint - anonymous usage stats and error reports."""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime
from models.database import get_db
from models.telemetry import TelemetryEvent
from models.error_report import ErrorReport
from .deps import get_device_id, get_client_version, check_rate_limit

router = APIRouter(prefix="/v1", tags=["telemetry"])


class TelemetryPayload(BaseModel):
    """Telemetry event payload."""
    event: str
    timestamp: Optional[datetime] = None
    data: Dict[str, Any] = {}


class ErrorPayload(BaseModel):
    """Error report payload."""
    error: str
    context: Dict[str, Any] = {}
    client_version: str = "0.0.0"
    platform: str = ""


@router.post("/telemetry")
async def record_telemetry(
    payload: TelemetryPayload,
    device_id: str = Depends(get_device_id),
    client_version: str = Depends(get_client_version),
    _rate_limit: bool = Depends(check_rate_limit),
    db: AsyncSession = Depends(get_db),
):
    """
    Record anonymous telemetry event.

    Events are used to understand usage patterns and improve the product.
    No personally identifiable information is stored.
    """
    event = TelemetryEvent(
        device_id=device_id,
        event=payload.event,
        data=payload.data,
        client_version=client_version,
    )
    db.add(event)
    await db.commit()

    return {"success": True}


@router.post("/errors")
async def report_error(
    payload: ErrorPayload,
    device_id: str = Depends(get_device_id),
    _rate_limit: bool = Depends(check_rate_limit),
    db: AsyncSession = Depends(get_db),
):
    """
    Report an error/crash from client.

    Used to identify and fix bugs in the client.
    """
    report = ErrorReport(
        device_id=device_id,
        error=payload.error,
        context=payload.context,
        client_version=payload.client_version,
        platform=payload.platform,
    )
    db.add(report)
    await db.commit()

    return {"success": True, "report_id": report.id}
