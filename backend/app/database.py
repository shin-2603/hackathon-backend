import os
from sqlalchemy import create_engine, Engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

_engine: Engine | None = None
_SessionLocal: sessionmaker | None = None


class Base(DeclarativeBase):
    pass


def get_engine() -> Engine:
    global _engine, _SessionLocal
    if _engine is None:
        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            raise RuntimeError("環境変数 DATABASE_URL が設定されていません。")
        _engine = create_engine(
            database_url,
            pool_size=5,          # Cloud Run のスケールアウト時の接続数枯渇を防ぐ
            max_overflow=2,
            pool_pre_ping=True,   # MySQL 側の切断を検知して自動再接続
            pool_recycle=1800,    # 30分でコネクションを再生成
        )
        _SessionLocal = sessionmaker(
            autocommit=False, autoflush=False, bind=_engine
        )
    return _engine


def get_db():
    if _SessionLocal is None:
        get_engine()
    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()