from dataclasses import dataclass
from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()


def env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    return default if value is None else value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass
class Settings:
    app_env: str = os.getenv("APP_ENV", "development")
    database_path: str = os.getenv("DATABASE_PATH", "data/studio.sqlite")
    storage_dir: Path = Path(os.getenv("STORAGE_DIR", "storage"))
    dashboard_api_key: str = os.getenv("DASHBOARD_API_KEY", "")
    publishing_enabled: bool = env_bool("PUBLISHING_ENABLED", False)
    auto_publish: bool = env_bool("AUTO_PUBLISH", False)
    auto_publish_platforms: str = os.getenv("AUTO_PUBLISH_PLATFORMS", "youtube,youtube_short,instagram")
    batch_max_size: int = int(os.getenv("BATCH_MAX_SIZE", "10"))
    worker_poll_seconds: float = float(os.getenv("WORKER_POLL_SECONDS", "3"))
    ffprobe_bin: str = os.getenv("FFPROBE_BIN", "ffprobe")
    ffmpeg_bin: str = os.getenv("FFMPEG_BIN", "ffmpeg")

    def validate(self) -> None:
        if self.app_env == "production" and not self.dashboard_api_key:
            raise RuntimeError("DASHBOARD_API_KEY is required in production.")
        if self.batch_max_size < 1 or self.batch_max_size > 50:
            raise RuntimeError("BATCH_MAX_SIZE must be between 1 and 50.")


settings = Settings()
