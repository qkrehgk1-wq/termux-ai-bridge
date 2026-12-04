#!/usr/bin/env python3
"""Fixed, read-only jobs for a dedicated SSH key."""
import json
import math
import os
import shutil
import sys
import time
from pathlib import Path

VERSION = "0.2.0"

def health():
    return {"status": "ok", "version": VERSION}

def disk():
    total, _, free = shutil.disk_usage(Path(__file__).resolve().parent)
    return {"total_bytes": total, "free_bytes": free}

def uptime():
    """Seconds since device boot, including suspend when the kernel supports it."""
    try:
        seconds = time.clock_gettime(time.CLOCK_BOOTTIME)
    except (AttributeError, OSError):
        try:
            with Path("/proc/uptime").open("rb") as stream:
                seconds = float(stream.read(128).split()[0])
        except (OSError, ValueError, IndexError) as exc:
            raise OSError("uptime source unavailable") from exc
    if not math.isfinite(seconds) or seconds < 0:
        raise OSError("uptime source invalid")
    return {"uptime_seconds": int(seconds)}

JOBS = {"health": health, "disk": disk, "uptime": uptime}

def main():
    job = os.environ.get("SSH_ORIGINAL_COMMAND", "")
    if job not in JOBS:
        print(json.dumps({"ok": False, "error": "job_not_allowed"}))
        return 2
    try:
        result = JOBS[job]()
    except OSError:
        print(json.dumps({"ok": False, "error": "job_unavailable"}))
        return 1
    print(json.dumps({"ok": True, "job": job, "result": result}, separators=(",", ":")))
    return 0

if __name__ == "__main__":
    sys.exit(main())
