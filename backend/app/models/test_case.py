from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class TestCasePriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TestCaseType(str, Enum):
    UI = "ui"
    FUNCTIONAL = "functional"
    E2E = "e2e"


class LinkType(str, Enum):
    DEPENDS_ON = "depends_on"
    PREREQUISITE_FOR = "prerequisite_for"
    RELATED = "related"
    BLOCKS = "blocks"


class TestCaseLink(BaseModel):
    target_id: str
    link_type: LinkType
    description: Optional[str] = None


class TestStep(BaseModel):
    order: int
    instruction: str
    expected_result: str
    requires_vision: bool = True
    timeout_seconds: int = 60


class TestCase(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    title: str
    description: str = ""
    app_package: str
    app_activity: Optional[str] = None
    type: TestCaseType = TestCaseType.UI
    priority: TestCasePriority = TestCasePriority.MEDIUM
    tags: list[str] = []
    screen_name: Optional[str] = None
    feature: Optional[str] = None
    preconditions: Optional[str] = None
    steps: list[TestStep] = []
    links: list[TestCaseLink] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_active: bool = True

    model_config = {"populate_by_name": True}


class TestCaseCreate(BaseModel):
    title: str
    description: str = ""
    app_package: str
    app_activity: Optional[str] = None
    type: TestCaseType = TestCaseType.UI
    priority: TestCasePriority = TestCasePriority.MEDIUM
    tags: list[str] = []
    screen_name: Optional[str] = None
    feature: Optional[str] = None
    preconditions: Optional[str] = None
    steps: list[TestStep] = []


class TestCaseUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    app_package: Optional[str] = None
    app_activity: Optional[str] = None
    type: Optional[TestCaseType] = None
    priority: Optional[TestCasePriority] = None
    tags: Optional[list[str]] = None
    screen_name: Optional[str] = None
    feature: Optional[str] = None
    preconditions: Optional[str] = None
    steps: Optional[list[TestStep]] = None
