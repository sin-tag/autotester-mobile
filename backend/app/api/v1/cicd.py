from fastapi import APIRouter, HTTPException, UploadFile
from pydantic import BaseModel
from typing import Optional

from app.services.cicd_service import (
    download_apk_from_url,
    get_apk_build,
    list_apk_builds,
    upload_apk,
)

router = APIRouter()


class APKUrlRequest(BaseModel):
    url: str
    metadata: Optional[dict] = None


class WebhookPayload(BaseModel):
    apk_url: str
    metadata: Optional[dict] = None
    auto_trigger: bool = False
    test_case_ids: Optional[list[str]] = None
    device_serial: Optional[str] = None


@router.post("/apk/upload")
async def upload_apk_file(file: UploadFile):
    """Upload an APK file directly."""
    if not file.filename or not file.filename.endswith(".apk"):
        raise HTTPException(status_code=400, detail="File must be an APK")

    content = await file.read()
    return await upload_apk(content, file.filename)


@router.post("/apk/url")
async def apk_from_url(body: APKUrlRequest):
    """Download an APK from a URL."""
    return await download_apk_from_url(body.url, body.metadata)


@router.get("/apk")
async def list_apks(skip: int = 0, limit: int = 20):
    return await list_apk_builds(skip=skip, limit=limit)


@router.get("/apk/{build_id}")
async def get_apk(build_id: str):
    build = await get_apk_build(build_id)
    if not build:
        raise HTTPException(status_code=404, detail="APK build not found")
    return build


@router.post("/webhook/github")
async def github_webhook(payload: dict):
    """GitHub Actions webhook — expects workflow_run event with APK artifact URL."""
    return {"status": "received", "note": "Process GitHub artifacts (implement per your workflow)"}


@router.post("/webhook/gitlab")
async def gitlab_webhook(payload: dict):
    """GitLab CI webhook."""
    return {"status": "received"}


@router.post("/webhook/generic")
async def generic_webhook(body: WebhookPayload):
    """Generic CI webhook — provide APK URL directly."""
    apk_info = await download_apk_from_url(body.apk_url, body.metadata)
    result = {"status": "uploaded", "apk_id": apk_info["_id"]}

    if body.auto_trigger and body.test_case_ids and body.device_serial:
        # Import here to avoid circular
        from app.models.test_run import TestRunCreate
        from app.services.test_run_service import create_test_run
        from app.services.llm_config_service import get_default_provider

        provider = await get_default_provider()
        if provider and provider.id:
            run = await create_test_run(TestRunCreate(
                test_case_ids=body.test_case_ids,
                device_serial=body.device_serial,
                llm_provider_id=provider.id,
                apk_build_id=apk_info["_id"],
                triggered_by="cicd",
            ))
            result["status"] = "triggered"
            result["test_run_id"] = run.get("_id")

    return result
