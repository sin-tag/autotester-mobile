"""Chat-based execution engine.

Takes a user's natural language request, uses AI to create a task list,
and executes each step on the Android device. Reports progress via an
event queue (consumed by WebSocket).

Reuses existing components:
- AndroidController for device interaction
- LLMProvider for AI calls
- Element parser + screenshot labeler for UI understanding
- Executor/reflector prompts for action determination
"""

import asyncio
import logging
import os
import time
from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId

from app.config import settings
from app.core.agent.element_parser import parse_python_action, resolve_action
from app.core.agent.prompts import (
    CHAT_PLANNER_SYSTEM,
    EXECUTOR_SYSTEM,
    REFLECTOR_SYSTEM,
    chat_executor_prompt,
    chat_planner_prompt,
    chat_reflector_prompt,
)
from app.core.device.android_controller import AndroidController
from app.core.llm.cost_tracker import CostTracker
from app.core.llm.provider import LLMProvider
from app.db.mongodb import get_database
from app.models.chat_message import ChatMessage, MessageRole, TaskStatus, TaskStep
from app.utils.json_utils import extract_json
from app.utils.screenshot_labeler import label_screenshot
from app.utils.xml_utils import UIElement, elements_to_text, extract_elements

logger = logging.getLogger(__name__)

MAX_RETRIES_PER_STEP = 2


