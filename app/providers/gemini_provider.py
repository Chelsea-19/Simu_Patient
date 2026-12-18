"""Stateless text adapter. The domain router retains all tool and transition authority."""
import json

from app.core.config import get_settings
from app.core.exceptions import LLMGenerationError
from app.providers.base import BaseLLMProvider


def _unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate fields")
    return obj


def _invalid_number(_):
    raise ValueError("Non-finite number")


class GeminiProvider(BaseLLMProvider):
    def __init__(self, api_key=None, *, settings=None):
        settings = settings or get_settings()
        self._api_key = api_key or settings.resolved_gemini_api_key
        if not self._api_key:
            raise ValueError("Configure GEMINI_API_KEY before enabling Gemini")
        self._model = settings.GEMINI_MODEL.removeprefix("models/")
        self._temperature = settings.GEMINI_TEMPERATURE

    def _client(self):
        from google import genai
        from google.genai import types
        return genai.Client(api_key=self._api_key, http_options=types.HttpOptions(
            timeout=30000, retry_options=types.HttpRetryOptions(attempts=1)))

    def _request(self, messages, temperature, as_json):
        from google.genai import types

        client = None
        try:
            instructions, contents = [], []
            for turn in messages:
                role, text = turn["role"], turn["content"]
                if not isinstance(text, str):
                    raise ValueError("This provider supports only text")
                if role == "system":
                    instructions.append(text)
                else:
                    contents.append(types.Content(role={"user": "user", "assistant": "model"}[role],
                                                  parts=[types.Part.from_text(text=text)]))
            if not contents:
                raise ValueError("Missing prompt")
            config = types.GenerateContentConfig(
                temperature=self._temperature if temperature is None else temperature,
                system_instruction="\n".join(instructions) or None,
                response_mime_type="application/json" if as_json else None,
            )
            client = self._client()
            reply = client.models.generate_content(model=self._model, contents=contents, config=config)
            raw = reply.text
            if not isinstance(raw, str) or not raw.strip():
                raise ValueError("Missing response")
            if not as_json:
                return raw
            obj = json.loads(raw, object_pairs_hook=_unique, parse_constant=_invalid_number)
            if not isinstance(obj, dict):
                raise ValueError("Expected JSON object")
            json.dumps(obj, allow_nan=False)
            return obj
        except Exception as exc:
            raise LLMGenerationError(detail="Gemini response unavailable (" + type(exc).__name__ + ")") from None
        finally:
            if client is not None:
                client.close()

    def generate_text(self, messages, *, temperature=None):
        return self._request(messages, temperature, False)

    def generate_json(self, messages, *, temperature=None):
        return self._request(messages, temperature, True)

    def health_check(self):
        try:
            client = self._client()
            try:
                client.models.get(model=self._model)
                return True
            finally:
                client.close()
        except Exception:
            return False
