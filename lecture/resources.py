"""Read-only local machine diagnostics for MediaLab preflight.

The probe never installs software, downloads models, or changes system settings.
GPU details are reported only when the NVIDIA management utility is available;
absence of that utility does not prove that the machine has no GPU.
"""
from __future__ import annotations

import ctypes
import os
import platform
import shutil
import subprocess
from pathlib import Path
from typing import Any


def _windows_memory_info() -> tuple[int, int] | None:
    """Return total and available physical memory on Windows, if queryable."""
    if os.name != "nt":
        return None

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    status = MEMORYSTATUSEX()
    status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    try:
        ok = ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    except (AttributeError, OSError):
        return None
    if not ok or status.ullTotalPhys <= 0:
        return None
    return int(status.ullTotalPhys), int(status.ullAvailPhys)


def _linux_mem_available() -> int | None:
    try:
        with open("/proc/meminfo", encoding="ascii") as handle:
            for line in handle:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) * 1024
    except (OSError, ValueError, IndexError):
        return None
    return None


def memory_info() -> dict[str, Any]:
    """Return physical RAM totals without requiring psutil or another package."""
    windows = _windows_memory_info()
    if windows:
        total, available = windows
        return {"status": "available", "total_bytes": total, "available_bytes": available}

    total = available = None
    if hasattr(os, "sysconf"):
        try:
            page_size = int(os.sysconf("SC_PAGE_SIZE"))
            total_pages = int(os.sysconf("SC_PHYS_PAGES"))
            if page_size > 0 and total_pages > 0:
                total = page_size * total_pages
        except (AttributeError, OSError, TypeError, ValueError):
            page_size = 0
        if total:
            # MemAvailable counts reclaimable page cache; SC_AVPHYS_PAGES is only MemFree.
            available = _linux_mem_available()
            if available is None:
                try:
                    # macOS has no SC_AVPHYS_PAGES; keep the total and report available as unknown.
                    pages = int(os.sysconf("SC_AVPHYS_PAGES"))
                    available = page_size * pages if pages >= 0 else None
                except (AttributeError, OSError, TypeError, ValueError):
                    available = None
    if total:
        return {
            "status": "available" if available is not None else "partial",
            "total_bytes": total,
            "available_bytes": available,
        }
    return {"status": "unavailable", "total_bytes": None, "available_bytes": None}


def gpu_info(timeout_seconds: float = 3.0) -> dict[str, Any]:
    """Query NVIDIA GPU details when nvidia-smi exists; never infer absence."""
    executable = shutil.which("nvidia-smi")
    if not executable:
        return {"status": "not_detected", "devices": []}

    try:
        proc = subprocess.run(
            [
                executable,
                "--query-gpu=name,memory.total,memory.free",
                "--format=csv,noheader,nounits",
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return {"status": "unavailable", "devices": []}

    if proc.returncode != 0:
        return {"status": "unavailable", "devices": []}

    devices: list[dict[str, Any]] = []
    for row in proc.stdout.splitlines():
        fields = [field.strip() for field in row.rsplit(",", maxsplit=2)]  # GPU names may contain commas
        if len(fields) != 3 or not fields[0]:
            continue
        try:
            total_mib = int(fields[1])
            free_mib = int(fields[2])
        except ValueError:
            continue
        devices.append({
            "name": fields[0],
            "memory_total_bytes": total_mib * 1024 * 1024,
            "memory_free_bytes": free_mib * 1024 * 1024,
        })
    return {"status": "detected" if devices else "unavailable", "devices": devices}


def collect_resource_snapshot(
    working_directory: str | Path = ".",
    *,
    selected_h264_encoder: str | None = None,
) -> dict[str, Any]:
    """Collect a small, privacy-conscious, JSON-serializable preflight snapshot."""
    try:
        free_bytes = int(shutil.disk_usage(Path(working_directory)).free)
        storage = {"status": "available", "free_bytes": free_bytes}
    except OSError:
        storage = {"status": "unavailable", "free_bytes": None}

    return {
        "schema_version": 1,
        "system": {
            "os": platform.system(),
            "os_release": platform.release(),
            "machine": platform.machine(),
            "python_version": platform.python_version(),
            "logical_cpu_count": os.cpu_count(),
        },
        "memory": memory_info(),
        "gpu": gpu_info(),
        "storage": storage,
        "tools": {
            "ffmpeg_available": shutil.which("ffmpeg") is not None,
            "ffprobe_available": shutil.which("ffprobe") is not None,
            "selected_h264_encoder": selected_h264_encoder,
        },
        "notes": [
            "GPU not detected means nvidia-smi was unavailable; it does not prove no GPU exists.",
            "Resource information is diagnostic only; it does not establish a tested minimum configuration.",
            "No model, CUDA package, driver, or external service is installed or downloaded by this report.",
        ],
    }
