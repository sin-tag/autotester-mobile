from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field


class LLMProviderConfig(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    name: str
    provider: str  # "openai", "google", "anthropic", "azure", "bedrock", "ollama", "openrouter"
    api_key: Optional[str] = None
    api_base: Optional[str] = None
    text_model: str  # e.g., "gpt-4o-mini"
    vision_model: str  # e.g., "gpt-4o"
    local_model: Optional[str] = None  # Cheap model for hybrid routing (e.g., "ollama/llava")
    hybrid_enabled: bool = False  # Enable device-cloud hybrid routing
    monitoring_frequency: int = 3  # Check every N iterations
    max_tokens: int = 2048
    temperature: float = 0.0
    is_default: bool = False
    is_active: bool = True

    # Provider-specific
    azure_deployment: Optional[str] = None
    azure_api_version: Optional[str] = None
    bedrock_region: Optional[str] = None
    ollama_host: Optional[str] = None

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    model_config = {"populate_by_name": True}
