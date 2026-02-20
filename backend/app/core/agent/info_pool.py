"""State tracking dataclass shared across all agents during a test run.

Adapted from MobileAgent-E's InfoPool but tailored for test verification.
"""

from dataclasses import dataclass, field


@dataclass
class InfoPool:
    # Test context
    instruction: str = ""
    current_step_instruction: str = ""
    current_step_expected: str = ""

    # Screen dimensions
    width: int = 1080
    height: int = 2340

    # Working memory
    summary_history: list = field(default_factory=list)
    action_history: list = field(default_factory=list)
    action_outcomes: list = field(default_factory=list)
    error_descriptions: list = field(default_factory=list)

    last_summary: str = ""
    last_action: str = ""
    last_action_thought: str = ""
    important_notes: str = ""

    # Planning
    plan: str = ""
    progress_status: str = ""
    current_subgoal: str = ""
    finish_thought: str = ""

    # Screenshots (file paths)
    screenshot_before: str = ""
    screenshot_after: str = ""
    labeled_screenshot: str = ""  # Screenshot with numbered element labels

    # UI elements (from XML hierarchy - OpenPhone pattern)
    ui_elements_text: str = ""  # Compact text list of interactive elements
    xml_path: str = ""  # Path to current UI hierarchy XML

    # Iteration tracking
    iteration: int = 0
    max_iterations: int = 15
    consecutive_errors: int = 0
    error_threshold: int = 3

    # Hybrid routing state (from OpenPhone pattern)
    use_cloud: bool = False  # Whether currently using cloud model
    cloud_locked: bool = False  # Once switched to cloud, stay there
