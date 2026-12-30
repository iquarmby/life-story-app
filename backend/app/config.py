import os
from dataclasses import dataclass

ORIGIN = "http://localhost:5173"


@dataclass(frozen=True)
class Settings:
    host: str = "127.0.0.1"
    port: int = 8000
    mode: str = "mock"

    @classmethod
    def load(cls) -> "Settings":
        defaults = {
            "APP_HOST": cls.host,
            "APP_PORT": str(cls.port),
            "ALLOWED_ORIGINS": ORIGIN,
            "AI_MODE": cls.mode,
            "ALLOW_CLOUD": "false",
            "LLM_PROVIDER": "mock",
            "STT_PROVIDER": "mock",
            "TTS_PROVIDER": "mock",
            "MUSIC_MODE": "fixture_only",
        }
        for key, value in defaults.items():
            if os.getenv(key, value) != value:
                raise ValueError(f"Unsupported local setting: {key}")
        return cls()
