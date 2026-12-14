import pytest

from app.config import Settings
from app.providers.chronos import ChronosProvider
from app.providers.registry import create_provider


@pytest.mark.parametrize("model_type", ["chronos", "chronos2", "chronos-2"])
def test_chronos_aliases_resolve_to_provider(model_type, tmp_path):
    settings = Settings(model_type=model_type, models_dir=str(tmp_path))
    assert isinstance(create_provider(settings), ChronosProvider)


@pytest.mark.parametrize("model_type", ["chronos", "chronos2", "chronos-2"])
def test_model_path_prefers_local_checkpoint(monkeypatch, tmp_path, model_type):
    checkpoint_dir = tmp_path / "chronos"
    checkpoint_dir.mkdir()
    monkeypatch.setenv("MODEL_TYPE", model_type)
    monkeypatch.setenv("MODELS_DIR", str(tmp_path))
    monkeypatch.delenv("MODEL_ID", raising=False)

    settings = Settings.from_env()

    assert settings.model_path() == str(checkpoint_dir)


@pytest.mark.parametrize("model_type", ["chronos", "chronos2", "chronos-2"])
def test_model_path_falls_back_to_hugging_face_id(monkeypatch, tmp_path, model_type):
    monkeypatch.setenv("MODEL_TYPE", model_type)
    monkeypatch.setenv("MODELS_DIR", str(tmp_path))
    monkeypatch.delenv("MODEL_ID", raising=False)

    settings = Settings.from_env()

    assert settings.model_path() == "amazon/chronos-2"


def test_settings_read_environment_and_normalize_model_type(monkeypatch, tmp_path):
    monkeypatch.setenv("MODEL_TYPE", "CHRONOS-2")
    monkeypatch.setenv("MODELS_DIR", str(tmp_path))
    monkeypatch.setenv("API_KEY", "test-key")
    monkeypatch.setenv("APP_VERSION", "test-version")
    monkeypatch.delenv("MODEL_ID", raising=False)

    settings = Settings.from_env()

    assert settings.model_type == "chronos-2"
    assert settings.model_path() == "amazon/chronos-2"
    assert settings.api_key == "test-key"
    assert settings.app_version == "test-version"


@pytest.mark.parametrize("model_type", ["timesfm", "kronos", "timestral"])
def test_removed_model_families_are_rejected(model_type):
    with pytest.raises(ValueError, match="Unsupported MODEL_TYPE"):
        create_provider(Settings(model_type=model_type))
