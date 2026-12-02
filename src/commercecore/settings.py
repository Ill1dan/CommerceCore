"""Environment configuration for CommerceCore."""

from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Load CommerceCore settings from environment variables."""

    model_config = SettingsConfigDict(env_prefix="COMMERCECORE_")

    environment: Literal["development", "testing", "ci", "staging", "production"]


class RuntimeSettings(Settings):
    """Settings required by the CommerceCore application process."""

    database_url: SecretStr


class MigrationSettings(Settings):
    """Settings required by the CommerceCore migration process."""

    migration_database_url: SecretStr
