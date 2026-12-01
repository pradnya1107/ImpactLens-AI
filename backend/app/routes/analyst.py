from fastapi import APIRouter, Depends

from app.rbac.permissions import require_roles


router = APIRouter(
    prefix="/api/analyst",
    tags=["Analyst"]
)


@router.get("/dashboard")
def analyst_dashboard(
    current_user: dict = Depends(
        require_roles("admin", "analyst")
    )
):

    return {
        "message": "Welcome to Analyst Dashboard",
        "user": current_user["email"],
        "role": current_user["role"],
        "permissions": [
            "Create Research",
            "View Own Research",
            "Generate Reports"
        ]
    }