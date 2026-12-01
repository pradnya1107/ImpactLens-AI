import pytest
from fastapi.security import HTTPAuthorizationCredentials

from app.auth.security import create_access_token, get_current_user


@pytest.mark.parametrize("role", ["Admin", "Analyst", "Viewer"])
def test_access_token_authentication_preserves_roles(role):
    token = create_access_token({
        "sub": "user@example.com",
        "role": role,
    })
    credentials = HTTPAuthorizationCredentials(
        scheme="Bearer",
        credentials=token,
    )

    user = get_current_user(credentials)

    assert user == {
        "email": "user@example.com",
        "role": role,
    }
