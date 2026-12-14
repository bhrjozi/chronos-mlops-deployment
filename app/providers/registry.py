from app.config import Settings
from app.providers.base import ModelProvider
from app.providers.chronos import ChronosProvider


def create_provider(settings: Settings) -> ModelProvider:
    model_type = settings.model_type.lower()

    if model_type in {"chronos", "chronos2", "chronos-2"}:
        return ChronosProvider()

    raise ValueError(f"Unsupported MODEL_TYPE: {settings.model_type}")
