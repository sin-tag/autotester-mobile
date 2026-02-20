"""Multi-provider LLM interface wrapping LiteLLM.

Replaces MobileAgent's direct OpenAI HTTP calls and the abstract
LlmWrapper/MultimodalLlmWrapper pattern with a unified async interface
that supports all providers through a single chat() method.

LiteLLM model format: "provider/model_name"
  - "openai/gpt-4o", "azure/gpt-4o", "google/gemini-1.5-pro"
  - "bedrock/anthropic.claude-3-5-sonnet", "ollama/llava"
  - "openrouter/openai/gpt-4o"
"""

import base64
import logging
from pathlib import Path
from typing import Optional

import litellm
from litellm import acompletion

from app.core.llm.cost_tracker import CostTracker
from app.core.llm.model_selector import ModelSelector
from app.models.llm_provider import LLMProviderConfig

logger = logging.getLogger(__name__)

# Suppress verbose LiteLLM logging
litellm.suppress_debug_info = True
litellm.drop_params = True  # Gracefully ignore unsupported params per provider


def encode_image_base64(image_path: str) -> str:
    """Encode an image file to base64 data URI."""
    suffix = Path(image_path).suffix.lower()
    mime_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
    mime = mime_map.get(suffix, "image/png")
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return f"data:{mime};base64,{b64}"


class LLMProvider:
    """Unified LLM provider supporting text and vision calls."""

    def __init__(self, config: LLMProviderConfig, cost_tracker: CostTracker):
        self.config = config
        self.cost_tracker = cost_tracker
        self.model_selector = ModelSelector(config)

    def _build_model_string(self, model: str) -> str:
        """Build the LiteLLM model string with provider prefix."""
        if "/" in model:
            return model  # Already has provider prefix
        provider = self.config.provider
        if provider == "ollama":
            return f"ollama/{model}"
        if provider == "openrouter":
            return f"openrouter/{model}"
        if provider == "azure":
            return f"azure/{model}"
        if provider == "bedrock":
            return f"bedrock/{model}"
        if provider == "google":
            return f"gemini/{model}"
        return f"{provider}/{model}"

    def _get_kwargs(self) -> dict:
        """Build provider-specific kwargs for litellm."""
        kwargs: dict = {
            "max_tokens": self.config.max_tokens,
            "temperature": self.config.temperature,
        }
        if self.config.api_key:
            kwargs["api_key"] = self.config.api_key
        if self.config.api_base:
            kwargs["api_base"] = self.config.api_base
        if self.config.azure_api_version:
            kwargs["api_version"] = self.config.azure_api_version
        return kwargs

    async def chat(
        self,
        messages: list[dict],
        agent_role: str = "executor",
        step_requires_vision: bool = True,
        images: list[str] | None = None,
        test_run_id: str | None = None,
        test_case_id: str | None = None,
    ) -> str:
        """Send a chat completion request with optional images.

        Args:
            messages: OpenAI-format messages list.
            agent_role: Which agent is making this call (for model selection + cost tagging).
            step_requires_vision: Whether the current step needs vision capability.
            images: Optional list of image file paths to include in the last user message.
            test_run_id: For cost tracking.
            test_case_id: For cost tracking.

        Returns:
            The assistant's text response.
        """
        model_name, is_vision = self.model_selector.select(agent_role, step_requires_vision)
        model_str = self._build_model_string(model_name)

        # Inject images into the last user message if provided
        if images and is_vision:
            messages = self._inject_images(messages, images)

        response = await acompletion(
            model=model_str,
            messages=messages,
            **self._get_kwargs(),
        )

        content = response.choices[0].message.content or ""
        usage = response.usage

        # Track cost asynchronously
        if test_run_id and usage:
            await self.cost_tracker.record(
                test_run_id=test_run_id,
                test_case_id=test_case_id,
                provider=self.config.provider,
                model=model_name,
                is_vision_call=is_vision,
                prompt_tokens=usage.prompt_tokens or 0,
                completion_tokens=usage.completion_tokens or 0,
                agent_role=agent_role,
            )

        return content

    def _inject_images(self, messages: list[dict], image_paths: list[str]) -> list[dict]:
        """Inject base64-encoded images into the last user message."""
        messages = [m.copy() for m in messages]

        # Find the last user message
        for i in range(len(messages) - 1, -1, -1):
            if messages[i].get("role") == "user":
                existing_content = messages[i].get("content", "")
                # Convert string content to multimodal format
                if isinstance(existing_content, str):
                    content_parts: list[dict] = [{"type": "text", "text": existing_content}]
                else:
                    content_parts = list(existing_content)

                for path in image_paths:
                    data_uri = encode_image_base64(path)
                    content_parts.append({
                        "type": "image_url",
                        "image_url": {"url": data_uri},
                    })

                messages[i]["content"] = content_parts
                break

        return messages

    async def test_connection(self) -> dict:
        """Send a minimal request to verify the provider is reachable."""
        model_str = self._build_model_string(self.config.text_model)
        try:
            response = await acompletion(
                model=model_str,
                messages=[{"role": "user", "content": "Say OK"}],
                max_tokens=5,
                api_key=self.config.api_key,
                api_base=self.config.api_base,
            )
            return {"success": True, "response": response.choices[0].message.content}
        except Exception as e:
            return {"success": False, "error": str(e)}
