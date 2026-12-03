from fastapi import APIRouter, Depends

from app.database.connection import get_database
from app.database.repository import get_user_research
from app.rbac.permissions import require_roles


router = APIRouter(
    prefix="/api/analyst",
    tags=["Analyst"],
)


@router.get("/dashboard")
def analyst_dashboard(
    current_user: dict = Depends(require_roles("admin", "analyst")),
):
    total_runs = 0
    recent_runs = []

    if get_database() is not None:
        try:
            runs = get_user_research(current_user["email"], limit=10)
            total_runs = len(runs)
            recent_runs = [
                {
                    "research_id": r["research_id"],
                    "question": r.get("question", ""),
                    "status": r.get("status", ""),
                    "visibility": r.get("visibility", "private"),
                    "created_at": r.get("created_at"),
                }
                for r in runs[:5]
            ]
        except RuntimeError:
            pass

    return {
        "message": "Welcome to Analyst Dashboard",
        "user": current_user["email"],
        "role": str(current_user["role"]).strip().lower(),
        "permissions": [
            "Create Research",
            "View Own Research",
            "Generate Reports",
        ],
        "stats": {
            "total_runs": total_runs,
        },
        "recent_runs": recent_runs,
    }
