from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(slots=True)
class Settings:
    model_type: str = "chronos"
    models_dir: str = "/app/models"
    model_id: str = "amazon/chronos-2"
    api_key: str = "unitshub-secret"
    app_version: str = "2.0.0"

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            model_type=os.getenv("MODEL_TYPE", "chronos").lower(),
            models_dir=os.getenv("MODELS_DIR", "/app/models"),
            model_id=os.getenv("MODEL_ID", "amazon/chronos-2"),
            api_key=os.getenv("API_KEY", "unitshub-secret"),
            app_version=os.getenv("APP_VERSION", "2.0.0"),
        )

    def model_path(self) -> str:
        local_path = os.path.join(self.models_dir, "chronos")

        if os.path.isdir(local_path):
            return local_path

        return self.model_id
