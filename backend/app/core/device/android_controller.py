"""ADB-based Android device controller.

Adapted from MobileAgent-E's controller.py but made fully async using
asyncio.create_subprocess_exec instead of blocking subprocess.run.
"""

import asyncio
import os
from pathlib import Path

from PIL import Image

from app.core.device.controller import Controller


class AndroidController(Controller):
    def __init__(self, serial: str, adb_path: str = "adb"):
        self.serial = serial
        self.adb_path = adb_path

    async def _adb(self, *args: str, timeout: float = 30.0) -> tuple[int, str, str]:
        """Run an ADB command targeting this device."""
        cmd = [self.adb_path, "-s", self.serial, *args]
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.communicate()
            return -1, "", "ADB command timed out"
        return proc.returncode or 0, stdout.decode().strip(), stderr.decode().strip()

    async def _shell(self, *args: str, timeout: float = 30.0) -> tuple[int, str, str]:
        """Run an ADB shell command."""
        return await self._adb("shell", *args, timeout=timeout)

    async def get_screenshot(self, save_path: str) -> str | None:
        os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
        device_path = "/sdcard/screenshot.png"

        # Capture screenshot on device
        code, _, stderr = await self._shell("screencap", "-p", device_path)
        if code != 0:
            return None

        await asyncio.sleep(0.3)

        # Pull to local
        code, _, stderr = await self._adb("pull", device_path, save_path)
        if code != 0:
            return None

        # Clean up device file
        await self._shell("rm", device_path)

        # Convert to JPEG for smaller size (matches MobileAgent pattern)
        if save_path.endswith(".jpg") or save_path.endswith(".jpeg"):
            return save_path

        jpg_path = str(Path(save_path).with_suffix(".jpg"))
        try:
            img = Image.open(save_path)
            img.convert("RGB").save(jpg_path, "JPEG", quality=85)
            os.remove(save_path)
            return jpg_path
        except Exception:
            return save_path

    async def tap(self, x: int, y: int) -> None:
        await self._shell("input", "tap", str(x), str(y))

    async def type_text(self, text: str) -> None:
        """Type text character by character (handles special chars like MobileAgent-E).

        Uses ADB broadcast for non-ASCII characters (requires ADB Keyboard app).
        """
        for char in text:
            if char == " ":
                await self._shell("input", "text", "%s")
            elif char == "\n":
                await self._shell("input", "keyevent", "66")
            elif char.isalnum():
                await self._shell("input", "text", char)
            elif char in "-.,!?@'/:;()":
                await self._shell("input", "text", f'"{char}"')
            else:
                # Non-ASCII: use ADB broadcast (requires ADB Keyboard IME)
                await self._shell(
                    "am", "broadcast", "-a", "ADB_INPUT_TEXT", "--es", "msg", f'"{char}"'
                )

    async def swipe(
        self, x1: int, y1: int, x2: int, y2: int, duration_ms: int = 500
    ) -> None:
        await self._shell(
            "input", "swipe", str(x1), str(y1), str(x2), str(y2), str(duration_ms)
        )

    async def back(self) -> None:
        await self._shell("input", "keyevent", "4")

    async def home(self) -> None:
        await self._shell("input", "keyevent", "KEYCODE_HOME")

    async def enter(self) -> None:
        await self._shell("input", "keyevent", "KEYCODE_ENTER")

    async def launch_app(self, package: str, activity: str | None = None) -> None:
        if activity:
            await self._shell("am", "start", "-n", f"{package}/{activity}")
        else:
            # Use monkey to launch the default activity
            await self._shell(
                "monkey", "-p", package, "-c", "android.intent.category.LAUNCHER", "1"
            )

    async def install_apk(self, apk_path: str) -> bool:
        code, stdout, stderr = await self._adb("install", "-r", apk_path, timeout=120.0)
        return code == 0 and "Success" in stdout

    async def get_screen_size(self) -> tuple[int, int]:
        code, stdout, _ = await self._shell("wm", "size")
        if code == 0 and "x" in stdout:
            # Output: "Physical size: 1080x2340"
            size_str = stdout.split(":")[-1].strip()
            w, h = size_str.split("x")
            return int(w), int(h)
        return 1080, 2340  # fallback default

    async def get_device_info(self) -> dict:
        info = {}
        props = {
            "model": "ro.product.model",
            "brand": "ro.product.brand",
            "android_version": "ro.build.version.release",
            "sdk_version": "ro.build.version.sdk",
        }
        for key, prop in props.items():
            code, stdout, _ = await self._shell("getprop", prop)
            if code == 0:
                info[key] = stdout
        w, h = await self.get_screen_size()
        info["screen_width"] = w
        info["screen_height"] = h
        return info

    async def get_xml(self, save_path: str) -> str | None:
        """Dump UI hierarchy XML via uiautomator.

        Adapted from OpenPhone's AndroidController.get_xml() pattern with retry logic.
        """
        os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
        device_xml = "/sdcard/ui_dump.xml"

        for attempt in range(3):
            code, stdout, stderr = await self._shell(
                "uiautomator", "dump", device_xml, timeout=15.0
            )
            if code == 0 and "ERROR" not in stdout:
                break
            await asyncio.sleep(1)
        else:
            return None

        # Pull to local
        code, _, _ = await self._adb("pull", device_xml, save_path)
        if code != 0:
            return None

        await self._shell("rm", device_xml)
        return save_path

    async def get_current_activity(self) -> str:
        """Get the current foreground activity name."""
        code, stdout, _ = await self._shell(
            "dumpsys", "window", timeout=10.0
        )
        if code == 0:
            for line in stdout.split("\n"):
                if "mCurrentFocus" in line or "mFocusedApp" in line:
                    # Extract activity: "mCurrentFocus=Window{... com.app/.Activity}"
                    parts = line.strip().split()
                    for part in parts:
                        if "/" in part and "}" not in part:
                            return part.rstrip("}")
        return "unknown"
