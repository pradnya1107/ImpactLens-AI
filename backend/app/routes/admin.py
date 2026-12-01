from fastapi import APIRouter, Depends

from app.rbac.permissions import require_roles


router = APIRouter(
    prefix="/api/admin",
    tags=["Admin"]
)


@router.get("/dashboard")
def admin_dashboard(
    current_user: dict = Depends(require_roles("admin"))
):

    return {
        "message": "Welcome to Admin Dashboard",
        "user": current_user["email"],
        "role": current_user["role"],
        "permissions": [
            "Manage Users",
            "View All Research",
            "Manage Reports",
            "View Analytics"
        ]
    }