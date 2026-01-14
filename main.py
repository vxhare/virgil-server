"""Virgil Server - Central configuration and update server."""
import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from config import get_settings
from models.database import init_db
from api import config_router, updates_router, devices_router, telemetry_router, admin_router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup
    print("🚀 Starting Virgil Server...")
    await init_db()
    print("✅ Database initialized")
    yield
    # Shutdown
    print("👋 Shutting down Virgil Server")


app = FastAPI(
    title="Virgil Server",
    description="Central configuration and update server for Virgil Voice Agent",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS - allow all origins for client access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch-all exception handler."""
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": str(exc) if settings.debug else "Internal server error",
        },
    )


# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint for load balancers."""
    return {"status": "healthy", "version": "1.0.0"}


# Root
@app.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "name": "Virgil Server",
        "version": "1.0.0",
        "endpoints": {
            "config": "/v1/config",
            "updates": "/v1/updates/check",
            "devices": "/v1/devices/register",
            "telemetry": "/v1/telemetry",
            "errors": "/v1/errors",
            "admin": "/v1/admin/*",
        },
    }


# Include routers
app.include_router(config_router)
app.include_router(updates_router)
app.include_router(devices_router)
app.include_router(telemetry_router)
app.include_router(admin_router)


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
