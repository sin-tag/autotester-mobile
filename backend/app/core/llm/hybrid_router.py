"""Device-Cloud Hybrid Routing for cost optimization.

Adapted from OpenPhone's ScreenshotTask three-agent orchestration pattern.
Routes between a cheap local model (e.g., ollama/llava) and an expensive
cloud model (e.g., gpt-4o) based on real-time progress assessment.

Flow:
1. Start with local model for cost efficiency
2. Every N iterations, a control agent checks if local model is making progress
3. If stuck or complex UI → switch to cloud model
4. Once switched to cloud, optionally stay there (cloud_locked)
"""

import logging

from app.core.agent.info_pool import InfoPool
from app.core.agent.prompts import CONTROL_AGENT_SYSTEM, control_agent_prompt
from app.core.llm.provider import LLMProvider

logger = logging.getLogger(__name__)


class HybridRouter:
    """Routes LLM calls between local and cloud models based on progress."""

    def __init__(
        self,
        provider: LLMProvider,
        monitoring_frequency: int = 3,
        auto_escalate_on_errors: int = 2,
    ):
        self.provider = provider
        self.monitoring_frequency = monitoring_frequency
        self.auto_escalate_on_errors = auto_escalate_on_errors
        self._original_vision_model = provider.config.vision_model
        self._original_text_model = provider.config.text_model

    @property
    def is_hybrid_enabled(self) -> bool:
        return bool(self.provider.config.local_model)

    def should_check(self, pool: InfoPool) -> bool:
        """Whether to run the control agent this iteration."""
        if not self.is_hybrid_enabled:
            return False
        if pool.cloud_locked:
            return False
        return pool.iteration > 0 and pool.iteration % self.monitoring_frequency == 0

    async def route(
        self,
        pool: InfoPool,
        screenshot_path: str | None = None,
        run_id: str | None = None,
        test_case_id: str | None = None,
    ) -> str:
        """Decide whether to use local or cloud model.

        Returns 'local' or 'cloud'.
        """
        if not self.is_hybrid_enabled:
            return "cloud"

        if pool.cloud_locked:
            return "cloud"

        # Auto-escalate on consecutive errors
        if pool.consecutive_errors >= self.auto_escalate_on_errors:
            logger.info("Auto-escalating to cloud after %d errors", pool.consecutive_errors)
            self._switch_to_cloud(pool)
            return "cloud"

        # Run control agent check
        if self.should_check(pool):
            decision = await self._control_agent_check(
                pool, screenshot_path, run_id, test_case_id
            )
            if decision == "cloud":
                self._switch_to_cloud(pool)
                return "cloud"

        # Default: use local model
        if not pool.use_cloud:
            self._use_local()
            return "local"

        return "cloud"

    async def _control_agent_check(
        self,
        pool: InfoPool,
        screenshot_path: str | None,
        run_id: str | None,
        test_case_id: str | None,
    ) -> str:
        """Ask the control agent whether to use DEVICE or CLOUD.

        The control agent always uses the cloud model for its assessment.
        """
        # Temporarily switch to cloud for this check
        self._restore_cloud()

        response = await self.provider.chat(
            messages=[
                {"role": "system", "content": CONTROL_AGENT_SYSTEM},
                {"role": "user", "content": control_agent_prompt(pool)},
            ],
            agent_role="control",
            step_requires_vision=True,
            images=[screenshot_path] if screenshot_path else None,
            test_run_id=run_id,
            test_case_id=test_case_id,
        )

        decision = "device"
        response_clean = response.strip().upper()
        if "CLOUD" in response_clean:
            decision = "cloud"

        logger.info("Control agent decision: %s (iteration %d)", decision, pool.iteration)
        return decision

    def _switch_to_cloud(self, pool: InfoPool) -> None:
        """Switch to cloud model and lock."""
        pool.use_cloud = True
        pool.cloud_locked = True
        self._restore_cloud()

    def _use_local(self) -> None:
        """Set provider to use local model."""
        local_model = self.provider.config.local_model
        if local_model:
            self.provider.config.vision_model = local_model
            self.provider.config.text_model = local_model

    def _restore_cloud(self) -> None:
        """Restore provider to cloud model."""
        self.provider.config.vision_model = self._original_vision_model
        self.provider.config.text_model = self._original_text_model
