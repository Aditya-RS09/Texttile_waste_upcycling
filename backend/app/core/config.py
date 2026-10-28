"""All settings come from environment variables / the .env file.

Secrets (JWT, OpenAI, Razorpay, DB password) only ever live here on the
server, never in the React or Flutter apps (PPT slide 12).
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

# Fine for local development only. app/main.py warns while this is still in use.
DEV_JWT_SECRET = "dev-only-insecure-secret-change-me-before-deploy"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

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

    @property
    def razorpay_enabled(self) -> bool:
        """Real Razorpay (test mode) when both keys are set; otherwise simulated payments.
        Unsetting the keys is also the rollback switch for the payments phase."""
        return bool(self.razorpay_key_id and self.razorpay_key_secret)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
