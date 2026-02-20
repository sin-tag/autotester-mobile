"""Handles APK file upload, download, validation, and installation."""

import hashlib
import os

import aiofiles
import aiohttp

from app.config import settings


class APKHandler:
    def __init__(self, storage_dir: str | None = None):
        self.storage_dir = storage_dir or settings.APK_STORAGE_DIR
        os.makedirs(self.storage_dir, exist_ok=True)

    async def save_upload(self, content: bytes, filename: str) -> dict:
        sha = hashlib.sha256(content).hexdigest()
        safe_name = f"{sha[:12]}_{filename}"
        save_path = os.path.join(self.storage_dir, safe_name)

        async with aiofiles.open(save_path, "wb") as f:
            await f.write(content)

        return {
            "filename": filename,
            "file_path": save_path,
            "file_size_bytes": len(content),
            "sha256": sha,
            "source": "upload",
        }

    async def download_from_url(self, url: str) -> dict:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=300)) as resp:
                resp.raise_for_status()
                content = await resp.read()

        filename = url.split("/")[-1].split("?")[0]
        if not filename.endswith(".apk"):
            filename = "downloaded.apk"

        result = await self.save_upload(content, filename)
        result["source"] = "url"
        result["source_url"] = url
        return result
