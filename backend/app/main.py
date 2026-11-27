from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.auth import router as auth_router
from backend.app.api.categories import router as categories_router
from backend.app.api.product_variants import product_router as variants_nested_router
from backend.app.api.product_variants import router as variants_router
from backend.app.api.products import router as products_router
from backend.app.api.roles import catalog_router as permissions_router
from backend.app.api.roles import router as roles_router
from backend.app.api.users import router as users_router
from backend.app.core.config import get_settings
from backend.app.core.exceptions import register_exception_handlers

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    description=(
        "API فروشگاه اینترنتی راه اپتیک.\n\n"
        "مسیرهای مدیریتی با توکن Bearer و کدهای دسترسی کنترل می‌شوند."
    ),
)

register_exception_handlers(app)

if settings.BACKEND_CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Auth and panel management
app.include_router(auth_router)
app.include_router(permissions_router)
app.include_router(roles_router)
app.include_router(users_router)

# Catalogue
app.include_router(categories_router)
app.include_router(products_router)
app.include_router(variants_nested_router)
app.include_router(variants_router)


@app.get("/", tags=["Meta"], summary="شناسه سرویس")
def read_root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "docs": "/docs",
    }


@app.get("/health", tags=["Meta"], summary="بررسی سلامت سرویس")
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }
