"""Register all routers."""

from aiogram import Router

from handlers.start import router as start_router
from handlers.bosses import router as bosses_router
from handlers.events import router as events_router
from handlers.admin import router as admin_router
from handlers.waves import router as waves_router
from handlers.panel import router as panel_router
from handlers.subscriptions import router as subs_router
from handlers.callbacks import router as callbacks_router
from handlers.ocr_stub import router as ocr_router
from handlers.fallback import router as fallback_router


def setup_routers() -> Router:
    root = Router()
    for r in (
        start_router,
        bosses_router,
        events_router,
        admin_router,
        waves_router,
        panel_router,
        subs_router,
        callbacks_router,
        ocr_router,
    ):
        root.include_router(r)
    root.include_router(fallback_router)
    return root
