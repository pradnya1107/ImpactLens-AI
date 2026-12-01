from fastapi import APIRouter, Depends

from app.rbac.permissions import require_roles


router = APIRouter(
    prefix="/api/research",
    tags=["Research"]
)


@router.get("/")
def research_dashboard(
    current_user: dict = Depends(
        require_roles("admin", "analyst")
    )
):

    return {
        "message": "Research access granted",
        "user": current_user["email"],
        "role": current_user["role"]
    }