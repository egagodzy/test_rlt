from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class BotSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra='ignore',
    )
    
    BOT_TOKEN: str = Field(...)
    PERPLEXITY_API_KEY: str = Field(...)


bot_settings = BotSettings()