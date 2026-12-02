"""All settings come from environment variables / the .env file.

Secrets (JWT, OpenAI, Razorpay, DB password) only ever live here on the
server, never in the React or Flutter apps (PPT slide 12).
"""

from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Fine for local development only. app/main.py warns while this is still in use.
DEV_JWT_SECRET = "dev-only-insecure-secret-change-me-before-deploy"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    database_url: str = "mysql+pymysql://reweave:reweave@localhost:3306/reweave"

    jwt_secret: str = DEV_JWT_SECRET
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7  # one week, so the demo never logs you out

    cors_origins: str = "http://localhost:3000"

    platform_fee_percent: int = 5
    reservation_minutes: int = 15  # how long a lot is held for a buyer who is paying
    upload_dir: str = "uploads"

    # Week 2: AI + payments
    openai_api_key: str | None = None
    # any vision-capable model your key can use; check the OpenAI dashboard for current names/prices
    openai_model: str = "gpt-5.5"
    ai_timeout_seconds: float = 20  # after this the seller gets the rule-based draft instead
    razorpay_key_id: str | None = None
    razorpay_key_secret: str | None = None
    razorpay_webhook_secret: str | None = None

    @model_validator(mode="after")
    def validate_razorpay_configuration(self) -> "Settings":
        configured = [bool(value and value.strip()) for value in (
            self.razorpay_key_id, self.razorpay_key_secret, self.razorpay_webhook_secret,
        )]
        if any(configured) and not all(configured):
            raise ValueError("Set all three Razorpay settings or leave all three empty for simulation.")
        if all(configured) and not self.razorpay_key_id.startswith("rzp_test_"):
            raise ValueError("ReWeave checkout requires a Razorpay test-mode key ID.")
        return self

    @property
    def razorpay_enabled(self) -> bool:
        """The key pair and webhook secret are validated together at startup."""
        return all(value and value.strip() for value in (
            self.razorpay_key_id, self.razorpay_key_secret, self.razorpay_webhook_secret,
        ))

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
