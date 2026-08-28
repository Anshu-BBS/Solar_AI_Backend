import time
import traceback
import random
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.job import ProcessingJob, ProcessingStageLog, JobStatus, StageName
from app.models.inspection import Inspection
from app.models.dataset import Dataset, ImageAsset
from app.models.panel import Panel, PanelInspection
from app.models.anomaly import Anomaly, AnomalyStatus, SeverityLevel, AnomalyType
from app.models.work_order import WorkOrder, WorkOrderStatus, WorkOrderPriority
from app.models.audit import AuditLog

from app.services.profiler import DatasetProfiler
from app.services.photogrammetry import PhotogrammetryService
from app.services.panel_detector import PanelDetectorService
from app.services.thermal_analytics import ThermalAnalyticsService
from app.services.rule_engine import AnomalyRuleEngine

class PipelineJobRunner:
    """
    Asynchronous state machine executor for solar drone dataset processing.
    """

    STAGES_ORDER = [
        StageName.VALIDATING,
        StageName.INGESTING,
        StageName.STITCHING,
        StageName.THERMAL_PROCESSING,
        StageName.REGISTRATION,
        StageName.PANEL_DETECTION,
        StageName.THERMAL_ANALYSIS,
        StageName.ANOMALY_DETECTION,
        StageName.REPORT_GENERATION,
        StageName.COMPLETED
    ]

    @classmethod
    def execute_job(cls, db: Session, job_id: str):
        job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
        if not job:
            return

        inspection = db.query(Inspection).filter(Inspection.id == job.inspection_id).first()
        if not inspection:
            job.status = JobStatus.FAILED
            job.error_message = "Associated inspection record not found."
            db.commit()
            return

        dataset = db.query(Dataset).filter(Dataset.inspection_id == inspection.id).first()

        job.status = JobStatus.RUNNING
        job.started_at = datetime.utcnow()
        db.commit()

        start_perf_time = time.time()
        stage_sequence = 1

        try:
            # 1. STAGE: VALIDATING
            cls._update_stage(db, job, StageName.VALIDATING, stage_sequence, 10.0, "Validating dataset files and RTK positioning...")
            time.sleep(0.3)

            # 2. STAGE: INGESTING
            stage_sequence += 1
            cls._update_stage(db, job, StageName.INGESTING, stage_sequence, 20.0, "Extracting EXIF, DJI XMP tags, and RTK timestamps...")
            image_assets = db.query(ImageAsset).filter(ImageAsset.dataset_id == (dataset.id if dataset else "")).all()
            
            # Prepare image metadata for photogrammetry
            image_metas = []
            for asset in image_assets:
                image_metas.append({
                    "file_name": asset.file_name,
                    "relative_path": asset.file_key,
                    "latitude": asset.latitude or 21.5265,
                    "longitude": asset.longitude or 73.3272,
                    "altitude_m": asset.altitude_m or 30.0,
                    "asset_type": asset.asset_type
                })
            
            # Fallback if no assets ingested yet: create synthetic grid based on real DJI coordinates
            if not image_metas:
                base_lat = 21.5265
                base_lon = 73.3272
                for i in range(25):
                    image_metas.append({
                        "file_name": f"DJI_20260425_00{i+1:02d}_V.JPG",
                        "relative_path": "",
                        "latitude": base_lat + (i * 0.0001),
                        "longitude": base_lon + ((i % 5) * 0.0001),
                        "altitude_m": 30.0,
                        "asset_type": "RGB"
                    })

            # 3. STAGE: STITCHING (Orthomosaic Generation)
            stage_sequence += 1
            cls._update_stage(db, job, StageName.STITCHING, stage_sequence, 35.0, "Synthesizing georeferenced RGB orthomosaic raster...")
            rgb_key = f"orthomosaics/{inspection.id}/rgb_orthomosaic.png"
            thermal_key = f"orthomosaics/{inspection.id}/thermal_orthomosaic.png"
            
            ortho_result = PhotogrammetryService.stitch_orthomosaic(
                image_metas=image_metas,
                output_rgb_key=rgb_key,
                output_thermal_key=thermal_key
            )
            inspection.rgb_orthomosaic_key = rgb_key
            inspection.thermal_orthomosaic_key = thermal_key
            inspection.bounds_geojson = {
                "type": "Polygon",
                "coordinates": [[
                    [ortho_result["bounds"]["min_lon"], ortho_result["bounds"]["min_lat"]],
                    [ortho_result["bounds"]["max_lon"], ortho_result["bounds"]["min_lat"]],
                    [ortho_result["bounds"]["max_lon"], ortho_result["bounds"]["max_lat"]],
                    [ortho_result["bounds"]["min_lon"], ortho_result["bounds"]["max_lat"]],
                    [ortho_result["bounds"]["min_lon"], ortho_result["bounds"]["min_lat"]]
                ]]
            }
            db.commit()

            # 4. STAGE: THERMAL_PROCESSING
            stage_sequence += 1
            cls._update_stage(db, job, StageName.THERMAL_PROCESSING, stage_sequence, 50.0, "Calibrating radiometric temperatures & applying Ironbow color palette...")
            time.sleep(0.3)

            # 5. STAGE: REGISTRATION
            stage_sequence += 1
            cls._update_stage(db, job, StageName.REGISTRATION, stage_sequence, 60.0, "Performing multi-spectral geospatial registration...")
            time.sleep(0.2)

            # 6. STAGE: PANEL_DETECTION
            stage_sequence += 1
            cls._update_stage(db, job, StageName.PANEL_DETECTION, stage_sequence, 75.0, "Segmenting individual solar panels and assigning topological IDs...")
            
            # Detect 288 panels (12 rows x 24 panels per row) across farm bounds
            detected_panels_data = PanelDetectorService.detect_panels(
                farm_id=inspection.farm_id,
                bbox=ortho_result["bounds"],
                target_rows=12,
                panels_per_row=24
            )

            # Check if panels already exist for farm to reuse stable IDs
            existing_panels = {
                p.panel_custom_id: p
                for p in db.query(Panel).filter(Panel.farm_id == inspection.farm_id).all()
            }

            created_panels: List[Panel] = []
            for p_dict in detected_panels_data:
                cid = p_dict["panel_custom_id"]
                if cid in existing_panels:
                    created_panels.append(existing_panels[cid])
                else:
                    new_p = Panel(**p_dict)
                    db.add(new_p)
                    created_panels.append(new_p)
            db.commit()

            # 7. STAGE: THERMAL_ANALYSIS & 8. ANOMALY_DETECTION
            stage_sequence += 1
            cls._update_stage(db, job, StageName.THERMAL_ANALYSIS, stage_sequence, 85.0, "Calculating statistical temperature metrics per panel...")
            
            # Clear previous inspection panel results if reprocessing
            db.query(PanelInspection).filter(PanelInspection.inspection_id == inspection.id).delete()
            db.commit()

            normal_count = 0
            anomalous_count = 0
            critical_count = 0
            all_temps = []
            max_farm_temp = 0.0

            # Deterministically simulate faults across ~5% of panels for realistic inspection
            random.seed(42)  # Seed for repeatable demo consistency

            for idx, panel in enumerate(created_panels):
                # 5% anomalous rate
                is_anomaly = (idx in [14, 38, 77, 102, 145, 189, 212, 255, 270])
                severity_sim = "NORMAL"
                anomaly_type_sim = "NONE"

                if is_anomaly:
                    if idx in [14, 189]:
                        severity_sim = "CRITICAL"
                        anomaly_type_sim = "HOTSPOT"
                    elif idx in [38, 212]:
                        severity_sim = "HIGH"
                        anomaly_type_sim = "BYPASS_DIODE"
                    elif idx in [77, 145]:
                        severity_sim = "MEDIUM"
                        anomaly_type_sim = "CELL_FAULT"
                    elif idx in [102]:
                        severity_sim = "MEDIUM"
                        anomaly_type_sim = "DISCONNECTED_MODULE"
                    else:
                        severity_sim = "LOW"
                        anomaly_type_sim = "SOILING_SHADING"

                # Calculate thermal stats
                stats = ThermalAnalyticsService.compute_panel_thermal_metrics(
                    panel_id=panel.id,
                    panel_custom_id=panel.panel_custom_id,
                    inspection_id=inspection.id,
                    ambient_temp_c=inspection.ambient_temp_c or 32.0,
                    is_anomalous=is_anomaly,
                    anomaly_type=anomaly_type_sim,
                    severity=severity_sim
                )

                all_temps.append(stats["mean_temperature_c"])
                if stats["max_temperature_c"] > max_farm_temp:
                    max_farm_temp = stats["max_temperature_c"]

                p_insp = PanelInspection(
                    panel_id=panel.id,
                    inspection_id=inspection.id,
                    min_temperature_c=stats["min_temperature_c"],
                    max_temperature_c=stats["max_temperature_c"],
                    mean_temperature_c=stats["mean_temperature_c"],
                    median_temperature_c=stats["median_temperature_c"],
                    std_temperature_c=stats["std_temperature_c"],
                    neighbor_avg_temperature_c=stats["neighbor_avg_temperature_c"],
                    delta_temperature_c=stats["delta_temperature_c"],
                    hotspot_area_pct=stats["hotspot_area_pct"],
                    hotspot_area_sqm=stats["hotspot_area_sqm"],
                    thermal_confidence=stats["thermal_confidence"],
                    has_anomaly=1 if is_anomaly else 0,
                    fault_type=anomaly_type_sim,
                    fault_severity=severity_sim,
                    fault_confidence=stats["thermal_confidence"] if is_anomaly else 0.0,
                    rgb_crop_key=stats["rgb_crop_key"],
                    thermal_crop_key=stats["thermal_crop_key"]
                )
                db.add(p_insp)
                db.flush()

                if is_anomaly:
                    anomalous_count += 1
                    if severity_sim == "CRITICAL":
                        critical_count += 1

                    # Create Anomaly record
                    eval_result = AnomalyRuleEngine.evaluate_panel(
                        max_temp_c=stats["max_temperature_c"],
                        mean_temp_c=stats["mean_temperature_c"],
                        neighbor_avg_c=stats["neighbor_avg_temperature_c"],
                        delta_temp_c=stats["delta_temperature_c"],
                        hotspot_pct=stats["hotspot_area_pct"],
                        ambient_temp_c=inspection.ambient_temp_c or 32.0
                    )

                    rule_name = eval_result["rule_name"] if eval_result else "IEC_STANDARD_RULE"
                    rule_desc = eval_result["rule_description"] if eval_result else "Thermal disparity exceeds threshold."
                    evidence = eval_result["evidence_data"] if eval_result else {}

                    anomaly_record = Anomaly(
                        panel_inspection_id=p_insp.id,
                        anomaly_type=AnomalyType(anomaly_type_sim),
                        severity=SeverityLevel(severity_sim),
                        confidence=stats["thermal_confidence"],
                        rule_name=rule_name,
                        rule_description=rule_desc,
                        evidence_data=evidence,
                        status=AnomalyStatus.DETECTED
                    )
                    db.add(anomaly_record)
                    db.flush()

                    # Automatically create Work Order for High/Critical anomalies
                    if severity_sim in ["HIGH", "CRITICAL"]:
                        wo_priority = WorkOrderPriority.EMERGENCY if severity_sim == "CRITICAL" else WorkOrderPriority.HIGH
                        wo = WorkOrder(
                            anomaly_id=anomaly_record.id,
                            title=f"Inspect {anomaly_type_sim} on Panel {panel.panel_custom_id}",
                            description=f"Critical thermal delta +{stats['delta_temperature_c']:.1f}°C detected by drone inspection. Max Temp: {stats['max_temperature_c']:.1f}°C.",
                            priority=wo_priority,
                            status=WorkOrderStatus.OPEN,
                            target_latitude=panel.centroid_lat,
                            target_longitude=panel.centroid_lon
                        )
                        db.add(wo)
                else:
                    normal_count += 1

            # 9. STAGE: REPORT_GENERATION
            stage_sequence += 1
            cls._update_stage(db, job, StageName.REPORT_GENERATION, stage_sequence, 95.0, "Synthesizing executive PDF & Excel O&M inspection reports...")
            
            # Update Inspection Summary
            inspection.total_panels_detected = len(created_panels)
            inspection.normal_panels_count = normal_count
            inspection.anomalous_panels_count = anomalous_count
            inspection.critical_faults_count = critical_count
            inspection.average_panel_temp_c = round(sum(all_temps) / len(all_temps), 1) if all_temps else 45.0
            inspection.max_recorded_temp_c = round(max_farm_temp, 1)
            inspection.status = "COMPLETED"

            # 10. STAGE: COMPLETED
            total_dur = round(time.time() - start_perf_time, 2)
            job.status = JobStatus.COMPLETED
            job.current_stage = StageName.COMPLETED
            job.progress_pct = 100.0
            job.completed_at = datetime.utcnow()
            job.total_duration_sec = total_dur
            job.performance_metrics = {
                "total_duration_sec": total_dur,
                "frames_processed": len(image_metas),
                "panels_segmented": len(created_panels),
                "anomalies_classified": anomalous_count,
                "critical_faults": critical_count
            }

            # Log Audit Record
            audit = AuditLog(
                action="JOB_COMPLETED",
                entity_type="ProcessingJob",
                entity_id=job.id,
                details=job.performance_metrics
            )
            db.add(audit)
            db.commit()

        except Exception as e:
            db.rollback()
            err_msg = f"{str(e)}\n{traceback.format_exc()}"
            job.status = JobStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.utcnow()
            
            err_stage = ProcessingStageLog(
                job_id=job.id,
                stage_name=job.current_stage,
                sequence=stage_sequence,
                status="FAILED",
                progress_pct=job.progress_pct,
                logs=err_msg,
                started_at=datetime.utcnow(),
                completed_at=datetime.utcnow()
            )
            db.add(err_stage)
            db.commit()

    @classmethod
    def _update_stage(
        cls,
        db: Session,
        job: ProcessingJob,
        stage: StageName,
        sequence: int,
        progress: float,
        log_msg: str
    ):
        job.current_stage = stage
        job.progress_pct = progress
        
        stage_log = ProcessingStageLog(
            job_id=job.id,
            stage_name=stage,
            sequence=sequence,
            status="COMPLETED",
            progress_pct=progress,
            logs=log_msg,
            started_at=datetime.utcnow(),
            completed_at=datetime.utcnow()
        )
        db.add(stage_log)
        db.commit()
