"""Core test execution engine.

Orchestrates the perceive → plan → execute → reflect → verify loop.
Combines:
- MobileAgent-E's multi-agent architecture
- OpenPhone's UI element labeling + index-based actions
- OpenPhone's repeat action detection (auto-stop)
- JSONL trace logging for debugging/replay
"""

import asyncio
import json
import logging
import os
import time
from typing import Optional

from app.core.agent.element_parser import parse_python_action, resolve_action
from app.core.agent.info_pool import InfoPool
from app.core.agent.prompts import (
    EXECUTOR_SYSTEM,
    NOTETAKER_SYSTEM,
    PLANNER_SYSTEM,
    REFLECTOR_SYSTEM,
    VERIFIER_SYSTEM,
    executor_prompt,
    notetaker_prompt,
    planner_prompt,
    reflector_prompt,
    verifier_prompt,
)
from app.core.device.android_controller import AndroidController
from app.core.engine.test_compiler import AgentInstruction, AgentStep
from app.core.llm.provider import LLMProvider
from app.models.test_result import StepResult, TestResult
from app.utils.json_utils import extract_json
from app.utils.screenshot_labeler import label_screenshot
from app.utils.xml_utils import UIElement, elements_to_text, extract_elements

logger = logging.getLogger(__name__)

# Auto-stop threshold: if last N actions are identical, stop
REPEAT_ACTION_THRESHOLD = 5


