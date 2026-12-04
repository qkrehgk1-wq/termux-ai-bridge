#!/usr/bin/env python3
"""Fixed, read-only jobs for a dedicated SSH key."""
import json
import os
import shutil
import sys
from pathlib import Path

VERSION = "0.1.0"

def health():
    return {"status": "ok", "version": VERSION}

def disk():
    total, _, free = shutil.disk_usage(Path(__file__).resolve().parent)
    return {"total_bytes": total, "free_bytes": free}

JOBS = {"health": health, "disk": disk}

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
