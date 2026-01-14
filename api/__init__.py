"""API routes."""
from .config import router as config_router
from .updates import router as updates_router
from .devices import router as devices_router
from .telemetry import router as telemetry_router
from .admin import router as admin_router

__all__ = ["config_router", "updates_router", "devices_router", "telemetry_router", "admin_router"]
