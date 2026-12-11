# app/storage.py
import os
from pathlib import Path

from google.cloud import storage

LOCAL_UPLOAD_DIR = Path(os.getenv("LOCAL_UPLOAD_DIR", "uploads"))
LOCAL_PUBLIC_BASE_URL = os.getenv("LOCAL_PUBLIC_BASE_URL", "http://localhost:8000").rstrip("/")


def is_gcs_enabled() -> bool:
    return os.getenv("ENV") == "production" and bool(os.getenv("GCS_BUCKET_NAME"))


def upload_bytes(object_path: str, data: bytes, content_type: str) -> str:
    """バイト列をストレージへ保存し、公開アクセス可能な URL を返す。"""
    if is_gcs_enabled():
        bucket_name = os.environ["GCS_BUCKET_NAME"]
        client = storage.Client()  # Cloud Run 等の本番環境では ADC を自動利用
        bucket = client.bucket(bucket_name)
        blob = bucket.blob(object_path)
        blob.upload_from_string(data, content_type=content_type)
        return f"https://storage.googleapis.com/{bucket_name}/{object_path}"

    # ローカル開発用: uploads/<object_path> へ保存
    destination = LOCAL_UPLOAD_DIR / object_path
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(data)
    return f"{LOCAL_PUBLIC_BASE_URL}/uploads/{object_path}"
    