import os
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from app.database import get_engine

app = FastAPI(
    title="Flea Market API",
    # 本番環境では Swagger UI を非公開にする（デバッグしたい間は ENV を設定しない）
    docs_url="/docs" if os.getenv("ENV") != "production" else None,
    redoc_url=None,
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


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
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