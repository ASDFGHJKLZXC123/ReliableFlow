from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = (
        "postgresql+asyncpg://reliableflow:reliableflow_dev_password@localhost:5432/reliableflow"
    )
    redis_url: str = "redis://localhost:6379/0"
    reliableflow_env: str = "development"
    reliableflow_api_host: str = "0.0.0.0"
    reliableflow_api_port: int = 8000

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
