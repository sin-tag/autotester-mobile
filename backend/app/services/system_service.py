import asyncio
import platform
import shutil

from app.config import settings


async def _run_cmd(cmd: list[str], timeout: float = 10.0) -> tuple[int, str, str]:
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        return proc.returncode or 0, stdout.decode().strip(), stderr.decode().strip()
    except FileNotFoundError:
        return -1, "", f"Command not found: {cmd[0]}"
    except asyncio.TimeoutError:
        return -2, "", "Command timed out"


async def check_os() -> dict:
    return {
        "system": platform.system(),
        "release": platform.release(),
        "version": platform.version(),
        "machine": platform.machine(),
        "python_version": platform.python_version(),
    }


async def check_adb() -> dict:
    adb_path = shutil.which(settings.ADB_PATH)
    if not adb_path:
        return {
            "installed": False,
            "path": None,
            "version": None,
            "error": f"ADB not found in PATH (configured: {settings.ADB_PATH})",
        }

    code, stdout, stderr = await _run_cmd([settings.ADB_PATH, "version"])
    if code != 0:
        return {
            "installed": True,
            "path": adb_path,
            "version": None,
            "error": stderr,
        }

    version_line = stdout.split("\n")[0] if stdout else ""
    return {
        "installed": True,
        "path": adb_path,
        "version": version_line,
        "error": None,
    }


async def list_adb_devices() -> list[dict]:
    code, stdout, stderr = await _run_cmd([settings.ADB_PATH, "devices", "-l"])
    if code != 0:
        return []

    devices = []
    for line in stdout.split("\n")[1:]:  # skip header
        line = line.strip()
        if not line or "offline" in line:
            continue
        parts = line.split()
        if len(parts) < 2:
            continue

        serial = parts[0]
        state = parts[1]

        # Parse optional properties (model:XXX device:XXX transport_id:X)
        props = {}
        for part in parts[2:]:
            if ":" in part:
                k, v = part.split(":", 1)
                props[k] = v

        devices.append({
            "serial": serial,
            "state": state,
            "model": props.get("model"),
            "device": props.get("device"),
            "transport_id": props.get("transport_id"),
            "is_emulator": serial.startswith("emulator-"),
        })

    return devices


async def get_system_status() -> dict:
    os_info, adb_info, devices = await asyncio.gather(
        check_os(),
        check_adb(),
        list_adb_devices(),
    )
    return {
        "os": os_info,
        "adb": adb_info,
        "devices": devices,
    }
