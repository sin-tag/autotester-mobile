from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field


class APKBuild(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    filename: str
    package_name: Optional[str] = None
    version_name: Optional[str] = None
    version_code: Optional[int] = None
    file_path: str = ""
    file_size_bytes: int = 0
    source: Literal["upload", "url"] = "upload"
    source_url: Optional[str] = None
    sha256: Optional[str] = None
    uploaded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    cicd_metadata: Optional[dict] = None

    model_config = {"populate_by_name": True}
