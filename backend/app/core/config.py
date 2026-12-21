from datetime import date
from typing import Annotated, Literal, Self

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from sqlalchemy import URL

from app.domain.services.program_norms import ProgramNorms
from app.engine.config import EngineConfig

_PLACEHOLDERS = {"", "changeme", "change-me", "password", "postgres"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    environment: Literal["dev", "prod"] = "dev"

    bot_token: SecretStr
    webapp_url: str = ""
    # Set when a free tunnel serves the app: its address replaces webapp_url.
    tunnel_metrics_url: str = ""
    allowed_telegram_ids: Annotated[frozenset[int], NoDecode] = frozenset()
    # Who sees the admin screen and is told about feedback.
    admin_telegram_ids: Annotated[frozenset[int], NoDecode] = frozenset()
    # Only this Telegram username may approve the access requests (besides being an admin).
    approver_username: str = "Ne_problem"
    # A person who was denied may ask again after this many days.
    access_retry_days: int = 7
    init_data_ttl_seconds: int = 24 * 60 * 60
    # "Last seen" is rewritten at most this often per user.
    last_seen_interval_seconds: int = 5 * 60
    # An account nobody opens for this long is deleted, after a warning this many days before.
    inactive_days: int = 730
    inactive_warning_days: int = 30
    feedback_max_length: int = 2000
    # The bot's survey: only people whose first workout is on or after this day are asked.
    survey_start_on: date = date(2026, 12, 22)
    survey_hour: int = 18  # local hour from which a question may be sent
    survey_window_hours: int = 3
    survey_days: tuple[int, int, int] = (1, 7, 21)  # after the first workout
    survey_grace_days: int = 3  # a touch that is later than this is skipped, not caught up
    survey_gap_days: int = 5  # between two touches
    survey_gone_days: int = 10  # without opening the app, a person counts as gone
    survey_idle_days: int = 3  # registered and still no workout
    survey_text_max_length: int = 1000
    survey_text_hours: int = 24  # how long the bot waits for words after "I will write"
    # The longest period the admin statistics may look back.
    admin_stats_max_days: int = 365

    # Pictures for stories are kept this long, in this folder.
    share_dir: str = "/tmp/trainy-shares"
    share_ttl_seconds: int = 24 * 60 * 60

    # Pictures of the user's own exercises: a folder that survives restarts.
    exercise_image_dir: str = "/data/exercise-images"
    exercise_image_max_bytes: int = 600_000

    exercise_image_base_url: str = (
        "https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/exercises/"
    )
    rest_compound_seconds: int = 150
    rest_isolation_seconds: int = 120
    rest_warmup_seconds: int = 60
    # A "rest is over" message disappears on its own after this long.
    rest_message_ttl_seconds: int = 600
    # A workout with no new sets for this long is finished by itself.
    # "It hurts": when to ask how it is now.
    pain_ask_days: int = 14
    auto_finish_hours: int = 4
    search_similarity_threshold: float = 0.4

    engine: EngineConfig = EngineConfig()
    program_norms: ProgramNorms = ProgramNorms()

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "trainy"
    postgres_password: SecretStr
    postgres_db: str = "trainy"

    @field_validator("allowed_telegram_ids", "admin_telegram_ids", mode="before")
    @classmethod
    def _split_ids(cls, value: object) -> object:
        if isinstance(value, str):
            return [part.strip() for part in value.split(",") if part.strip()]
        return value

    @model_validator(mode="after")
    def _reject_placeholders_in_prod(self) -> Self:
        if self.environment == "prod":
            for name in ("bot_token", "postgres_password"):
                if getattr(self, name).get_secret_value().lower() in _PLACEHOLDERS:
                    raise ValueError(f"{name} is a placeholder")
        return self

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+asyncpg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )
