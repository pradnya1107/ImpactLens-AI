from collections import defaultdict, deque
import time

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.auth.schemas import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.auth.security import create_access_token, get_current_user, verify_password
from app.database.connection import get_users_collection
from app.database.user_repository import create_user, serialize_user


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"],
)

_LOGIN_RATE_LIMIT = 30
_LOGIN_WINDOW_SECONDS = 60
_login_attempts: dict[str, deque[float]] = defaultdict(deque)


def _enforce_login_rate_limit(client_key: str) -> None:
    now = time.monotonic()
    attempts = _login_attempts[client_key]
    while attempts and now - attempts[0] > _LOGIN_WINDOW_SECONDS:
        attempts.popleft()
    if len(attempts) >= _LOGIN_RATE_LIMIT:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please try again shortly.",
        )
    attempts.append(now)


@router.post("/login", response_model=TokenResponse)
def login(user_data: LoginRequest, request: Request):
    client_host = request.client.host if request.client else "unknown"
    _enforce_login_rate_limit(client_host)

    users = get_users_collection()
    if users is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not configured",
        )

    user = users.find_one({"email": user_data.email.lower()})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not verify_password(user_data.password, user.get("password", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    normalized_role = str(user.get("role", "viewer")).strip().lower()
    token = create_access_token({
        "sub": user["email"],
        "role": normalized_role,
    })

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": serialize_user(user),
    }


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: RegisterRequest):
    try:
        return create_user(
            name=user_data.name,
            email=user_data.email,
            password=user_data.password,
            role="viewer",
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        )
    except RuntimeError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(error),
        )


@router.get("/me", response_model=UserResponse)
def read_current_user(current_user: dict = Depends(get_current_user)):
    return {
        "name": current_user.get("name", ""),
        "email": current_user["email"],
        "role": str(current_user["role"]).strip().lower(),
        "is_active": bool(current_user.get("is_active", True)),
    }


@router.post("/logout")
def logout(current_user: dict = Depends(get_current_user)):
    return {
        "message": "Logged out successfully",
        "email": current_user["email"],
    }
