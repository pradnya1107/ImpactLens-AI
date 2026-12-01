from fastapi import APIRouter, Depends

from app.rbac.permissions import require_roles


router = APIRouter(
    prefix="/api/viewer",
    tags=["Viewer"]
)


@router.get("/dashboard")
def viewer_dashboard(
    current_user: dict = Depends(
        require_roles("admin", "analyst", "viewer")
    )
):

    return {
        "message": "Welcome to Viewer Dashboard",
        "user": current_user["email"],
        "role": current_user["role"],
        "permissions": [
            "View Published Reports",
            "View Limited Analytics"
        ]
    }