class ChatExecutor:
    """Executes chat-based tasks on an Android device."""

    def __init__(
        self,
        controller: AndroidController,
        llm: LLMProvider,
        session_id: str,
        event_queue: asyncio.Queue,
        screenshot_dir: str = "./storage/screenshots",
    ):
        self.ctrl = controller
        self.llm = llm
        self.session_id = session_id
        self.event_queue = event_queue
        self.screenshot_dir = os.path.join(screenshot_dir, "chat", session_id)
        self._current_elements: list[UIElement] = []
        self._cancelled = False

        os.makedirs(self.screenshot_dir, exist_ok=True)

    def cancel(self):
        self._cancelled = True

    async def _emit(self, event_type: str, **data):
        await self.event_queue.put({"type": event_type, **data})

    async def execute_message(
        self,
        user_message: str,
        message_id: str,
        history_summary: str = "",
    ) -> None:
        """Process a user message: plan tasks and execute them."""
        db = get_database()
        total_cost = 0.0

        try:
            # --- Step 1: Perceive current state ---
            screenshot_path = await self._take_screenshot("plan")
            screen_w, screen_h = await self.ctrl.get_screen_size()

            ui_text = ""
            if screenshot_path:
                ui_text = await self._perceive(screenshot_path, screen_w, screen_h)

            # --- Step 2: Call Chat Planner ---
            planner_images = [screenshot_path] if screenshot_path else None
            plan_response = await self.llm.chat(
                messages=[
                    {"role": "system", "content": CHAT_PLANNER_SYSTEM},
                    {"role": "user", "content": chat_planner_prompt(
                        user_message, history_summary, ui_text
                    )},
                ],
                agent_role="planner",
                step_requires_vision=True,
                images=planner_images,
            )
            total_cost += 0  # Cost tracked by LLMProvider internally

            plan_json = extract_json(plan_response)
            if not plan_json:
                # Treat as text-only response
                await self._save_assistant_message(
                    db, message_id, plan_response.strip(), None, total_cost
                )
                await self._emit("assistant_message", message_id=message_id, content=plan_response.strip())
                await self._emit("execution_completed", message_id=message_id, summary="Text response")
                return

            response_text = plan_json.get("response", "")
            tasks_raw = plan_json.get("tasks", [])

            if not tasks_raw:
                # Question / no actions needed
                await self._save_assistant_message(
                    db, message_id, response_text, None, total_cost
                )
                await self._emit("assistant_message", message_id=message_id, content=response_text)
                await self._emit("execution_completed", message_id=message_id, summary="Text response")
                return

            # Build task list
            task_list = [
                TaskStep(
                    order=t.get("order", i + 1),
                    description=t.get("description", ""),
                    action_type=t.get("action_type"),
                    action_args=t.get("action_args"),
                    needs_verification=t.get("needs_verification", True),
                )
                for i, t in enumerate(tasks_raw)
            ]

            # Save assistant message with task list
            await self._save_assistant_message(
                db, message_id, response_text, task_list, total_cost
            )

            await self._emit(
                "task_list_created",
                message_id=message_id,
                tasks=[{"order": t.order, "description": t.description, "action_type": t.action_type} for t in task_list],
            )

            # --- Step 3: Execute each task ---
            for i, task in enumerate(task_list):
                if self._cancelled:
                    task.status = TaskStatus.SKIPPED
                    await self._update_task_in_db(db, message_id, i, task)
                    continue

                task.status = TaskStatus.RUNNING
                task.started_at = datetime.now(timezone.utc)
                await self._update_task_in_db(db, message_id, i, task)
                await self._emit("task_step_started", step_order=task.order, description=task.description)

                try:
                    await self._execute_step(task, i, message_id, db, screen_w, screen_h)
                except Exception as e:
                    logger.exception("Step %d failed", task.order)
                    task.status = TaskStatus.FAILED
                    task.error = str(e)

                task.completed_at = datetime.now(timezone.utc)
                if task.status == TaskStatus.RUNNING:
                    task.status = TaskStatus.COMPLETED

                await self._update_task_in_db(db, message_id, i, task)

                event = "task_step_completed" if task.status == TaskStatus.COMPLETED else "task_step_failed"
                await self._emit(
                    event,
                    step_order=task.order,
                    status=task.status.value,
                    ai_observation=task.ai_observation,
                    error=task.error,
                )

            # --- Step 4: Done ---
            await self._emit("execution_completed", message_id=message_id, summary="All steps completed")

            # Update session cost
            await db.chat_sessions.update_one(
                {"_id": ObjectId(self.session_id)},
                {"$inc": {"total_cost_usd": total_cost}},
            )

        except Exception as e:
            logger.exception("Chat execution failed")
            await self._emit("execution_error", message_id=message_id, error=str(e))

    async def _execute_step(
        self,
        task: TaskStep,
        task_index: int,
        message_id: str,
        db,
        screen_w: int,
        screen_h: int,
    ):
        """Execute a single task step."""
        # Screenshot before
        screenshot_before = await self._take_screenshot(f"step{task.order}_before")
        task.screenshot_before = screenshot_before
        if screenshot_before:
            await self._emit("task_step_screenshot", step_order=task.order, phase="before")

        if task.action_type and task.action_args:
            # Direct action - known type and args
            await self._do_action(task.action_type, task.action_args)
        else:
            # Need AI to determine the action from screenshot
            ui_text = ""
            labeled_path = None
            if screenshot_before:
                ui_text = await self._perceive(screenshot_before, screen_w, screen_h)
                labeled_path = self._label_current(screenshot_before, task.order)

            exec_image = labeled_path or screenshot_before
            exec_response = await self.llm.chat(
                messages=[
                    {"role": "system", "content": EXECUTOR_SYSTEM},
                    {"role": "user", "content": chat_executor_prompt(
                        task.description, ui_text, screen_w, screen_h
                    )},
                ],
                agent_role="executor",
                step_requires_vision=True,
                images=[exec_image] if exec_image else None,
            )

            action = extract_json(exec_response)
            if not action or "name" not in action:
                action = parse_python_action(exec_response)
            if not action or "name" not in action:
                task.status = TaskStatus.FAILED
                task.error = "Could not determine action from AI response"
                return

            action = resolve_action(action, self._current_elements)
            await self._do_action(action["name"], action.get("arguments", {}))

        await asyncio.sleep(1)

        # Screenshot after
        screenshot_after = await self._take_screenshot(f"step{task.order}_after")
        task.screenshot_after = screenshot_after
        if screenshot_after:
            await self._emit("task_step_screenshot", step_order=task.order, phase="after")

        # Verification if needed
        if task.needs_verification and screenshot_before and screenshot_after:
            for retry in range(MAX_RETRIES_PER_STEP + 1):
                reflect_response = await self.llm.chat(
                    messages=[
                        {"role": "system", "content": REFLECTOR_SYSTEM},
                        {"role": "user", "content": chat_reflector_prompt(
                            f"{task.action_type or 'AI-determined action'}({task.action_args or {}})",
                            task.description,
                        )},
                    ],
                    agent_role="reflector",
                    step_requires_vision=True,
                    images=[screenshot_before, screenshot_after],
                )

                reflection = extract_json(reflect_response) or {}
                outcome = reflection.get("outcome", "C")
                task.ai_observation = reflection.get("description", "")

                if outcome == "A":
                    break  # Success
                elif retry < MAX_RETRIES_PER_STEP:
                    # Retry: re-perceive and re-execute
                    logger.info("Step %d: outcome %s, retrying (%d/%d)", task.order, outcome, retry + 1, MAX_RETRIES_PER_STEP)
                    await asyncio.sleep(1)
                    screenshot_before = screenshot_after
                    # Re-run the step (simplified retry)
                    if not task.action_type:
                        ui_text = await self._perceive(screenshot_after, screen_w, screen_h) if screenshot_after else ""
                        labeled_path = self._label_current(screenshot_after, task.order) if screenshot_after else None
                        exec_image = labeled_path or screenshot_after
                        exec_response = await self.llm.chat(
                            messages=[
                                {"role": "system", "content": EXECUTOR_SYSTEM},
                                {"role": "user", "content": chat_executor_prompt(
                                    task.description, ui_text, screen_w, screen_h
                                )},
                            ],
                            agent_role="executor",
                            step_requires_vision=True,
                            images=[exec_image] if exec_image else None,
                        )
                        action = extract_json(exec_response) or parse_python_action(exec_response)
                        if action and "name" in action:
                            action = resolve_action(action, self._current_elements)
                            await self._do_action(action["name"], action.get("arguments", {}))
                            await asyncio.sleep(1)
                            screenshot_after = await self._take_screenshot(f"step{task.order}_retry{retry}")
                else:
                    task.status = TaskStatus.FAILED
                    task.error = f"Verification failed after {MAX_RETRIES_PER_STEP} retries: {task.ai_observation}"

    async def _do_action(self, action_type: str, args: dict):
        """Execute a device action."""
        name = action_type.lower()
        if name == "tap":
            await self.ctrl.tap(int(args.get("x", 0)), int(args.get("y", 0)))
        elif name == "swipe":
            await self.ctrl.swipe(
                int(args.get("x1", 0)), int(args.get("y1", 0)),
                int(args.get("x2", 0)), int(args.get("y2", 0)),
            )
        elif name == "type":
            await self.ctrl.type_text(str(args.get("text", "")))
        elif name == "enter":
            await self.ctrl.enter()
        elif name == "back":
            await self.ctrl.back()
        elif name == "home":
            await self.ctrl.home()
        elif name == "open_app":
            package = args.get("package") or args.get("app_name", "")
            await self.ctrl.launch_app(str(package))
            await asyncio.sleep(2)
        elif name == "wait":
            await asyncio.sleep(int(args.get("seconds", 3)))

    async def _perceive(self, screenshot_path: str, screen_w: int, screen_h: int) -> str:
        """Capture XML hierarchy and extract UI elements."""
        xml_path = os.path.join(self.screenshot_dir, f"hierarchy_{int(time.time() * 1000)}.xml")
        result = await self.ctrl.get_xml(xml_path)
        if result:
            self._current_elements = extract_elements(result, screen_w, screen_h)
            return elements_to_text(self._current_elements)
        self._current_elements = []
        return ""

    def _label_current(self, screenshot_path: str, step_order: int) -> Optional[str]:
        """Generate labeled screenshot."""
        if not self._current_elements:
            return None
        labeled_path = os.path.join(self.screenshot_dir, f"step{step_order}_labeled.jpg")
        try:
            return label_screenshot(screenshot_path, self._current_elements, labeled_path)
        except Exception:
            return None

    async def _take_screenshot(self, tag: str) -> Optional[str]:
        path = os.path.join(self.screenshot_dir, f"{tag}_{int(time.time() * 1000)}.png")
        return await self.ctrl.get_screenshot(path)

    async def _save_assistant_message(
        self, db, message_id: str, content: str, task_list: Optional[list[TaskStep]], cost: float
    ):
        """Save the assistant message to the database."""
        msg_doc = {
            "session_id": self.session_id,
            "role": MessageRole.ASSISTANT.value,
            "content": content,
            "task_list": [t.model_dump() for t in task_list] if task_list else None,
            "screenshots": [],
            "cost_usd": cost,
            "created_at": datetime.now(timezone.utc),
        }
        await db.chat_messages.insert_one(msg_doc)

    async def _update_task_in_db(self, db, message_id: str, task_index: int, task: TaskStep):
        """Update a specific task step in the assistant message."""
        update_key = f"task_list.{task_index}"
        await db.chat_messages.update_one(
            {"session_id": self.session_id, "role": "assistant", "task_list": {"$ne": None}},
            {"$set": {update_key: task.model_dump()}},
            sort=[("created_at", -1)],
        )
