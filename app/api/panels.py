from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.panel import Panel, PanelInspection
from app.models.inspection import Inspection
from app.models.audit import AuditLog
from app.schemas.panel import PanelDetailResponse, PanelUpdate, PanelInspectionResponse

router = APIRouter(prefix="/panels", tags=["Panels"])

@router.get("/{panel_id}", response_model=PanelDetailResponse)
def get_panel(panel_id: str, inspection_id: Optional[str] = None, db: Session = Depends(get_db)):
    panel = db.query(Panel).filter(Panel.id == panel_id).first()
    if not panel:
        raise HTTPException(status_code=404, detail="Panel not found")

    p_insp_query = db.query(PanelInspection).filter(PanelInspection.panel_id == panel_id)
    if inspection_id:
        p_insp = p_insp_query.filter(PanelInspection.inspection_id == inspection_id).first()
    else:
        p_insp = p_insp_query.order_by(PanelInspection.created_at.desc()).first()

    return {
        "id": panel.id,
        "farm_id": panel.farm_id,
        "panel_custom_id": panel.panel_custom_id,
        "block_code": panel.block_code,
        "inverter_code": panel.inverter_code,
        "string_code": panel.string_code,
        "row_num": panel.row_num,
        "col_num": panel.col_num,
        "centroid_lat": panel.centroid_lat,
        "centroid_lon": panel.centroid_lon,
        "polygon_geojson": panel.polygon_geojson,
        "area_sqm": panel.area_sqm,
        "orientation_deg": panel.orientation_deg,
        "nominal_power_w": panel.nominal_power_w,
        "created_at": panel.created_at,
        "current_inspection": p_insp
    }

@router.get("/{panel_id}/history", response_model=List[PanelInspectionResponse])
def get_panel_inspection_history(panel_id: str, db: Session = Depends(get_db)):
    """
    Returns multi-temporal inspection history for the panel to track thermal degradation over time.
    """
    history = (
        db.query(PanelInspection)
        .filter(PanelInspection.panel_id == panel_id)
        .order_by(PanelInspection.created_at.asc())
        .all()
    )
    return history

@router.patch("/{panel_id}", response_model=PanelDetailResponse)
def update_panel_manual_correction(
    panel_id: str,
    panel_in: PanelUpdate,
    db: Session = Depends(get_db)
):
    """
    Authorized manual correction of panel polygon boundaries or identifiers.
    """
    panel = db.query(Panel).filter(Panel.id == panel_id).first()
    if not panel:
        raise HTTPException(status_code=404, detail="Panel not found")

    old_data = {"custom_id": panel.panel_custom_id, "polygon": panel.polygon_geojson}

    for field, value in panel_in.dict(exclude_unset=True).items():
        if value is not None:
            setattr(panel, field, value)

    audit = AuditLog(
        action="PANEL_MANUAL_CORRECTION",
        entity_type="Panel",
        entity_id=panel.id,
        details={"old": old_data, "new": panel_in.dict(exclude_unset=True)}
    )
    db.add(audit)
    db.commit()
    db.refresh(panel)
    return panel
