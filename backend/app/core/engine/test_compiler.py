"""Converts TestCase models into AgentInstruction for the test engine."""

from dataclasses import dataclass, field
from typing import Optional

from app.models.test_case import TestCase


@dataclass
class AgentStep:
    order: int
    instruction: str
    expected_result: str
    requires_vision: bool = True
    timeout_seconds: int = 60


@dataclass
class AgentInstruction:
    test_case_id: str
    app_package: str
    app_activity: Optional[str] = None
    full_instruction: str = ""
    steps: list[AgentStep] = field(default_factory=list)
    preconditions: Optional[str] = None
    requires_vision: bool = True


class TestCompiler:
    def compile(self, test_case: TestCase) -> AgentInstruction:
        steps = [
            AgentStep(
                order=s.order,
                instruction=s.instruction,
                expected_result=s.expected_result,
                requires_vision=s.requires_vision,
                timeout_seconds=s.timeout_seconds,
            )
            for s in test_case.steps
        ]

        full_instruction = self._build_instruction(test_case)

        return AgentInstruction(
            test_case_id=str(test_case.id),
            app_package=test_case.app_package,
            app_activity=test_case.app_activity,
            full_instruction=full_instruction,
            steps=steps,
            preconditions=test_case.preconditions,
            requires_vision=any(s.requires_vision for s in steps),
        )

    def _build_instruction(self, tc: TestCase) -> str:
        parts = [f"Test: {tc.title}"]
        if tc.description:
            parts.append(f"Description: {tc.description}")
        if tc.preconditions:
            parts.append(f"Preconditions: {tc.preconditions}")
        parts.append("Steps:")
        for step in tc.steps:
            parts.append(
                f"  {step.order}. {step.instruction} [Expected: {step.expected_result}]"
            )
        return "\n".join(parts)
