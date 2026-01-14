"""Telemetry model - anonymous usage stats."""
from sqlalchemy import Column, String, DateTime, JSON, Integer
from sqlalchemy.sql import func
from .database import Base


class TelemetryEvent(Base):
    """Anonymous telemetry event from clients."""

    __tablename__ = "telemetry"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_id = Column(String(64), index=True)
    event = Column(String(100), index=True)
    data = Column(JSON, default=dict)
    client_version = Column(String(20))
    timestamp = Column(DateTime(timezone=True), server_default=func.now())

    def to_dict(self):
        return {
            "id": self.id,
            "device_id": self.device_id[:8] + "...",  # Partial for privacy
            "event": self.event,
            "data": self.data,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }
