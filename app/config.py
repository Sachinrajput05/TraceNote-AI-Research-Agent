from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "TraceNote"
    database_url: str = "sqlite:///./research.db"
    answer_mode: Literal["qwen", "extractive"] = "qwen"
    qwen_model: str = "Qwen/Qwen2.5-1.5B-Instruct"
    qwen_device: Literal["auto", "cpu", "cuda"] = "auto"
    max_new_tokens: int = Field(200, ge=16, le=512)
    request_timeout: int = Field(10, ge=1, le=60)
    request_delay_seconds: float = Field(0.7, ge=0, le=10)
    user_agent: str = "TraceNote/2.0 (educational research assistant)"
    use_playwright: bool = False
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
