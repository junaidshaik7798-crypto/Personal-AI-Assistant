"""Thin wrapper around the Anthropic API so every module calls Claude the
same way, with one place to change models / error handling / retries.
"""
from __future__ import annotations

import anthropic

from config import settings


class ClaudeClient:
    def __init__(self):
        if not settings.anthropic_api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. Copy .env.example to .env "
                "and add your key before using AI-powered features."
            )
        self._client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    def ask(self, prompt: str, system: str = "", max_tokens: int = 1024) -> str:
        """Send a single-turn prompt to Claude and return the text response."""
        response = self._client.messages.create(
            model=settings.claude_model,
            max_tokens=max_tokens,
            system=system or None,
            messages=[{"role": "user", "content": prompt}],
        )
        return "".join(
            block.text for block in response.content if block.type == "text"
        ).strip()


# Lazily instantiated so importing this module never requires an API key
_client: ClaudeClient | None = None


def get_client() -> ClaudeClient:
    global _client
    if _client is None:
        _client = ClaudeClient()
    return _client
