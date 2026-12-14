"""Testy JEDNOSTKOWE konfiguracji — walidator ścieżki do modelu."""
from pathlib import Path

from config import PROJECT_ROOT, Settings


def test_relative_model_path_is_resolved_against_project_root():
    settings = Settings(model_path="models/cokolwiek")

    assert settings.model_path.is_absolute()
    assert settings.model_path == PROJECT_ROOT / "models" / "cokolwiek"


def test_absolute_model_path_is_left_unchanged():
    absolute = Path("C:/modele/x").resolve()

    settings = Settings(model_path=absolute)

    assert settings.model_path == absolute
