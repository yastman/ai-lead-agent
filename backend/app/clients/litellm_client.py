"""LiteLLM adapter — wraps litellm.completion and returns parsed JSON or None."""

from __future__ import annotations

import json
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


class LiteLLMClient:
    def __init__(self, model: str, api_key: str = "", timeout: int = 30) -> None:
        self.model = model
        self.api_key = api_key
        self.timeout = timeout

    async def complete(self, messages: list[dict[str, str]]) -> dict[str, Any] | None:
        """Call LiteLLM and return parsed JSON dict, or None on any failure.

        Uses the native async entrypoint (``litellm.acompletion``) so the
        FastAPI event loop is never blocked while waiting on the provider.
        """
        try:
            import litellm  # imported lazily so tests can mock at module level

            kwargs: dict[str, Any] = {
                "model": self.model,
                "messages": messages,
                "response_format": {"type": "json_object"},
                "timeout": self.timeout,
            }
            if self.api_key:
                kwargs["api_key"] = self.api_key

            response = await litellm.acompletion(**kwargs)
            content = response.choices[0].message.content  # OpenAI-shaped
            parsed = json.loads(content)
            logger.info("llm_response_ok", model=self.model)
            return parsed
        except json.JSONDecodeError as exc:
            logger.warning("llm_invalid_json", error=str(exc))
            return None
        except Exception as exc:
            # litellm maps all provider errors to OpenAI-style exceptions
            logger.warning("llm_unavailable", error=str(exc))
            return None
