from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.database.connection import get_database
from app.database.repository import get_shared_report_by_id, list_shared_reports
from app.rbac.permissions import require_roles


router = APIRouter(
    prefix="/api/viewer",
    tags=["Viewer"],
)


@router.get("/dashboard")
def viewer_dashboard(
    current_user: dict = Depends(require_roles("admin", "analyst", "viewer")),
):
    shared_count = 0
    if get_database() is not None:
        try:
            shared_count = len(list_shared_reports(limit=50))
        except RuntimeError:
            pass

    return {
        "message": "Welcome to Viewer Dashboard",
        "user": current_user["email"],
        "role": str(current_user["role"]).strip().lower(),
        "permissions": [
            "View Published Reports",
            "View Limited Analytics",
        ],
        "stats": {
            "permitted_reports": shared_count,
        },
    }


@router.get("/reports")
def viewer_reports(
    limit: int = Query(default=20, ge=1, le=100),
    current_user: dict = Depends(require_roles("admin", "analyst", "viewer")),
):
    try:
        records = list_shared_reports(limit=limit)
        return {
            "total": len(records),
            "reports": records,
        }
    except RuntimeError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        )


@router.get("/reports/{research_id}")
def viewer_report_detail(
    research_id: str,
    current_user: dict = Depends(require_roles("admin", "analyst", "viewer")),
):
    try:
        record = get_shared_report_by_id(research_id)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))
    except RuntimeError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        )

    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Permitted report not found.",
        )

    return {"report": record}
