import os
from fastapi import APIRouter, HTTPException, Response
from app.core.storage import storage

router = APIRouter(prefix="/files", tags=["Storage"])

@router.get("/{file_key:path}")
def serve_storage_file(file_key: str):
    data = storage.read_bytes(file_key)
    if not data:
        raise HTTPException(status_code=404, detail="File asset not found")

    ext = file_key.split(".")[-1].lower()
    media_type = "image/png"
    if ext in ["jpg", "jpeg"]:
        media_type = "image/jpeg"
    elif ext == "tif" or ext == "tiff":
        media_type = "image/tiff"
    elif ext == "pdf":
        media_type = "application/pdf"
    elif ext == "json" or ext == "geojson":
        media_type = "application/json"

    return Response(content=data, media_type=media_type)
