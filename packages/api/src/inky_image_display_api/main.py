"""FastAPI application entry point."""

import asyncio
import contextlib
import logging
import threading
from contextlib import asynccontextmanager
from pathlib import Path
lazy from collections.abc import AsyncGenerator

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from inky_image_display_shared import heap_profile
from inky_image_display_shared.logging import setup_logging

from inky_image_display_api.auth import AuthRuntime, SessionAuthMiddleware
from inky_image_display_api.auth.oidc import build_oauth
from inky_image_display_api.config import Settings
from inky_image_display_api.database import create_engine, create_tables
from inky_image_display_api.mqtt import MQTTService
from inky_image_display_api.routes import (
    app_settings,
    auth,
    calibre_sync_jobs,
    debug,
    device_profiles,
    devices,
    display_jobs,
    eink_preview,
    gemini_sync_jobs,
    genai_generate,
    grids,
    image_groups,
    images,
    images_process,
    immich_browse,
    media,
    prompt_blocks,
    prompt_presets,
    schedule,
    sync_jobs,
    sync_runs,
)
from inky_image_display_api.routes.health import router as health_router
from inky_image_display_api.services.generation_tasks import GenerationTaskStore
from inky_image_display_api.services.rotation import rotation_loop
from inky_image_display_api.services.s3_service import S3Service

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Manage application startup and shutdown."""
    settings = Settings()

    # Started before anything else allocates, so the baseline covers the
    # steady-state heap and later reports show only what a batch added.
    if settings.profile_heap:
        heap_profile.start(settings.profile_heap_frames)
        logger.warning(
            "Heap profiling is ON (%d frames): tracemalloc adds memory overhead and "
            "/api/debug/heap is exposed. Unset API_PROFILE_HEAP when the run is done.",
            settings.profile_heap_frames,
        )

    # Database
    engine = create_engine(settings)
    await create_tables(engine)

    # S3
    s3_service = S3Service(settings)

    mqtt = MQTTService(settings, engine)

    app.state.settings = settings
    app.state.engine = engine
    app.state.s3_service = s3_service
    app.state.mqtt = mqtt
    app.state.generation_tasks = GenerationTaskStore(engine)
    # Memory ceilings for the two Pillow decode paths — see the settings' docs.
    # The thumbnail gate is a threading primitive because /media handlers are
    # sync ``def``; the process gate is awaited on the event loop, so queued
    # requests park there instead of occupying a threadpool slot.
    app.state.thumb_gate = threading.BoundedSemaphore(settings.media_thumbnail_concurrency)
    app.state.process_gate = asyncio.Semaphore(settings.image_process_concurrency)

    # Auth: resolved config for the middleware; the OIDC client only exists
    # when an issuer is configured (auth disabled otherwise).
    app.state.auth = AuthRuntime.from_settings(settings)
    if settings.auth_enabled:
        app.state.oauth = build_oauth(settings)

    rotation_task = asyncio.create_task(rotation_loop(app))
    mqtt_task = asyncio.create_task(mqtt.run())

    logger.info("Inky Image Display API started")
    try:
        yield
    finally:
        for task in (rotation_task, mqtt_task):
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
        await engine.dispose()
        heap_profile.stop()
        logger.info("Inky Image Display API stopped")


def register_routers(app: FastAPI) -> None:
    """Mount every API router on ``app``.

    Shared with the test app factory so a router added here is exercised by
    the route tests too, instead of silently missing from a hand-kept copy.
    """
    app.include_router(health_router)
    app.include_router(auth.router)
    app.include_router(debug.router)
    app.include_router(images.router)
    app.include_router(image_groups.router)
    app.include_router(images_process.router)
    # eink_preview shares the /api/images prefix; registered after images so
    # its literal /eink-preview POST still wins over any dynamic sibling.
    app.include_router(eink_preview.router)
    app.include_router(devices.router)
    app.include_router(device_profiles.router)
    app.include_router(grids.router)
    app.include_router(schedule.router)
    app.include_router(sync_jobs.router)
    app.include_router(sync_runs.router)
    app.include_router(prompt_blocks.router)
    app.include_router(prompt_presets.router)
    app.include_router(gemini_sync_jobs.router)
    app.include_router(calibre_sync_jobs.router)
    app.include_router(genai_generate.router)
    app.include_router(display_jobs.router)
    app.include_router(immich_browse.router)
    app.include_router(app_settings.router)
    app.include_router(media.router)


app = FastAPI(title="Inky Image Display API", lifespan=lifespan)
# Sessions + auth enforcement for every request (config comes from
# app.state.auth at request time, so importing this module stays
# environment-free).
app.add_middleware(SessionAuthMiddleware)
register_routers(app)


# Registered last so every explicit route above wins; serves the built React
# frontend (when API_WEB_DIST_PATH is set) with an SPA fallback to index.html
# for client-side routes like /images/<uuid>.
@app.get("/{full_path:path}", include_in_schema=False)
def serve_frontend(full_path: str, request: Request) -> Response:
    """Serve the static frontend bundle, falling back to index.html."""
    dist = request.app.state.settings.web_dist_path
    if not dist:
        raise HTTPException(status_code=404, detail="Not found")
    base = Path(dist).resolve()
    candidate = (base / full_path).resolve() if full_path else base
    if candidate.is_file() and candidate.is_relative_to(base):
        return FileResponse(candidate)
    index = base / "index.html"
    if index.is_file():
        return FileResponse(index)
    raise HTTPException(status_code=404, detail="Not found")


def main() -> None:
    """Run the API server via uvicorn."""
    setup_logging()
    uvicorn.run(
        "inky_image_display_api.main:app",
        host="0.0.0.0",  # noqa: S104 - runs in a container
        port=8000,
    )
