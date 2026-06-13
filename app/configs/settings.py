from typing import Optional
from pydantic import BaseModel
from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict


class EmailSettings(BaseModel):
    enabled: bool = False
    api_key: str
    sender_email: str
    coach_name: str = "Your Nutrition Coach"
    max_retries: int = 3
    backoff_base_seconds: int = 2


class SmoothieSettings(BaseModel):
    days: int = 7
    max_calories: int = 500
    max_retries: int = 3
    
    dietary_preferences: Optional[str] = None
    
    # Allergen flags
    nut_free: bool = False
    gluten_free: bool = False
    dairy_free: bool = False
    soy_free: bool = False


class ScheduleSettings(BaseModel):
    enabled: bool = True
    day_of_week: int = 0  # 0=Monday, 6=Sunday
    time: str = "09:00"  # HH:MM format
    timezone: str = "UTC"
    recipient_email: str
    recipient_name: str


class Settings(BaseSettings):

    openai_api_key: str

    smoothie: SmoothieSettings

    email: EmailSettings

    schedule: ScheduleSettings

    model_config = SettingsConfigDict(
        env_file=".env",
        env_nested_delimiter="__",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
    )


settings = Settings()
