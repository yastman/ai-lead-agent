"""LiteLLM adapter — wraps litellm.acompletion (async) and returns parsed JSON or None."""

from __future__ import annotations

import json
from typing import Any

import litellm
import structlog

logger = structlog.get_logger(__name__)


class LiteLLMClient:
    def __init__(self, model: str, api_key: str = "", timeout: int = 30) -> None:
        self.model = model
        self.api_key = api_key
        self.timeout = timeout

    async def complete(self, messages: list[dict[str, str]]) -> dict[str, Any] | None:
        """Call LiteLLM (async) and return parsed JSON dict, or None on any failure.

        First attempt requests a JSON object via ``response_format``. Some providers
        (e.g. certain Anthropic/Gemini routes) reject that parameter, so on failure we
        retry once without it before giving up and triggering the deterministic fallback.
        """
        content = await self._call(messages, use_response_format=True)
        if content is None:
            content = await self._call(messages, use_response_format=False)
        if content is None:
            return None

        try:
            parsed = json.loads(content)
        except json.JSONDecodeError as exc:
            logger.warning("llm_invalid_json", error=str(exc))
            return None

        logger.info("llm_response_ok", model=self.model)
        return parsed

    async def _call(
        self, messages: list[dict[str, str]], *, use_response_format: bool
    ) -> str | None:
        """Single LiteLLM call. Returns the raw message content or None on error."""
        try:
            kwargs: dict[str, Any] = {
                "model": self.model,
                "messages": messages,
                "timeout": self.timeout,
            }
            if use_response_format:
                kwargs["response_format"] = {"type": "json_object"}
            if self.api_key:
                kwargs["api_key"] = self.api_key

            response = await litellm.acompletion(**kwargs)
            return response.choices[0].message.content  # OpenAI-shaped
        except Exception as exc:
            # litellm maps all provider errors to OpenAI-style exceptions
            logger.warning(
                "llm_unavailable", error=str(exc), response_format=use_response_format
            )
            return None
