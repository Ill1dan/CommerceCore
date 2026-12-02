import pytest
from pydantic import ValidationError

from commercecore.settings import Settings


@pytest.mark.parametrize(
    "environment", ["development", "testing", "ci", "staging", "production"]
)
def test_accepts_supported_environment(
    monkeypatch: pytest.MonkeyPatch, environment: str
) -> None:
    monkeypatch.setenv("COMMERCECORE_ENVIRONMENT", environment)

    assert Settings().environment == environment


@pytest.mark.parametrize(
    ("value", "expected_error"),
    [("prodution", "literal_error"), (None, "missing")],
    ids=["misspelled", "missing"],
)
def test_rejects_invalid_environment(
    monkeypatch: pytest.MonkeyPatch, value: str | None, expected_error: str
) -> None:
    if value is None:
        monkeypatch.delenv("COMMERCECORE_ENVIRONMENT", raising=False)
    else:
        monkeypatch.setenv("COMMERCECORE_ENVIRONMENT", value)

    with pytest.raises(ValidationError) as exc_info:
        Settings()

    assert any(
        error["loc"] == ("environment",) and error["type"] == expected_error
        for error in exc_info.value.errors()
    )
