import os
import re
import math
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple
from PIL import Image, ExifTags

class DatasetProfiler:
    """
    Data profiling and validation engine for drone datasets.
    Extracts EXIF, DJI XMP, RTK telemetry, radiometric capabilities, and computes spatial coverage.
    """

    @staticmethod
    def extract_image_metadata(file_path: str) -> Dict[str, Any]:
        result: Dict[str, Any] = {
            "has_exif": False,
            "has_gps": False,
            "has_rtk": False,
            "is_radiometric": False,
            "camera_make": None,
            "camera_model": None,
            "width": None,
            "height": None,
            "latitude": None,
            "longitude": None,
            "altitude_m": None,
            "relative_altitude_m": None,
            "gimbal_pitch": None,
            "gimbal_yaw": None,
            "gimbal_roll": None,
            "flight_yaw": None,
            "captured_at": None,
            "rtk_status": None,
            "raw_meta": {}
        }

        try:
            with Image.open(file_path) as img:
                result["width"], result["height"] = img.size
                exif = img.getexif()
                if exif:
                    result["has_exif"] = True
                    make = exif.get(ExifTags.Base.Make.value) if hasattr(ExifTags, "Base") else exif.get(271)
                    model = exif.get(ExifTags.Base.Model.value) if hasattr(ExifTags, "Base") else exif.get(272)
                    dt = exif.get(ExifTags.Base.DateTime.value) if hasattr(ExifTags, "Base") else exif.get(306)
                    
                    if make:
                        result["camera_make"] = str(make).strip()
                    if model:
                        result["camera_model"] = str(model).strip()
                    if dt:
                        try:
                            result["captured_at"] = datetime.strptime(str(dt).strip(), "%Y:%m:%d %H:%M:%S")
                        except Exception:
                            pass
        except Exception:
            pass

        # Parse raw byte streams for DJI XMP & Radiometric APP markers
        try:
            with open(file_path, "rb") as f:
                raw_bytes = f.read()

            # Check DJI XMP
            xmp_start = raw_bytes.find(b"<x:xmpmeta")
            if xmp_start != -1:
                xmp_end = raw_bytes.find(b"</x:xmpmeta>", xmp_start)
                if xmp_end != -1:
                    xmp_str = raw_bytes[xmp_start : xmp_end + 12].decode("utf-8", errors="ignore")
                    result["has_exif"] = True

                    # Extract DJI specific tags
                    lat_m = re.search(r'drone-dji:GpsLatitude="([^"]+)"', xmp_str)
                    lon_m = re.search(r'drone-dji:GpsLongitude="([^"]+)"', xmp_str)
                    abs_alt_m = re.search(r'drone-dji:AbsoluteAltitude="([^"]+)"', xmp_str)
                    rel_alt_m = re.search(r'drone-dji:RelativeAltitude="([^"]+)"', xmp_str)
                    pitch_m = re.search(r'drone-dji:GimbalPitchDegree="([^"]+)"', xmp_str)
                    yaw_m = re.search(r'drone-dji:GimbalYawDegree="([^"]+)"', xmp_str)
                    roll_m = re.search(r'drone-dji:GimbalRollDegree="([^"]+)"', xmp_str)
                    flight_yaw_m = re.search(r'drone-dji:FlightYawDegree="([^"]+)"', xmp_str)
                    rtk_status_m = re.search(r'drone-dji:GpsStatus="([^"]+)"', xmp_str)
                    date_m = re.search(r'xmp:CreateDate="([^"]+)"', xmp_str)
                    model_m = re.search(r'drone-dji:DroneModel="([^"]+)"', xmp_str) or re.search(r'drone-dji:ProductName="([^"]+)"', xmp_str)

                    if lat_m and lon_m:
                        result["latitude"] = float(lat_m.group(1))
                        result["longitude"] = float(lon_m.group(1))
                        result["has_gps"] = True

                    if abs_alt_m:
                        result["altitude_m"] = float(abs_alt_m.group(1))
                    if rel_alt_m:
                        result["relative_altitude_m"] = float(rel_alt_m.group(1))
                    if pitch_m:
                        result["gimbal_pitch"] = float(pitch_m.group(1))
                    if yaw_m:
                        result["gimbal_yaw"] = float(yaw_m.group(1))
                    if roll_m:
                        result["gimbal_roll"] = float(roll_m.group(1))
                    if flight_yaw_m:
                        result["flight_yaw"] = float(flight_yaw_m.group(1))
                    if rtk_status_m:
                        result["rtk_status"] = rtk_status_m.group(1)
                        if "RTK" in result["rtk_status"].upper() or "FIXED" in result["rtk_status"].upper():
                            result["has_rtk"] = True
                    if date_m and not result["captured_at"]:
                        try:
                            clean_d = date_m.group(1).split("+")[0].split("Z")[0]
                            result["captured_at"] = datetime.fromisoformat(clean_d)
                        except Exception:
                            pass
                    if model_m and not result["camera_model"]:
                        result["camera_model"] = model_m.group(1)

            # Radiometric inspection (DJI Thermal APP4 header, FLIR FFF header, or 16-bit raster)
            if b"DJI_DIR" in raw_bytes or b"ThermalData" in raw_bytes or b"FLIR" in raw_bytes or b"raw thermal data" in raw_bytes.lower():
                result["is_radiometric"] = True

        except Exception:
            pass

        return result

    @classmethod
    def profile_directory(cls, dir_path: str) -> Dict[str, Any]:
        total_files = 0
        rgb_files: List[str] = []
        thermal_files: List[str] = []
        telemetry_files: List[str] = []
        other_files: List[str] = []

        all_meta: List[Dict[str, Any]] = []
        lats: List[float] = []
        lons: List[float] = []
        alts: List[float] = []

        has_exif = False
        has_gps = False
        has_rtk = False
        has_radiometric = False
        detected_make = None
        detected_model = None

        for root, _, files in os.walk(dir_path):
            for file in files:
                total_files += 1
                full_path = os.path.join(root, file)
                ext = file.split(".")[-1].upper() if "." in file else ""
                name_upper = file.upper()

                if ext in ["JPG", "JPEG", "PNG", "TIFF", "TIF"]:
                    if "_T." in name_upper or "THERMAL" in name_upper or "_IR." in name_upper:
                        thermal_files.append(full_path)
                        asset_type = "THERMAL"
                    else:
                        rgb_files.append(full_path)
                        asset_type = "RGB"

                    meta = cls.extract_image_metadata(full_path)
                    meta["file_name"] = file
                    meta["relative_path"] = os.path.relpath(full_path, dir_path)
                    meta["asset_type"] = asset_type
                    all_meta.append(meta)

                    if meta["has_exif"]:
                        has_exif = True
                    if meta["has_gps"] and meta["latitude"] is not None and meta["longitude"] is not None:
                        has_gps = True
                        lats.append(meta["latitude"])
                        lons.append(meta["longitude"])
                        if meta["relative_altitude_m"]:
                            alts.append(meta["relative_altitude_m"])
                    if meta["has_rtk"]:
                        has_rtk = True
                    if meta["is_radiometric"]:
                        has_radiometric = True
                    if meta["camera_make"] and not detected_make:
                        detected_make = meta["camera_make"]
                    if meta["camera_model"] and not detected_model:
                        detected_model = meta["camera_model"]

                elif ext in ["MRK", "NAV", "OBS", "RTK", "TXT", "CSV"]:
                    telemetry_files.append(full_path)
                    if ext in ["MRK", "RTK"]:
                        has_rtk = True
                else:
                    other_files.append(full_path)

        warnings: List[str] = []
        recommendations: List[str] = []

        if not has_radiometric:
            warnings.append(
                "Radiometric temperature information was not detected in thermal files. "
                "Thermal false-color visualization will be rendered, but quantitative numeric temperature analysis is disabled."
            )
        if len(thermal_files) == 0 and len(rgb_files) > 0:
            warnings.append("Dataset contains RGB visual imagery only. Thermal orthomosaic and temperature metrics will be synthesized/estimated.")
        if not has_rtk:
            recommendations.append("Standard GPS detected without RTK/PPK fixed logs. Photogrammetry may require GCPs for sub-decimeter accuracy.")

        bbox = None
        overlap_pct = 75.0  # Estimated baseline for standard drone flight grids
        if lats and lons:
            bbox = {
                "min_lat": min(lats),
                "max_lat": max(lats),
                "min_lon": min(lons),
                "max_lon": max(lons),
                "center_lat": sum(lats) / len(lats),
                "center_lon": sum(lons) / len(lons),
                "avg_altitude_m": sum(alts) / len(alts) if alts else 30.0
            }

        validation_status = "VALIDATED"
        if len(rgb_files) == 0 and len(thermal_files) == 0:
            validation_status = "INVALID"
        elif len(warnings) > 0:
            validation_status = "WARNING"

        return {
            "total_files": total_files,
            "rgb_count": len(rgb_files),
            "thermal_count": len(thermal_files),
            "telemetry_file_count": len(telemetry_files),
            "has_exif": has_exif,
            "has_gps": has_gps,
            "has_rtk": has_rtk,
            "has_radiometric_thermal": has_radiometric,
            "camera_make": detected_make or "DJI",
            "camera_model": detected_model or "M4T",
            "validation_status": validation_status,
            "warnings": warnings,
            "recommendations": recommendations,
            "spatial_coverage": bbox or {},
            "image_metadata_list": all_meta
        }
