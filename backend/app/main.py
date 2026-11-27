from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, billing, catalog, player, progress, teacher
from app.core.config import get_settings


def create_app() -> FastAPI:
    s = get_settings()
    app = FastAPI(title=s.app_name, version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=s.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    for r in (auth.router, catalog.router, player.router, progress.router, teacher.router, billing.router):
        app.include_router(r)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app


app = create_app()
