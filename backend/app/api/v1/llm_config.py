from fastapi import APIRouter, HTTPException

from app.models.llm_provider import LLMProviderConfig
from app.services.llm_config_service import (
    create_provider,
    delete_provider,
    get_all_providers,
    get_provider,
    test_provider_connection,
    update_provider,
)

router = APIRouter()


@router.get("")
async def list_providers():
    """List all LLM provider configurations."""
    return await get_all_providers()


@router.post("")
async def add_provider(config: LLMProviderConfig):
    """Add a new LLM provider configuration."""
    return await create_provider(config)


@router.get("/{provider_id}")
async def get_provider_detail(provider_id: str):
    provider = await get_provider(provider_id)
    if not provider:
        raise HTTPException(status_code=404, detail="Provider not found")
    return provider


@router.put("/{provider_id}")
async def update_provider_config(provider_id: str, updates: dict):
    """Update an existing LLM provider configuration."""
    result = await update_provider(provider_id, updates)
    if not result:
        raise HTTPException(status_code=404, detail="Provider not found")
    return result


@router.delete("/{provider_id}")
async def remove_provider(provider_id: str):
    success = await delete_provider(provider_id)
    if not success:
        raise HTTPException(status_code=404, detail="Provider not found")
    return {"deleted": True}


@router.post("/{provider_id}/test")
async def test_connection(provider_id: str):
    """Test connectivity to an LLM provider."""
    return await test_provider_connection(provider_id)
