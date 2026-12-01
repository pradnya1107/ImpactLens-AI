import pytest
from pydantic import SecretStr, ValidationError

from app.config import Settings


TEST_SECRET = "t" * 32


def build_settings(**overrides) -> Settings:
    values = {"JWT_SECRET_KEY": TEST_SECRET}
    values.update(overrides)
    return Settings(
        _env_file=None,
        **values,
    )


def test_debug_defaults_to_false():
    assert build_settings().DEBUG is False


def test_jwt_secret_requires_at_least_32_characters():
    with pytest.raises(ValidationError, match="at least 32 characters"):
        build_settings(JWT_SECRET_KEY="s" * 31)


def test_jwt_secret_is_stored_as_secret():
    assert isinstance(build_settings().JWT_SECRET_KEY, SecretStr)


def test_jwt_algorithm_accepts_supported_hmac_algorithm():
    assert build_settings(JWT_ALGORITHM="HS512").JWT_ALGORITHM == "HS512"


def test_jwt_algorithm_rejects_unsupported_algorithm():
    with pytest.raises(ValidationError):
        build_settings(JWT_ALGORITHM="RS256")


@pytest.mark.parametrize("expiration", [0, -1])
def test_access_token_expiration_must_be_positive(expiration):
    with pytest.raises(ValidationError):
        build_settings(ACCESS_TOKEN_EXPIRE_MINUTES=expiration)
