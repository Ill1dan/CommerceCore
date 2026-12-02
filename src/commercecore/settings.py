"""Environment configuration for CommerceCore."""

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Load CommerceCore settings from environment variables."""

    model_config = SettingsConfigDict(env_prefix="COMMERCECORE_")

    environment: Literal["development", "testing", "ci", "staging", "production"]
