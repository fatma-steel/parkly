"""Typed environment configuration shared by all services."""

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class BaseServiceSettings(BaseSettings):
    """Base settings loaded from environment variables and optional ``.env``.

    Example::

        settings = BaseServiceSettings()
        print(settings.database_url)
    """

    service_name: str = "service"
    db_schema: str = "public"
    database_url: str = Field(
        "postgresql+asyncpg://parking_app:change-me@localhost:5432/parking_ev",
        validation_alias=AliasChoices("DATABASE_URL"),
    )
    mongo_url: str = Field(
        "mongodb://localhost:27017",
        validation_alias=AliasChoices("MONGO_URL", "MONGO_URI"),
    )
    mongo_db: str = "parking_ev"
    jwt_secret: str = Field("local-development-only-change-me", validation_alias="JWT_SECRET")
    jwt_alg: str = Field("HS256", validation_alias=AliasChoices("JWT_ALG", "JWT_ALGORITHM"))
    access_token_min: int = Field(30, ge=1, validation_alias="ACCESS_TOKEN_MIN")
    internal_token: str = Field("local-development-internal-token", validation_alias="INTERNAL_TOKEN")
    auth_url: str = Field("http://auth-service:8000", validation_alias="AUTH_URL")
    parking_url: str = Field("http://parking-service:8000", validation_alias="PARKING_URL")
    charging_url: str = Field("http://charging-service:8000", validation_alias="CHARGING_URL")
    billing_url: str = Field("http://billing-service:8000", validation_alias="BILLING_URL")
    notification_url: str = Field("http://notification-service:8000", validation_alias="NOTIFICATION_URL")
    reporting_url: str = Field("http://reporting-service:8000", validation_alias="REPORTING_URL")
    media_url: str = Field("http://media-service:8000", validation_alias="MEDIA_URL")
    log_level: str = Field("INFO", validation_alias="LOG_LEVEL")
    audit_enabled: bool = Field(False, validation_alias="AUDIT_ENABLED")
    auto_create_tables: bool = Field(False, validation_alias="AUTO_CREATE_TABLES")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="",
        extra="ignore",
        populate_by_name=True,
    )

    @property
    def mongo_uri(self) -> str:
        return self.mongo_url

    @property
    def jwt_algorithm(self) -> str:
        return self.jwt_alg

    @property
    def parking_service_url(self) -> str:
        return self.parking_url

    @property
    def charging_service_url(self) -> str:
        return self.charging_url

    @property
    def billing_service_url(self) -> str:
        return self.billing_url

    @property
    def notification_service_url(self) -> str:
        return self.notification_url


Settings = BaseServiceSettings
settings = BaseServiceSettings()
