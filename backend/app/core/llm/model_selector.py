"""Selects text vs vision model based on agent role and step requirements.

Vision agents (planner, executor, reflector, notetaker, verifier) need to see
screenshots. Text-only agents (experience reflectors) only process action history.
UI test steps (requires_vision=True) always use vision model.
"""

from app.models.llm_provider import LLMProviderConfig

# Agents that always need vision capability
_VISION_AGENTS = {"planner", "executor", "reflector", "notetaker", "verifier"}
# Agents that only process text
_TEXT_AGENTS = {"experience_reflector"}


class ModelSelector:
    def __init__(self, config: LLMProviderConfig):
        self.text_model = config.text_model
        self.vision_model = config.vision_model

    def select(
        self,
        agent_role: str,
        step_requires_vision: bool = True,
    ) -> tuple[str, bool]:
        """Returns (model_name, is_vision_call)."""
        if agent_role in _TEXT_AGENTS:
            return self.text_model, False

        if agent_role in _VISION_AGENTS and step_requires_vision:
            return self.vision_model, True

        # For vision agents on non-vision steps, planner/reflector still need
        # visual context while executor/verifier can use text model
        if agent_role in {"planner", "reflector"}:
            return self.vision_model, True

        return self.text_model, False
