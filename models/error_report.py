"""Error report model - crash/error reports from clients."""
from sqlalchemy import Column, String, DateTime, JSON, Integer, Text, Boolean
from sqlalchemy.sql import func
from .database import Base


class ErrorReport(Base):
    """Error/crash report from client."""

    __tablename__ = "error_reports"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_id = Column(String(64), index=True)
    error = Column(Text)
    context = Column(JSON, default=dict)
    client_version = Column(String(20))
    platform = Column(String(50))

    # Triage
    is_resolved = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)

    timestamp = Column(DateTime(timezone=True), server_default=func.now())

    def to_dict(self):
        return {
            "id": self.id,
            "device_id": self.device_id[:8] + "...",
            "error": self.error[:200] + "..." if len(self.error) > 200 else self.error,
            "client_version": self.client_version,
            "platform": self.platform,
            "is_resolved": self.is_resolved,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }
