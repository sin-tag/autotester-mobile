"""Abstract device controller interface.

Adapted from MobileAgent-v3's Controller ABC pattern but made async
and enriched with testing-specific operations (install_apk, launch_app).
"""

from abc import ABC, abstractmethod


class Controller(ABC):
    @abstractmethod
    async def get_screenshot(self, save_path: str) -> str | None:
        """Capture device screenshot and save locally. Returns saved path or None."""

    @abstractmethod
    async def tap(self, x: int, y: int) -> None:
        """Tap at coordinates (x, y)."""

    @abstractmethod
    async def type_text(self, text: str) -> None:
        """Type text input on the device."""

    @abstractmethod
    async def swipe(self, x1: int, y1: int, x2: int, y2: int, duration_ms: int = 500) -> None:
        """Swipe from (x1,y1) to (x2,y2)."""

    @abstractmethod
    async def back(self) -> None:
        """Press the back button."""

    @abstractmethod
    async def home(self) -> None:
        """Press the home button."""

    @abstractmethod
    async def enter(self) -> None:
        """Press the enter key."""

    @abstractmethod
    async def launch_app(self, package: str, activity: str | None = None) -> None:
        """Launch an app by package name."""

    @abstractmethod
    async def install_apk(self, apk_path: str) -> bool:
        """Install an APK on the device. Returns success."""

    @abstractmethod
    async def get_screen_size(self) -> tuple[int, int]:
        """Returns (width, height) of the device screen."""

    @abstractmethod
    async def get_device_info(self) -> dict:
        """Returns device model, Android version, etc."""

    @abstractmethod
    async def get_xml(self, save_path: str) -> str | None:
        """Dump UI hierarchy XML and save locally. Returns saved path or None."""

    @abstractmethod
    async def get_current_activity(self) -> str:
        """Returns the current foreground activity name."""
