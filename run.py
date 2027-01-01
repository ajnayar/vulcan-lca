#!/usr/bin/env python3
"""VU.LCA.N — Local-first Open Source Life Cycle Assessment Platform launcher."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import uvicorn


def main() -> None:
    host = os.environ.get("VULCAN_HOST", "0.0.0.0")
    port = int(os.environ.get("VULCAN_PORT", "8000"))
    print(f"Starting VU.LCA.N LCA Workbench on http://{host}:{port}")
    uvicorn.run("app.main:app", host=host, port=port, reload=False, log_level="info")


if __name__ == "__main__":
    main()
