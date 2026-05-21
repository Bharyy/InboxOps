"""Provider-agnostic LLM client.

Supports Anthropic natively and any OpenAI-compatible provider (Groq, Gemini,
OpenAI) via the openai SDK. The provider is chosen in config (``llm_provider``).

Two capabilities are exposed:
- ``call_tool``: forced structured output via tool/function calling.
- ``complete_text``: plain text completion.

Callers are expected to wrap these in try/except and fall back to rule/template
based logic when no key is configured or the provider errors.
"""

import json
from functools import lru_cache

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class LLMClient:
    def __init__(self):
        settings = get_settings()
        self.provider = settings.llm_provider
        self.model = settings.effective_llm_model
        self.api_key = settings.effective_llm_api_key
        self.base_url = settings.effective_llm_base_url

        if not self.api_key:
            raise RuntimeError(f"No API key configured for provider '{self.provider}'")

        if self.provider == "anthropic":
            import anthropic

            self._anthropic = anthropic.Anthropic(api_key=self.api_key)
            self._openai = None
        else:
            from openai import OpenAI

            kwargs = {"api_key": self.api_key}
            if self.base_url:
                kwargs["base_url"] = self.base_url
            self._openai = OpenAI(**kwargs)
            self._anthropic = None

    def call_tool(
        self,
        system: str,
        user: str,
        tool_name: str,
        tool_description: str,
        parameters: dict,
        max_tokens: int = 300,
    ) -> dict:
        """Force the model to emit structured output matching ``parameters``.

        Returns the parsed tool input as a dict.
        """
        if self.provider == "anthropic":
            response = self._anthropic.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system,
                tools=[
                    {
                        "name": tool_name,
                        "description": tool_description,
                        "input_schema": parameters,
                    }
                ],
                tool_choice={"type": "tool", "name": tool_name},
                messages=[{"role": "user", "content": user}],
            )
            tool_block = next(b for b in response.content if b.type == "tool_use")
            return dict(tool_block.input)

        # OpenAI-compatible (groq / gemini / openai)
        response = self._openai.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            tools=[
                {
                    "type": "function",
                    "function": {
                        "name": tool_name,
                        "description": tool_description,
                        "parameters": parameters,
                    },
                }
            ],
            tool_choice={"type": "function", "function": {"name": tool_name}},
        )
        tool_call = response.choices[0].message.tool_calls[0]
        return json.loads(tool_call.function.arguments)

    def complete_text(self, system: str, user: str, max_tokens: int = 400) -> str:
        if self.provider == "anthropic":
            response = self._anthropic.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
            return response.content[0].text.strip()

        response = self._openai.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return (response.choices[0].message.content or "").strip()


@lru_cache
def get_llm() -> LLMClient:
    return LLMClient()
