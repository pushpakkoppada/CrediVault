from pathlib import Path

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(ROOT / ".env", ROOT / ".env.supabase"),
        env_file_encoding="utf-8", extra="ignore",
    )

    postgres_host: str = "127.0.0.1"
    postgres_port: int = Field(5432, ge=1, le=65535)
    postgres_db: str = "credivault"
    postgres_user: str = "credivault"
    postgres_password: SecretStr = SecretStr("")
    postgres_sslmode: str = "prefer"
    session_cookie_secure: bool = False
    document_storage_path: Path = ROOT / "uploads"
    workspace_records_path: Path = ROOT / ".credivault-local" / "workspace.sqlite3"
    gemini_api_key: SecretStr = Field(default=SecretStr(""), validation_alias=AliasChoices("GEMINI_API_KEY", "GOOGLE_API_KEY"))
    gemini_model: str = Field("gemini-3.5-flash-lite", pattern=r"^[a-zA-Z0-9._-]+$")

    def database_connect_args(self, timeout: int = 5) -> dict[str, int | None]:
        args: dict[str, int | None] = {"connect_timeout": timeout}
        if self.postgres_host.endswith(".pooler.supabase.com") and self.postgres_port == 6543:
            # Supabase transaction pooling does not support prepared statements.
            args["prepare_threshold"] = None
        return args

    def database_url(self) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host, port=self.postgres_port, database=self.postgres_db,
            query={"sslmode": self.postgres_sslmode},
        )

