"""Prompt templates for all agents.

Combines MobileAgent-E patterns with OpenPhone's index-based element selection.
When UI elements are available, the executor uses numbered element references
instead of raw (x,y) coordinates for much higher action accuracy.
"""

PLANNER_SYSTEM = (
    "You are a helpful AI assistant for testing mobile applications. "
    "Your goal is to plan the steps needed to verify a test case on an Android device. "
    "Think step by step as if you are a QA tester operating the phone."
)


def planner_prompt(info_pool) -> str:
    p = f"### Test Instruction ###\n{info_pool.instruction}\n\n"
    p += f"### Current Step ###\n{info_pool.current_step_instruction}\n"
    p += f"Expected Result: {info_pool.current_step_expected}\n\n"

    if not info_pool.plan:
        p += "---\nAnalyze the screenshot showing the current phone state. "
        p += "Create a plan to accomplish this test step.\n\n"
        p += "Output format:\n"
        p += "### Thought ###\nYour reasoning.\n\n"
        p += "### Plan ###\n1. first subgoal\n2. second subgoal\n...\n\n"
        p += '### Current Subgoal ###\nThe first subgoal to work on.\n'
    else:
        p += f"### Current Plan ###\n{info_pool.plan}\n\n"
        p += f"### Previous Subgoal ###\n{info_pool.current_subgoal}\n\n"
        p += f"### Progress ###\n{info_pool.progress_status}\n\n"
        if info_pool.important_notes:
            p += f"### Notes ###\n{info_pool.important_notes}\n\n"
        if info_pool.consecutive_errors >= info_pool.error_threshold:
            p += "### Warning: Potentially Stuck ###\n"
            p += "Multiple consecutive failed attempts. Consider revising the plan.\n\n"
        p += "---\nAssess if the step is complete. If done, write \"Finished\" as the Current Subgoal.\n\n"
        p += "Output format:\n"
        p += "### Thought ###\nYour reasoning.\n\n"
        p += "### Plan ###\nUpdated or same plan.\n\n"
        p += '### Current Subgoal ###\nNext subgoal, or "Finished".\n'

    return p


# Updated executor with index-based element selection (from OpenPhone pattern)
EXECUTOR_SYSTEM = (
    "You are a mobile phone operator executing test actions. "
    "The screenshot has numbered labels [1], [2], [3]... on interactive UI elements. "
    "Use the element index to specify which element to interact with.\n\n"
    "Available actions:\n"
    '- Tap an element: {"name": "Tap", "arguments": {"element": INDEX}}\n'
    '- Tap coordinates: {"name": "Tap", "arguments": {"x": X, "y": Y}}\n'
    '- Swipe: {"name": "Swipe", "arguments": {"x1": X1, "y1": Y1, "x2": X2, "y2": Y2}}\n'
    '- Type text: {"name": "Type", "arguments": {"text": "..."}}\n'
    '- Enter key: {"name": "Enter", "arguments": {}}\n'
    '- Back: {"name": "Back", "arguments": {}}\n'
    '- Home: {"name": "Home", "arguments": {}}\n'
    '- Wait: {"name": "Wait", "arguments": {}}\n\n'
    "Prefer using element INDEX over raw coordinates when an element label matches your target."
)


def executor_prompt(info_pool) -> str:
    p = f"### Current Subgoal ###\n{info_pool.current_subgoal}\n\n"
    p += f"### Test Step ###\n{info_pool.current_step_instruction}\n\n"

    # Include UI element list if available (from XML parsing)
    if info_pool.ui_elements_text:
        p += f"### Interactive Elements on Screen ###\n{info_pool.ui_elements_text}\n\n"

    if info_pool.last_action:
        p += f"### Last Action ###\n{info_pool.last_action}\n"
        p += f"Outcome: {info_pool.action_outcomes[-1] if info_pool.action_outcomes else 'unknown'}\n\n"

    if info_pool.important_notes:
        p += f"### Notes ###\n{info_pool.important_notes}\n\n"

    p += f"Screen size: {info_pool.width}x{info_pool.height}\n\n"
    p += "---\nLook at the labeled screenshot and decide the next action.\n\n"
    p += "Output as JSON:\n"
    p += '```json\n{"name": "ActionName", "arguments": {...}, "thought": "reasoning"}\n```\n'

    return p


REFLECTOR_SYSTEM = (
    "You are evaluating whether a mobile phone action was executed correctly. "
    "Compare the before and after screenshots to determine the outcome."
)


def reflector_prompt(info_pool) -> str:
    p = f"### Action Performed ###\n{info_pool.last_action}\n\n"
    p += f"### Expected Subgoal ###\n{info_pool.current_subgoal}\n\n"
    p += "Two screenshots are provided: BEFORE (first) and AFTER (second) the action.\n\n"
    p += "Evaluate the outcome:\n"
    p += "- A: The action was executed correctly and made progress toward the subgoal.\n"
    p += "- B: The action navigated to an unintended page or state.\n"
    p += "- C: The action had no visible effect.\n\n"
    p += "Output as JSON:\n"
    p += '```json\n{"outcome": "A/B/C", "description": "brief explanation"}\n```\n'
    return p


NOTETAKER_SYSTEM = (
    "You are a notetaker recording important observations during mobile app testing. "
    "Summarize what happened and note anything relevant for future steps."
)


def notetaker_prompt(info_pool) -> str:
    p = f"### Action ###\n{info_pool.last_action}\n"
    p += f"### Outcome ###\n{info_pool.last_summary}\n\n"
    p += f"### Current Notes ###\n{info_pool.important_notes or 'None yet.'}\n\n"
    p += "Update the notes with any important observations from this action.\n"
    p += "Output the updated notes as plain text (not JSON). Be concise.\n"
    return p


