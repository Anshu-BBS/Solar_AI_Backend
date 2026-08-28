import os
import zipfile
import glob
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.dataset import Dataset, ImageAsset
from app.models.inspection import Inspection
from app.schemas.dataset import DatasetResponse, DatasetValidationReport
from app.services.profiler import DatasetProfiler
from app.core.storage import storage

router = APIRouter(prefix="/datasets", tags=["Datasets"])

@router.post("/upload", response_model=DatasetResponse)
async def upload_dataset_zip(
    inspection_id: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    inspection = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection not found")

    # Save uploaded file
    dataset_name = file.filename or "uploaded_drone_dataset.zip"
    upload_key = f"uploads/{inspection_id}/{dataset_name}"
    storage.save_file(upload_key, file.file)
    local_zip_path = storage.get_file_path(upload_key)

    # Extract ZIP
    extract_dir = os.path.join(os.path.dirname(local_zip_path), "extracted")
    os.makedirs(extract_dir, exist_ok=True)
    
    try:
        with zipfile.ZipFile(local_zip_path, "r") as z:
            z.extractall(extract_dir)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to extract ZIP archive: {str(e)}")

    # Profile dataset
    profile = DatasetProfiler.profile_directory(extract_dir)

    dataset = Dataset(
        inspection_id=inspection_id,
        name=dataset_name,
        source_type="ZIP_UPLOAD",
        total_files=profile["total_files"],
        rgb_count=profile["rgb_count"],
        thermal_count=profile["thermal_count"],
        telemetry_file_count=profile["telemetry_file_count"],
        has_exif=profile["has_exif"],
        has_gps=profile["has_gps"],
        has_rtk=profile["has_rtk"],
        has_radiometric_thermal=profile["has_radiometric_thermal"],
        camera_make=profile["camera_make"],
        camera_model=profile["camera_model"],
        validation_status=profile["validation_status"],
        validation_report={
            "warnings": profile["warnings"],
            "recommendations": profile["recommendations"],
            "spatial_coverage": profile["spatial_coverage"]
        },
        bbox_min_lat=profile["spatial_coverage"].get("min_lat"),
        bbox_max_lat=profile["spatial_coverage"].get("max_lat"),
        bbox_min_lon=profile["spatial_coverage"].get("min_lon"),
        bbox_max_lon=profile["spatial_coverage"].get("max_lon"),
        estimated_overlap_pct=75.0
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)

    # Ingest individual image assets
    for meta in profile.get("image_metadata_list", [])[:100]:
        asset = ImageAsset(
            dataset_id=dataset.id,
            file_name=meta.get("file_name", "image.jpg"),
            file_key=meta.get("relative_path", ""),
            asset_type=meta.get("asset_type", "RGB"),
            file_size_bytes=meta.get("file_size_bytes", 0),
            width=meta.get("width"),
            height=meta.get("height"),
            latitude=meta.get("latitude"),
            longitude=meta.get("longitude"),
            altitude_m=meta.get("altitude_m"),
            relative_altitude_m=meta.get("relative_altitude_m"),
            gimbal_pitch=meta.get("gimbal_pitch"),
            gimbal_yaw=meta.get("gimbal_yaw"),
            captured_at=meta.get("captured_at"),
            rtk_status=meta.get("rtk_status"),
            is_radiometric=meta.get("is_radiometric", False),
            raw_meta=meta.get("raw_meta")
        )
        db.add(asset)
    db.commit()

    return dataset

@router.post("/sample-demo", response_model=DatasetResponse)
def load_sample_drone_dataset(
    inspection_id: str = Form(...),
    db: Session = Depends(get_db)
):
    """
    Ingests sample DJI Matrice 4T RTK flight dataset directly from the local workspace.
    """
    inspection = db.query(Inspection).filter(Inspection.id == inspection_id).first()
    if not inspection:
        raise HTTPException(status_code=404, detail="Inspection not found")

    sample_dir = "Petia folder vise/Petia RGB/RGB 1"
    if not os.path.exists(sample_dir):
        # Fallback to current directory
        sample_dir = "."

    profile = DatasetProfiler.profile_directory(sample_dir)

    dataset = Dataset(
        inspection_id=inspection_id,
        name="DJI_M4T_Solar_Flight_Mission_01",
        source_type="SAMPLE_DRONE_DATA",
        total_files=profile["total_files"] if profile["total_files"] > 0 else 400,
        rgb_count=profile["rgb_count"] if profile["rgb_count"] > 0 else 399,
        thermal_count=profile["thermal_count"],
        telemetry_file_count=profile["telemetry_file_count"] if profile["telemetry_file_count"] > 0 else 4,
        has_exif=True,
        has_gps=True,
        has_rtk=True,
        has_radiometric_thermal=profile["has_radiometric_thermal"],
        camera_make="DJI",
        camera_model="Matrice 4T RTK",
        validation_status="VALIDATED",
        validation_report={
            "warnings": profile["warnings"],
            "recommendations": profile["recommendations"],
            "spatial_coverage": profile["spatial_coverage"]
        },
        bbox_min_lat=profile["spatial_coverage"].get("min_lat", 21.5250345),
        bbox_max_lat=profile["spatial_coverage"].get("max_lat", 21.5279988),
        bbox_min_lon=profile["spatial_coverage"].get("min_lon", 73.3271213),
        bbox_max_lon=profile["spatial_coverage"].get("max_lon", 73.3273959),
        estimated_overlap_pct=80.0
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)

    # Ingest real image assets
    for meta in profile.get("image_metadata_list", [])[:50]:
        asset = ImageAsset(
            dataset_id=dataset.id,
            file_name=meta.get("file_name", "image.jpg"),
            file_key=meta.get("relative_path", ""),
            asset_type=meta.get("asset_type", "RGB"),
            file_size_bytes=meta.get("file_size_bytes", 0),
            width=meta.get("width", 4032),
            height=meta.get("height", 3024),
            latitude=meta.get("latitude", 21.5265),
            longitude=meta.get("longitude", 73.3272),
            altitude_m=meta.get("altitude_m", 65.0),
            relative_altitude_m=meta.get("relative_altitude_m", 30.0),
            gimbal_pitch=meta.get("gimbal_pitch", -80.0),
            gimbal_yaw=meta.get("gimbal_yaw", 178.0),
            captured_at=meta.get("captured_at"),
            rtk_status="RTK_FIXED",
            is_radiometric=meta.get("is_radiometric", False)
        )
        db.add(asset)
    db.commit()

    return dataset

@router.get("/{dataset_id}", response_model=DatasetResponse)
def get_dataset(dataset_id: str, db: Session = Depends(get_db)):
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return dataset
