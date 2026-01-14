"""Device model - tracks registered Virgil installations."""
from sqlalchemy import Column, String, DateTime, Boolean, JSON
from sqlalchemy.sql import func
from .database import Base


class Device(Base):
    """Registered Virgil device/installation."""

    __tablename__ = "devices"

    device_id = Column(String(64), primary_key=True)
    email = Column(String(255), nullable=True, index=True)
    platform = Column(String(50))
    platform_version = Column(String(100))
    client_version = Column(String(20))

    # Status
    is_active = Column(Boolean, default=True)
    last_seen = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Custom config overrides for this device
    config_overrides = Column(JSON, default=dict)

    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    def to_dict(self):
        return {
            "device_id": self.device_id,
            "email": self.email,
            "platform": self.platform,
            "client_version": self.client_version,
            "is_active": self.is_active,
            "last_seen": self.last_seen.isoformat() if self.last_seen else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
