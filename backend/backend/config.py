"""Application settings loaded from environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./mentoros.db"
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    ]
    cors_origin_regex: str = r"chrome-extension://.*"
    app_name: str = "MentorOS Alpha"
    debug: bool = False

    # Demo-mode auth. Parent-facing endpoints require `Bearer demo_parent_token`
    # while `demo_mode` is on; flipping it off reserves a 501 slot for real auth.
    demo_mode: bool = True
    demo_parent_token: str = "demo-parent-001"
    demo_child_token: str = "demo-child-001"

    model_config = {"env_prefix": "MENTOROS_"}


settings = Settings()
