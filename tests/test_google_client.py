"""Run after applying google_client.patch and installing the updated requirements."""
from unittest.mock import patch
import pytest
from app.core.config import AppSettings
from app.core.exceptions import LLMGenerationError
from app.providers.factory import get_llm_provider


def factory():
    settings = AppSettings(LLM_PROVIDER="gemini", GEMINI_MODEL="models/stub", GEMINI_API_KEY="fake")
    return get_llm_provider(settings=settings)


@patch("google.genai.Client")
def test_roles_and_config(client):
    provider = factory()
    call = client.return_value.models.generate_content
    call.return_value.text = '{"ok":true}'
    turns = [dict(role=r, content=r) for r in ("system", "user", "assistant", "user")]
    assert provider.generate_json(turns, temperature=0) == {"ok": True}
    kwargs = call.call_args.kwargs
    assert kwargs["model"] == "stub"
    assert [x.role for x in kwargs["contents"]] == ["user", "model", "user"]
    assert kwargs["config"].system_instruction == "system"
    assert kwargs["config"].temperature == 0
    assert kwargs["config"].response_mime_type == "application/json"
    assert client.call_args.kwargs["http_options"].retry_options.attempts == 1
    client.return_value.close.assert_called_once()
    call.return_value.text = "hello"
    assert provider.generate_text(turns) == "hello"
    assert provider.health_check()


@pytest.mark.parametrize("raw", ["", "[]", '{"a":1,"a":2}', '{"a":NaN}', '{"a":1e1000}', 'secret{ }'])
@patch("google.genai.Client")
def test_bad_output_is_suppressed(client, raw):
    client.return_value.models.generate_content.return_value.text = raw
    with pytest.raises(LLMGenerationError) as err:
        factory().generate_json([dict(role="user", content="secret")])
    assert "secret" not in str(err.value)
    client.return_value.close.assert_called_once()
