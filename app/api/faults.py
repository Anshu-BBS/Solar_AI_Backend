from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.anomaly import Anomaly, AnomalyType, SeverityLevel, AnomalyStatus
from app.models.panel import Panel, PanelInspection
from app.models.inspection import Inspection
from app.models.audit import AuditLog
from app.schemas.anomaly import AnomalyResponse, AnomalyUpdate

router = APIRouter(prefix="/anomalies", tags=["Anomalies"])

@router.get("", response_model=List[AnomalyResponse])
def list_anomalies(
    inspection_id: Optional[str] = Query(None),
    severity: Optional[SeverityLevel] = Query(None),
    anomaly_type: Optional[AnomalyType] = Query(None),
    status: Optional[AnomalyStatus] = Query(None),
    db: Session = Depends(get_db)
):
    query = (
        db.query(Anomaly, PanelInspection, Panel)
        .join(PanelInspection, Anomaly.panel_inspection_id == PanelInspection.id)
        .join(Panel, PanelInspection.panel_id == Panel.id)
    )

    if inspection_id:
        query = query.filter(PanelInspection.inspection_id == inspection_id)
    if severity:
        query = query.filter(Anomaly.severity == severity)
    if anomaly_type:
        query = query.filter(Anomaly.anomaly_type == anomaly_type)
    if status:
        query = query.filter(Anomaly.status == status)

    results = query.order_by(Anomaly.created_at.desc()).all()

    anomalies_out = []
    for anomaly, p_insp, panel in results:
        anomalies_out.append({
            "id": anomaly.id,
            "panel_inspection_id": anomaly.panel_inspection_id,
            "anomaly_type": anomaly.anomaly_type,
            "severity": anomaly.severity,
            "confidence": anomaly.confidence,
            "rule_name": anomaly.rule_name,
            "rule_description": anomaly.rule_description,
            "evidence_data": anomaly.evidence_data,
            "status": anomaly.status,
            "manual_notes": anomaly.manual_notes,
            "verified_by_user_id": anomaly.verified_by_user_id,
            "created_at": anomaly.created_at,
            "updated_at": anomaly.updated_at,
            "panel_custom_id": panel.panel_custom_id,
            "latitude": panel.centroid_lat,
            "longitude": panel.centroid_lon,
            "max_temperature_c": p_insp.max_temperature_c,
            "delta_temperature_c": p_insp.delta_temperature_c
        })

    return anomalies_out

@router.patch("/{anomaly_id}", response_model=AnomalyResponse)
def update_anomaly_status(
    anomaly_id: str,
    anomaly_in: AnomalyUpdate,
    db: Session = Depends(get_db)
):
    anomaly = db.query(Anomaly).filter(Anomaly.id == anomaly_id).first()
    if not anomaly:
        raise HTTPException(status_code=404, detail="Anomaly not found")

    for field, value in anomaly_in.dict(exclude_unset=True).items():
        if value is not None:
            setattr(anomaly, field, value)

    audit = AuditLog(
        action="ANOMALY_STATUS_CHANGE",
        entity_type="Anomaly",
        entity_id=anomaly.id,
        details=anomaly_in.dict(exclude_unset=True)
    )
    db.add(audit)
    db.commit()
    db.refresh(anomaly)

    p_insp = db.query(PanelInspection).filter(PanelInspection.id == anomaly.panel_inspection_id).first()
    panel = db.query(Panel).filter(Panel.id == p_insp.panel_id).first() if p_insp else None

    return {
        "id": anomaly.id,
        "panel_inspection_id": anomaly.panel_inspection_id,
        "anomaly_type": anomaly.anomaly_type,
        "severity": anomaly.severity,
        "confidence": anomaly.confidence,
        "rule_name": anomaly.rule_name,
        "rule_description": anomaly.rule_description,
        "evidence_data": anomaly.evidence_data,
        "status": anomaly.status,
        "manual_notes": anomaly.manual_notes,
        "verified_by_user_id": anomaly.verified_by_user_id,
        "created_at": anomaly.created_at,
        "updated_at": anomaly.updated_at,
        "panel_custom_id": panel.panel_custom_id if panel else None,
        "latitude": panel.centroid_lat if panel else None,
        "longitude": panel.centroid_lon if panel else None,
        "max_temperature_c": p_insp.max_temperature_c if p_insp else None,
        "delta_temperature_c": p_insp.delta_temperature_c if p_insp else None
    }
