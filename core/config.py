from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Campaign Control Center"

    # Required (must come from .env)
    POSTGRES_URL: str
    REDIS_URL: str
    VECTOR_DB_URL: str

    # Azure OpenAI
    AZURE_OPENAI_ENDPOINT: str
    AZURE_OPENAI_API_KEY: str
    AZURE_OPENAI_DEPLOYMENT: str
    AZURE_OPENAI_API_VERSION: str
    

    # Optional
    ENV: str = "dev"

    # Load from .env file
    model_config = SettingsConfigDict(
        env_file="./.env",
        env_file_encoding="utf-8"
    )

settings = Settings()


# Optional debug (remove after verification)
print("Loaded DB URL:", settings.POSTGRES_URL)