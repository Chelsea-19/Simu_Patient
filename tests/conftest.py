from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def reset_runtime_state(monkeypatch):
    """Keep cached settings and database engines isolated between tests."""
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("GOOGLE_API_KEY", "")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("APP_ROLE", raising=False)

    from app.core.config import get_settings
    import app.db.session as db_session

    get_settings.cache_clear()
    db_session._engine = None
    yield
    get_settings.cache_clear()
    db_session._engine = None
