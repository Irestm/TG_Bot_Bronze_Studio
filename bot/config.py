from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    bot_token: str

    # Comma-separated Telegram user ids, e.g. "123456789,987654321"
    admin_ids: str = ""

    # Optional path to a banner image for the /start message (answer_photo).
    # Leave empty to send the welcome message as plain text.
    course_banner_path: str = ""

    # faster-whisper model size for voice-message transcription (see
    # bot/service_layer/transcription_service.py). "small" is a reasonable
    # CPU default; "large-v3" is far more accurate but far slower without a GPU.
    whisper_model_size: str = "small"

    postgres_user: str = "bot"
    postgres_password: str = "bot"
    postgres_db: str = "bot"
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    # Optional remote-control bridge to a personal NABVE1 assistant instance
    # over Tailscale (see bot/adapters/nabve_client.py). Empty by default —
    # the "🤖 NABVE" admin menu just doesn't register when either is unset.
    nabve_base_url: str = ""
    nabve_api_token: str = ""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    @property
    def nabve_configured(self) -> bool:
        return bool(self.nabve_base_url and self.nabve_api_token)

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def admin_id_list(self) -> list[int]:
        return [int(chunk) for chunk in self.admin_ids.split(",") if chunk.strip()]


def get_settings() -> Settings:
    return Settings()
