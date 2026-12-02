from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # SQLite by default. Any SQLAlchemy URL works, e.g. mysql+pymysql://user:pass@host/db
    database_url: str = "sqlite:///./g23.db"

    jwt_secret: str = "dev-only-secret-change-me-in-env-file-32b"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60

    model_config = {"env_prefix": "G23_", "env_file": ".env"}


settings = Settings()
