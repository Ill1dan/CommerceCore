import pytest
from pydantic import ValidationError

from commercecore.settings import MigrationSettings, RuntimeSettings, Settings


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


def test_runtime_database_url_is_masked(monkeypatch: pytest.MonkeyPatch) -> None:
    url = "postgresql+asyncpg://app:example-password@localhost/commercecore"
    monkeypatch.setenv("COMMERCECORE_ENVIRONMENT", "testing")
    monkeypatch.setenv("COMMERCECORE_DATABASE_URL", url)
    monkeypatch.delenv("COMMERCECORE_MIGRATION_DATABASE_URL", raising=False)

    settings = RuntimeSettings()

    assert settings.database_url.get_secret_value() == url
    assert "example-password" not in repr(settings)
    assert "example-password" not in settings.model_dump_json()


def test_runtime_requires_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("COMMERCECORE_ENVIRONMENT", "testing")
    monkeypatch.delenv("COMMERCECORE_DATABASE_URL", raising=False)

    with pytest.raises(ValidationError) as exc_info:
        RuntimeSettings()

    assert any(
        error["loc"] == ("database_url",) and error["type"] == "missing"
        for error in exc_info.value.errors()
    )


def test_migration_loads_its_own_url(monkeypatch: pytest.MonkeyPatch) -> None:
    url = "postgresql+psycopg://migrator:example-secret@localhost/commercecore"
    monkeypatch.setenv("COMMERCECORE_ENVIRONMENT", "testing")
    monkeypatch.setenv("COMMERCECORE_MIGRATION_DATABASE_URL", url)
    monkeypatch.delenv("COMMERCECORE_DATABASE_URL", raising=False)

    settings = MigrationSettings()

    assert settings.migration_database_url.get_secret_value() == url
    assert "example-secret" not in repr(settings)
    assert "example-secret" not in settings.model_dump_json()


def test_runtime_url_cannot_supply_migration_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("COMMERCECORE_ENVIRONMENT", "testing")
    monkeypatch.setenv(
        "COMMERCECORE_DATABASE_URL",
        "postgresql+asyncpg://app:example-password@localhost/commercecore",
    )
    monkeypatch.delenv("COMMERCECORE_MIGRATION_DATABASE_URL", raising=False)

    with pytest.raises(ValidationError) as exc_info:
        MigrationSettings()

    assert any(
        error["loc"] == ("migration_database_url",) and error["type"] == "missing"
        for error in exc_info.value.errors()
    )