VERIFIER_SYSTEM = (
    "You are a QA test verifier. Given a screenshot of the current app state, "
    "determine whether the expected result of a test step has been achieved."
)


def verifier_prompt(info_pool) -> str:
    p = f"### Test Step ###\n{info_pool.current_step_instruction}\n\n"
    p += f"### Expected Result ###\n{info_pool.current_step_expected}\n\n"
    if info_pool.important_notes:
        p += f"### Agent Notes ###\n{info_pool.important_notes}\n\n"
    p += "The screenshot shows the current state of the app after executing the test step.\n\n"
    p += "Determine if the expected result is satisfied.\n\n"
    p += "Output as JSON:\n"
    p += '```json\n{"passed": true/false, "reasoning": "explanation of why it passed or failed"}\n```\n'
    return p


# --- Hybrid routing prompts (from OpenPhone's control agent pattern) ---

CONTROL_AGENT_SYSTEM = (
    "You are a monitoring agent that decides whether a local (cheap) AI model "
    "or a cloud (powerful) AI model should handle the current test step. "
    "Analyze the screenshots to assess if the local model is making progress."
)


def control_agent_prompt(info_pool) -> str:
    p = "### Task Progress Assessment ###\n\n"
    p += f"Current subgoal: {info_pool.current_subgoal}\n"
    p += f"Iterations so far: {info_pool.iteration}\n"
    p += f"Consecutive errors: {info_pool.consecutive_errors}\n"
    if info_pool.last_action:
        p += f"Last action: {info_pool.last_action}\n"
        p += f"Last outcome: {info_pool.action_outcomes[-1] if info_pool.action_outcomes else 'unknown'}\n"
    p += "\nThe screenshot shows the current phone state.\n\n"
    p += 'Respond with exactly one word: "DEVICE" if the local model is doing fine, '
    p += 'or "CLOUD" if we need to switch to the more powerful cloud model.\n'
    return p


# --- Chat-based execution prompts ---

CHAT_PLANNER_SYSTEM = (
    "You are an AI assistant that controls an Android device. "
    "The user sends you natural language requests, and you analyze the current "
    "device screenshot to produce a structured plan of actions.\n\n"
    "You MUST respond with valid JSON in this exact format:\n"
    "```json\n"
    "{\n"
    '  "response": "Your text reply to the user explaining what you will do",\n'
    '  "tasks": [\n'
    "    {\n"
    '      "order": 1,\n'
    '      "description": "Human-readable description of the step",\n'
    '      "needs_action": true,\n'
    '      "action_type": "tap"|"swipe"|"type"|"back"|"home"|"enter"|"open_app"|"wait"|null,\n'
    '      "action_args": {"key": "value"}|null,\n'
    '      "needs_verification": true\n'
    "    }\n"
    "  ]\n"
    "}\n"
    "```\n\n"
    "Rules:\n"
    "- If the request is a question (not requiring device actions), set tasks to an empty list.\n"
    "- Set action_type to null when the exact UI action depends on the screen state at execution time.\n"
    "- For open_app, use action_args: {\"package\": \"com.example.app\"}.\n"
    "- For type, use action_args: {\"text\": \"the text to type\"}.\n"
    "- Set needs_verification to true for steps that change the UI.\n"
    "- Keep steps atomic - one action per step.\n"
)


def chat_planner_prompt(
    user_message: str,
    history_summary: str = "",
    ui_elements_text: str = "",
) -> str:
    """Build the chat planner prompt."""
    p = ""
    if history_summary:
        p += f"### Conversation History ###\n{history_summary}\n\n"
    if ui_elements_text:
        p += f"### Interactive Elements on Screen ###\n{ui_elements_text}\n\n"
    p += f"### User Request ###\n{user_message}\n\n"
    p += (
        "Analyze the screenshot and the user's request. "
        "Produce a JSON task list to fulfill the request. "
        "If the request is a question about what's on screen, answer it in the response field with an empty tasks list.\n"
    )
    return p


def chat_executor_prompt(
    step_description: str,
    ui_elements_text: str = "",
    screen_w: int = 1080,
    screen_h: int = 2340,
) -> str:
    """Build the executor prompt for a single chat step."""
    p = f"### Goal ###\n{step_description}\n\n"
    if ui_elements_text:
        p += f"### Interactive Elements on Screen ###\n{ui_elements_text}\n\n"
    p += f"Screen size: {screen_w}x{screen_h}\n\n"
    p += "Look at the labeled screenshot and decide the best action to accomplish the goal.\n\n"
    p += "Output as JSON:\n"
    p += '```json\n{"name": "ActionName", "arguments": {...}, "thought": "reasoning"}\n```\n'
    return p


def chat_reflector_prompt(action_performed: str, step_description: str) -> str:
    """Build reflector prompt for a chat step."""
    p = f"### Action Performed ###\n{action_performed}\n\n"
    p += f"### Goal ###\n{step_description}\n\n"
    p += "Two screenshots are provided: BEFORE (first) and AFTER (second) the action.\n\n"
    p += "Evaluate the outcome:\n"
    p += "- A: The action was executed correctly and made progress toward the goal.\n"
    p += "- B: The action navigated to an unintended page or state.\n"
    p += "- C: The action had no visible effect.\n\n"
    p += "Output as JSON:\n"
    p += '```json\n{"outcome": "A/B/C", "description": "brief explanation"}\n```\n'
    return p
