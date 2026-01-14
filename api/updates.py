"""Updates endpoint - version checking and download URLs."""
from fastapi import APIRouter, Depends
from config import get_settings
from .deps import get_device_id, get_client_version, check_rate_limit

router = APIRouter(prefix="/v1/updates", tags=["updates"])
settings = get_settings()


@router.get("/check")
async def check_for_updates(
    device_id: str = Depends(get_device_id),
    client_version: str = Depends(get_client_version),
    _rate_limit: bool = Depends(check_rate_limit),
):
    """
    Check if updates are available.

    Compares client version against latest version.
    Returns download URL if update is available.
    """
    latest = settings.latest_version
    current = client_version

    is_newer = _version_compare(latest, current) > 0

    response = {
        "success": True,
        "current_version": current,
        "latest_version": latest,
    }

    if is_newer:
        response.update({
            "update_available": True,
            "download_url": settings.update_download_url,
            "required": settings.update_required,
            "changelog": settings.update_changelog,
        })
    else:
        response["update_available"] = False

    return response


def _version_compare(v1: str, v2: str) -> int:
    """
    Compare version strings.

    Returns:
        1 if v1 > v2
        -1 if v1 < v2
        0 if equal
    """
    def parse(v):
        try:
            return [int(x) for x in v.split('.')]
        except (ValueError, AttributeError):
            return [0, 0, 0]

    p1, p2 = parse(v1), parse(v2)

    # Pad to same length
    while len(p1) < len(p2):
        p1.append(0)
    while len(p2) < len(p1):
        p2.append(0)

    for a, b in zip(p1, p2):
        if a > b:
            return 1
        if a < b:
            return -1

    return 0
