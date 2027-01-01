"""VU.LCA.N — FastAPI Application Entrypoint."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router as api_router
from app.db.manager import LayeredWorkspaceManager
from app.db.seed import seed_workspace_if_empty


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = Path(os.environ.get("VULCAN_DATA_DIR", str(REPO_ROOT / "data" / "workspace")))
FRONTEND_DIR = REPO_ROOT / "frontend"


def create_app(data_dir: Path | str | None = None) -> FastAPI:
    workspace_dir = Path(data_dir) if data_dir is not None else DEFAULT_DATA_DIR

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        mgr = LayeredWorkspaceManager(workspace_dir)
        seed_workspace_if_empty(mgr)
        app.state.workspace = mgr
        yield

    app = FastAPI(
        title="VU·LCA·N — Very Useful Life Cycle Analysis tool by Nayar",
        description="Very Useful Life Cycle Analysis tool by Nayar — Open Source ISO 14040/14044 LCA Engine & Studio",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router, prefix="/api")

    if FRONTEND_DIR.exists():
        if (FRONTEND_DIR / "assets").exists():
            app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")
        app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="css")
        app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="js")

        @app.get("/", include_in_schema=False)
        def serve_index() -> FileResponse:
            return FileResponse(str(FRONTEND_DIR / "index.html"))

    return app


app = create_app()