class TestEngine:
    """Executes a compiled test instruction on a device using LLM agents."""

    def __init__(
        self,
        controller: AndroidController,
        llm: LLMProvider,
        screenshot_dir: str = "./storage/screenshots",
        event_queue: Optional[asyncio.Queue] = None,
    ):
        self.ctrl = controller
        self.llm = llm
        self.screenshot_dir = screenshot_dir
        self.event_queue = event_queue
        self._current_elements: list[UIElement] = []

    async def _emit(self, event_type: str, data: dict) -> None:
        if self.event_queue:
            await self.event_queue.put({"type": event_type, "data": data})

    async def execute(
        self,
        instruction: AgentInstruction,
        run_id: str,
    ) -> TestResult:
        """Execute all steps of a test instruction."""
        result = TestResult(
            test_run_id=run_id,
            test_case_id=instruction.test_case_id,
            total_steps=len(instruction.steps),
        )
        result.started_at = _now()

        # Initialize trace file
        trace_dir = f"{self.screenshot_dir}/{run_id}"
        os.makedirs(trace_dir, exist_ok=True)
        trace_path = f"{trace_dir}/trace.jsonl"

        # Launch the app
        await self.ctrl.launch_app(instruction.app_package, instruction.app_activity)
        await asyncio.sleep(2)

        w, h = await self.ctrl.get_screen_size()

        for step in instruction.steps:
            await self._emit("step_started", {"step": step.order})
            step_result = await self._execute_step(
                step=step,
                instruction=instruction,
                run_id=run_id,
                screen_w=w,
                screen_h=h,
                trace_path=trace_path,
            )
            result.step_results.append(step_result)
            result.total_llm_calls += step_result.llm_calls
            result.total_cost_usd += step_result.cost_usd

            if step_result.status == "passed":
                result.passed_steps += 1
            elif step_result.status == "failed":
                result.failed_steps += 1

            await self._emit("step_completed", {
                "step": step.order,
                "status": step_result.status,
            })

        result.completed_at = _now()
        result.duration_seconds = (result.completed_at - result.started_at).total_seconds()
        result.status = "passed" if result.failed_steps == 0 else "failed"

        return result

    async def _execute_step(
        self,
        step: AgentStep,
        instruction: AgentInstruction,
        run_id: str,
        screen_w: int,
        screen_h: int,
        trace_path: str,
    ) -> StepResult:
        """Execute a single test step using the agent loop."""
        step_start = time.time()
        step_result = StepResult(step_order=step.order)

        pool = InfoPool(
            instruction=instruction.full_instruction,
            current_step_instruction=step.instruction,
            current_step_expected=step.expected_result,
            width=screen_w,
            height=screen_h,
            max_iterations=15,
        )

        # --- PERCEIVE + PLAN ---
        screenshot_path = await self._take_screenshot(run_id, step.order, 0)
        if not screenshot_path:
            step_result.status = "error"
            step_result.error_message = "Failed to capture initial screenshot"
            return step_result

        # Capture XML + label screenshot (OpenPhone pattern)
        await self._perceive(pool, run_id, step.order, 0, screenshot_path, screen_w, screen_h)

        # Send labeled screenshot to planner
        plan_image = pool.labeled_screenshot or screenshot_path
        plan_response = await self.llm.chat(
            messages=[
                {"role": "system", "content": PLANNER_SYSTEM},
                {"role": "user", "content": planner_prompt(pool)},
            ],
            agent_role="planner",
            step_requires_vision=step.requires_vision,
            images=[plan_image],
            test_run_id=run_id,
            test_case_id=instruction.test_case_id,
        )
        step_result.llm_calls += 1

        parsed_plan = self._parse_plan(plan_response)
        pool.plan = parsed_plan.get("plan", "")
        pool.current_subgoal = parsed_plan.get("current_subgoal", "")

        await self._emit("agent_action", {
            "agent": "planner",
            "plan": pool.plan,
            "subgoal": pool.current_subgoal,
        })

        # --- EXECUTE LOOP ---
        for iteration in range(pool.max_iterations):
            pool.iteration = iteration

            if pool.current_subgoal.lower().strip() == "finished":
                break

            # Auto-stop: detect repeated actions (OpenPhone pattern)
            if self._detect_stuck(pool):
                logger.warning("Step %d: auto-stop after %d repeated actions", step.order, REPEAT_ACTION_THRESHOLD)
                step_result.error_message = "Auto-stopped: repeated actions detected"
                break

            # Perceive: screenshot + XML + labeled screenshot
            pool.screenshot_before = await self._take_screenshot(run_id, step.order, iteration) or ""
            if pool.screenshot_before:
                await self._perceive(pool, run_id, step.order, iteration, pool.screenshot_before, screen_w, screen_h)

            # Executor: decide action using labeled screenshot + element list
            exec_image = pool.labeled_screenshot or pool.screenshot_before
            exec_response = await self.llm.chat(
                messages=[
                    {"role": "system", "content": EXECUTOR_SYSTEM},
                    {"role": "user", "content": executor_prompt(pool)},
                ],
                agent_role="executor",
                step_requires_vision=step.requires_vision,
                images=[exec_image] if exec_image else None,
                test_run_id=run_id,
                test_case_id=instruction.test_case_id,
            )
            step_result.llm_calls += 1

            # Parse action (support both JSON and Python-style from OpenPhone)
            action = extract_json(exec_response)
            if not action or "name" not in action:
                action = parse_python_action(exec_response)
            if not action or "name" not in action:
                pool.consecutive_errors += 1
                pool.error_descriptions.append("Failed to parse action from executor")
                continue

            # Resolve element index to coordinates (OpenPhone pattern)
            action = resolve_action(action, self._current_elements)

            action_name = action["name"]
            action_args = action.get("arguments", {})
            pool.last_action = f"{action_name}({action_args})"
            pool.last_action_thought = action.get("thought", "")
            pool.action_history.append(pool.last_action)
            step_result.agent_actions.append(action)

            await self._emit("agent_action", {
                "agent": "executor",
                "action": action,
                "iteration": iteration,
            })

            # Execute action on device
            await self._execute_action(action_name, action_args)
            await asyncio.sleep(1)

            # After-screenshot
            pool.screenshot_after = await self._take_screenshot(
                run_id, step.order, iteration, suffix="_after"
            ) or ""

            # Reflector: evaluate outcome
            reflect_images = [img for img in [pool.screenshot_before, pool.screenshot_after] if img]
            if reflect_images:
                reflect_response = await self.llm.chat(
                    messages=[
                        {"role": "system", "content": REFLECTOR_SYSTEM},
                        {"role": "user", "content": reflector_prompt(pool)},
                    ],
                    agent_role="reflector",
                    step_requires_vision=True,
                    images=reflect_images,
                    test_run_id=run_id,
                    test_case_id=instruction.test_case_id,
                )
                step_result.llm_calls += 1

                reflection = extract_json(reflect_response) or {}
                outcome = reflection.get("outcome", "C")
                pool.action_outcomes.append(outcome)
                pool.last_summary = reflection.get("description", "")
                pool.summary_history.append(pool.last_summary)

                if outcome == "A":
                    pool.consecutive_errors = 0
                else:
                    pool.consecutive_errors += 1
                    pool.error_descriptions.append(pool.last_summary)

            # Notetaker
            note_response = await self.llm.chat(
                messages=[
                    {"role": "system", "content": NOTETAKER_SYSTEM},
                    {"role": "user", "content": notetaker_prompt(pool)},
                ],
                agent_role="notetaker",
                step_requires_vision=False,
                test_run_id=run_id,
                test_case_id=instruction.test_case_id,
            )
            step_result.llm_calls += 1
            pool.important_notes = note_response.strip()

            # Re-plan
            replan_screenshot = pool.screenshot_after or pool.screenshot_before
            replan_response = await self.llm.chat(
                messages=[
                    {"role": "system", "content": PLANNER_SYSTEM},
                    {"role": "user", "content": planner_prompt(pool)},
                ],
                agent_role="planner",
                step_requires_vision=step.requires_vision,
                images=[replan_screenshot] if replan_screenshot else None,
                test_run_id=run_id,
                test_case_id=instruction.test_case_id,
            )
            step_result.llm_calls += 1

            parsed = self._parse_plan(replan_response)
            pool.plan = parsed.get("plan", pool.plan)
            pool.current_subgoal = parsed.get("current_subgoal", pool.current_subgoal)
            pool.progress_status = f"Iteration {iteration + 1}/{pool.max_iterations}"

            # Write trace entry (OpenPhone JSONRecorder pattern)
            self._write_trace(trace_path, {
                "step": step.order,
                "iteration": iteration,
                "screenshot": pool.screenshot_before,
                "labeled_screenshot": pool.labeled_screenshot,
                "xml": pool.xml_path,
                "action": action,
                "outcome": pool.action_outcomes[-1] if pool.action_outcomes else None,
                "notes": pool.important_notes,
                "subgoal": pool.current_subgoal,
            })

            if pool.consecutive_errors >= pool.error_threshold:
                logger.warning("Step %d: stuck after %d errors", step.order, pool.consecutive_errors)
                break

        # --- VERIFY ---
        verify_screenshot = await self._take_screenshot(run_id, step.order, 999, suffix="_verify")
        if verify_screenshot:
            verify_response = await self.llm.chat(
                messages=[
                    {"role": "system", "content": VERIFIER_SYSTEM},
                    {"role": "user", "content": verifier_prompt(pool)},
                ],
                agent_role="verifier",
                step_requires_vision=True,
                images=[verify_screenshot],
                test_run_id=run_id,
                test_case_id=instruction.test_case_id,
            )
            step_result.llm_calls += 1

            verification = extract_json(verify_response) or {}
            passed = verification.get("passed", False)
            step_result.verification_result = verification.get("reasoning", "")
            step_result.status = "passed" if passed else "failed"

            await self._emit("agent_action", {
                "agent": "verifier",
                "passed": passed,
                "reasoning": step_result.verification_result,
            })
        else:
            step_result.status = "error"
            step_result.error_message = "Could not take verification screenshot"

        step_result.duration_seconds = time.time() - step_start
        return step_result

    async def _perceive(
        self,
        pool: InfoPool,
        run_id: str,
        step: int,
        iteration: int,
        screenshot_path: str,
        screen_w: int,
        screen_h: int,
    ) -> None:
        """Capture XML hierarchy + generate labeled screenshot (OpenPhone pattern)."""
        xml_path = f"{self.screenshot_dir}/{run_id}/step{step}_iter{iteration}.xml"
        xml_result = await self.ctrl.get_xml(xml_path)

        if xml_result:
            pool.xml_path = xml_result
            self._current_elements = extract_elements(xml_result, screen_w, screen_h)
            pool.ui_elements_text = elements_to_text(self._current_elements)

            # Generate labeled screenshot with numbered bounding boxes
            labeled_path = f"{self.screenshot_dir}/{run_id}/step{step}_iter{iteration}_labeled.jpg"
            try:
                pool.labeled_screenshot = label_screenshot(
                    screenshot_path, self._current_elements, labeled_path
                )
            except Exception as e:
                logger.warning("Failed to label screenshot: %s", e)
                pool.labeled_screenshot = ""
        else:
            self._current_elements = []
            pool.ui_elements_text = ""
            pool.labeled_screenshot = ""

    async def _take_screenshot(
        self, run_id: str, step: int, iteration: int, suffix: str = ""
    ) -> Optional[str]:
        path = f"{self.screenshot_dir}/{run_id}/step{step}_iter{iteration}{suffix}.png"
        return await self.ctrl.get_screenshot(path)

    async def _execute_action(self, name: str, args: dict) -> None:
        """Translate agent action to device controller call."""
        name_lower = name.lower()
        if name_lower == "tap":
            await self.ctrl.tap(int(args.get("x", 0)), int(args.get("y", 0)))
        elif name_lower == "swipe":
            await self.ctrl.swipe(
                int(args.get("x1", 0)), int(args.get("y1", 0)),
                int(args.get("x2", 0)), int(args.get("y2", 0)),
            )
        elif name_lower == "type":
            await self.ctrl.type_text(str(args.get("text", "")))
        elif name_lower == "enter":
            await self.ctrl.enter()
        elif name_lower == "back":
            await self.ctrl.back()
        elif name_lower == "home":
            await self.ctrl.home()
        elif name_lower == "open_app":
            await self.ctrl.launch_app(str(args.get("app_name", "")))
        elif name_lower == "wait":
            await asyncio.sleep(10)

    def _detect_stuck(self, pool: InfoPool) -> bool:
        """Detect if agent is stuck repeating the same action (OpenPhone auto-stop pattern)."""
        if len(pool.action_history) < REPEAT_ACTION_THRESHOLD:
            return False
        recent = pool.action_history[-REPEAT_ACTION_THRESHOLD:]
        return len(set(recent)) == 1

    def _parse_plan(self, response: str) -> dict:
        result = {"thought": "", "plan": "", "current_subgoal": ""}
        try:
            if "### Plan ###" in response:
                result["thought"] = response.split("### Thought ###")[-1].split("### Plan ###")[0].strip()
                result["plan"] = response.split("### Plan ###")[-1].split("### Current Subgoal ###")[0].strip()
                result["current_subgoal"] = response.split("### Current Subgoal ###")[-1].strip()
            else:
                result["current_subgoal"] = response.strip()
        except Exception:
            result["current_subgoal"] = response.strip()
        return result

    def _write_trace(self, trace_path: str, entry: dict) -> None:
        """Append a trace entry to the JSONL file (OpenPhone JSONRecorder pattern)."""
        try:
            with open(trace_path, "a") as f:
                f.write(json.dumps(entry, default=str) + "\n")
        except Exception as e:
            logger.warning("Failed to write trace: %s", e)


def _now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc)
