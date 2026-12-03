from fastapi import Depends, HTTPException, status

from app.auth.security import get_current_user


def require_roles(*allowed_roles: str):
    normalized_allowed = {role.strip().lower() for role in allowed_roles}

    def role_checker(
        current_user: dict = Depends(get_current_user),
    ):
        user_role = str(current_user.get("role", "")).strip().lower()

        if user_role not in normalized_allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource",
            )

        return current_user

    return role_checker
