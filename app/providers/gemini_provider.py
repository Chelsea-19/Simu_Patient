"""Stateless text adapter. The domain router retains all tool and transition authority."""
import json
import os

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

    def _request(self, messages, temperature, as_json, *, response_schema=None):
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
            config_kwargs = {
                "temperature": self._temperature if temperature is None else temperature,
                "system_instruction": "\n".join(instructions) or None,
                "response_mime_type": "application/json" if (as_json or response_schema is not None) else None,
            }
            if response_schema is not None:
                config_kwargs["response_json_schema"] = response_schema
            if os.getenv("DEMO_PROJECT"):
                from app.providers.demo_quota import reserve

                reserve(messages)
                config_kwargs["max_output_tokens"] = 2048
            config = types.GenerateContentConfig(**config_kwargs)
            client = self._client()
            reply = client.models.generate_content(model=self._model, contents=contents, config=config)
            self.last_model_version = getattr(reply, "model_version", None)
            usage = getattr(reply, "usage_metadata", None)
            self.last_usage = {
                "input_tokens": int(getattr(usage, "prompt_token_count", 0) or 0) if usage else 0,
                "output_tokens": int(getattr(usage, "candidates_token_count", 0) or 0) if usage else 0,
                "total_tokens": int(getattr(usage, "total_token_count", 0) or 0) if usage else 0,
            }
            raw = reply.text
            if not isinstance(raw, str) or not raw.strip():
                raise ValueError("Missing response")
            if not as_json and response_schema is None:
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

    def generate_structured(self, messages, schema_model, *, temperature=None):
        """Dual-validate Gemini JSON output via response_schema and Pydantic."""
        raw_obj = self._request(
            messages,
            temperature,
            True,
            response_schema=schema_model.model_json_schema(),
        )
        try:
            validated = schema_model.model_validate(raw_obj)
        except Exception as exc:
            raise LLMGenerationError(
                detail="Gemini structured output failed schema validation (" + type(exc).__name__ + ")"
            ) from None
        return validated, {
            "requested_model": self._model,
            "returned_model_version": getattr(self, "last_model_version", None),
            "usage": getattr(self, "last_usage", {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0}),
        }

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
