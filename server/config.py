"""
Deskbot Server Config
Loads from weatherbot.env (one directory above this file).
"""
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

_ENV_FILE = Path(__file__).parent.parent / "weatherbot.env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(_ENV_FILE), extra="ignore")

    # LLM
    llm_provider: str = "openrouter"
    llm_model: str = "nvidia/nemotron-3-super-120b-a12b:free"

    # Server
    server_host: str = "0.0.0.0"
    server_port: int = 8000

    # LLM API keys
    openrouter_api_key: str = ""
    groq_api_key: str = ""
    openai_api_key: str = ""
    deepseek_api_key: str = ""
    anthropic_api_key: str = ""

    # Skills
    openweather_api_key: str = ""
    default_city: str = "Hyderabad"
    news_api_key: str = ""
    home_assistant_url: str = ""
    home_assistant_token: str = ""
    google_sheet_id: str = ""
    whatsapp_api_key: str = ""
    whatsapp_phone_id: str = ""

    # Memory
    memory_db_path: str = "memory/agent_memory.db"


settings = Settings()
