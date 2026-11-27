
from fastapi import FastAPI

from backend.app.core.config import get_settings
from backend.app.api.categories import router as categories_router
from backend.app.api.products import router as products_router


settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
)

app.include_router(categories_router)
app.include_router(products_router)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }
