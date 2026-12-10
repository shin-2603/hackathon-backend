import os
import logging
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from app.database import get_engine, Base
from contextlib import asynccontextmanager
from app.routers import user_router, item_router, order_router, user_action_router, recommendation_router

import app.models  # noqa: F401 - Base.metadata に全モデルを登録するため必須
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    yield


is_production = os.getenv("ENV") == "production"

app = FastAPI(
    title="Flea Market API",
    lifespan=lifespan,
    # 本番環境では Swagger UI と OpenAPI スキーマを非公開にする
    docs_url=None if is_production else "/docs",
    redoc_url=None,
    openapi_url=None if is_production else "/openapi.json",
)

# カンマ区切りで許可オリジンを指定（例: "http://localhost:5173,https://your-app.vercel.app"）
origins = [
    o.strip()
    for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(user_router.router)
app.include_router(item_router.router)
app.include_router(order_router.router)
app.include_router(user_action_router.router)
app.include_router(recommendation_router.router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception: %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal Server Error"},
    )

@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/health/db")
def health_db():
    try:
        engine = get_engine()
        with engine.connect() as conn:
            result = conn.execute(text("SELECT 1")).scalar()
        return {"status": "ok", "db": "connected", "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))