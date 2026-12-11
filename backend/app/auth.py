# app/auth.py
from dataclasses import dataclass
import os

from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer, APIKeyHeader
import firebase_admin
from firebase_admin import auth as firebase_auth

security = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class CurrentUser:
    uid: str
    email: str | None = None


def _ensure_firebase_initialized() -> None:
    if not firebase_admin._apps:
        firebase_admin.initialize_app()


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    x_debug_uid: str | None = Header(default=None, alias="X-Debug-Uid"),
    x_debug_email: str | None = Header(default=None, alias="X-Debug-Email"),
) -> CurrentUser:
    # ローカル開発時（ENV=local）のみ、X-Debug-Uid ヘッダーでのテストを許可
    if os.getenv("ENV") == "local" and x_debug_uid:
        return CurrentUser(uid=x_debug_uid, email=x_debug_email)

    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header is required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        _ensure_firebase_initialized()
        decoded_token = firebase_auth.verify_id_token(credentials.credentials)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Firebase ID token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    uid = decoded_token.get("uid")
    if not uid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return CurrentUser(
        uid=uid,
        email=decoded_token.get("email"),
    )

# app/auth.py（末尾に追記）
def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    x_debug_uid: str | None = Header(default=None, alias="X-Debug-Uid"),
    x_debug_email: str | None = Header(default=None, alias="X-Debug-Email"),
) -> CurrentUser | None:
    if os.getenv("ENV") == "local" and x_debug_uid:
        return CurrentUser(uid=x_debug_uid, email=x_debug_email)

    if credentials is None or not credentials.credentials:
        return None

    return get_current_user(credentials=credentials, x_debug_uid=x_debug_uid)
