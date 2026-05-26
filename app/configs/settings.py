from pydantic import BaseModel
from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict


class EmailSettings(BaseModel):
    enabled: bool = False
    sendgrid_api_key: str
    sender_email: str
    coach_name: str = "Your Nutrition Coach"
    max_retries: int = 3
    backoff_base_seconds: int = 2


class SmoothieSettings(BaseModel):
    days: int = 7
    max_calories: int = 500
    nut_free: bool = False
    max_retries: int = 3
    dietary_preferences: str | None = None


class Settings(BaseSettings):

    openai_api_key: str

    smoothie: SmoothieSettings

    email: EmailSettings

    model_config = SettingsConfigDict(
        env_file=".env",
        env_nested_delimiter="__",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
    )


settings = Settings()
