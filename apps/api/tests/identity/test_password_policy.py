import pytest

from agenith.identity.domain.password_policy import validate_password


@pytest.mark.parametrize(
    ("password", "expected_violations"),
    [
        ("Short1!", ["min_length_8"]),
        ("alllowercase1!", ["uppercase_required"]),
        ("ALLUPPERCASE1!", ["lowercase_required"]),
        ("NoNumbers!!", ["number_required"]),
        ("NoSymbols123", ["symbol_required"]),
        ("Str0ng!Pass", []),
        ("short", ["min_length_8", "uppercase_required", "number_required", "symbol_required"]),
    ],
)
def test_validate_password(password: str, expected_violations: list[str]) -> None:
    assert validate_password(password) == expected_violations
