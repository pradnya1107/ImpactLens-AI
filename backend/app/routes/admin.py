from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.auth.schemas import UserCreate, UserResponse, UserUpdate
from app.database.connection import get_database
from app.database.repository import list_all_research
from app.database.user_repository import create_user, list_users, update_user_role_or_status
from app.rbac.permissions import require_roles


router = APIRouter(
    prefix="/api/admin",
    tags=["Admin"],
)


@router.get("/dashboard")
def admin_dashboard(current_user: dict = Depends(require_roles("admin"))):
    user_summary = {"total_users": 0, "active_users": 0, "by_role": {}}
    research_summary = {"total_runs": 0, "shared_runs": 0}

    if get_database() is not None:
        try:
            users = list_users()
            user_summary["total_users"] = len(users)
            user_summary["active_users"] = sum(1 for u in users if u["is_active"])
            by_role: dict[str, int] = {}
            for user in users:
                role = user["role"]
                by_role[role] = by_role.get(role, 0) + 1
            user_summary["by_role"] = by_role
        except RuntimeError:
            pass

        try:
            runs = list_all_research(limit=100)
            research_summary["total_runs"] = len(runs)
            research_summary["shared_runs"] = sum(
                1 for r in runs if r.get("visibility") == "shared"
            )
        except RuntimeError:
            pass

    return {
        "message": "Welcome to Admin Dashboard",
        "user": current_user["email"],
        "role": str(current_user["role"]).strip().lower(),
        "permissions": [
            "Manage Users",
            "View All Research",
            "Manage Reports",
            "View Analytics",
        ],
        "stats": {
            "users": user_summary,
            "research": research_summary,
        },
    }


@router.get("/users", response_model=list[UserResponse])
def get_all_users(current_user: dict = Depends(require_roles("admin"))):
    try:
        return list_users()
    except RuntimeError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        )


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def admin_create_user(
    payload: UserCreate,
    current_user: dict = Depends(require_roles("admin")),
):
    try:
        return create_user(
            name=payload.name,
            email=payload.email,
            password=payload.password,
            role=payload.role,
        )
    except ValueError as error:
        detail = str(error)
        code = status.HTTP_409_CONFLICT if "already exists" in detail else status.HTTP_400_BAD_REQUEST
        raise HTTPException(status_code=code, detail=detail)
    except RuntimeError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        )


@router.patch("/users/{email}", response_model=UserResponse)
def admin_update_user(
    email: str,
    payload: UserUpdate,
    current_user: dict = Depends(require_roles("admin")),
):
    target_email = email.strip().lower()
    actor_email = current_user["email"].strip().lower()

    if target_email == actor_email:
        if payload.is_active is False:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Admins cannot deactivate their own account.",
            )
        if payload.role is not None and payload.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Admins cannot remove their own admin role.",
            )

    try:
        updated = update_user_role_or_status(
            email=target_email,
            role=payload.role,
            is_active=payload.is_active,
        )
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))
    except RuntimeError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        )

    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    return updated


@router.get("/research")
def admin_all_research(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: dict = Depends(require_roles("admin")),
):
    try:
        records = list_all_research(limit=limit)
        return {
            "total": len(records),
            "research_runs": records,
        }
    except RuntimeError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        )
