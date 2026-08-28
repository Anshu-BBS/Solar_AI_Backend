from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.work_order import WorkOrder, RepairLog, WorkOrderStatus, WorkOrderPriority
from app.models.anomaly import Anomaly
from app.models.panel import Panel, PanelInspection
from app.models.user import User
from app.models.audit import AuditLog
from app.schemas.work_order import (
    WorkOrderCreate,
    WorkOrderUpdate,
    WorkOrderResponse,
    RepairLogCreate,
    RepairLogResponse
)

router = APIRouter(prefix="/work-orders", tags=["Work Orders"])

@router.get("", response_model=List[WorkOrderResponse])
def list_work_orders(
    status: Optional[WorkOrderStatus] = Query(None),
    priority: Optional[WorkOrderPriority] = Query(None),
    technician_id: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    query = (
        db.query(WorkOrder, Anomaly, PanelInspection, Panel)
        .join(Anomaly, WorkOrder.anomaly_id == Anomaly.id)
        .join(PanelInspection, Anomaly.panel_inspection_id == PanelInspection.id)
        .join(Panel, PanelInspection.panel_id == Panel.id)
    )

    if status:
        query = query.filter(WorkOrder.status == status)
    if priority:
        query = query.filter(WorkOrder.priority == priority)
    if technician_id:
        query = query.filter(WorkOrder.assigned_technician_id == technician_id)

    results = query.order_by(WorkOrder.created_at.desc()).all()

    wo_list = []
    for wo, anomaly, p_insp, panel in results:
        tech_user = db.query(User).filter(User.id == wo.assigned_technician_id).first() if wo.assigned_technician_id else None
        wo_list.append({
            "id": wo.id,
            "anomaly_id": wo.anomaly_id,
            "assigned_technician_id": wo.assigned_technician_id,
            "title": wo.title,
            "description": wo.description,
            "priority": wo.priority,
            "status": wo.status,
            "target_latitude": wo.target_latitude,
            "target_longitude": wo.target_longitude,
            "technician_notes": wo.technician_notes,
            "repair_action_taken": wo.repair_action_taken,
            "field_photo_keys": wo.field_photo_keys,
            "scheduled_for": wo.scheduled_for,
            "resolved_at": wo.resolved_at,
            "created_at": wo.created_at,
            "updated_at": wo.updated_at,
            "repairs": wo.repairs,
            "panel_custom_id": panel.panel_custom_id,
            "anomaly_type": anomaly.anomaly_type.value,
            "severity": anomaly.severity.value,
            "assigned_technician_name": tech_user.full_name if tech_user else "Unassigned"
        })

    return wo_list

@router.patch("/{work_order_id}", response_model=WorkOrderResponse)
def update_work_order(
    work_order_id: str,
    wo_in: WorkOrderUpdate,
    db: Session = Depends(get_db)
):
    wo = db.query(WorkOrder).filter(WorkOrder.id == work_order_id).first()
    if not wo:
        raise HTTPException(status_code=404, detail="Work order not found")

    for field, value in wo_in.dict(exclude_unset=True).items():
        if value is not None:
            setattr(wo, field, value)

    if wo_in.status == WorkOrderStatus.CLOSED or wo_in.status == WorkOrderStatus.REPAIRED:
        wo.resolved_at = datetime.utcnow()

    db.commit()
    db.refresh(wo)

    anomaly = db.query(Anomaly).filter(Anomaly.id == wo.anomaly_id).first()
    p_insp = db.query(PanelInspection).filter(PanelInspection.id == anomaly.panel_inspection_id).first() if anomaly else None
    panel = db.query(Panel).filter(Panel.id == p_insp.panel_id).first() if p_insp else None
    tech_user = db.query(User).filter(User.id == wo.assigned_technician_id).first() if wo.assigned_technician_id else None

    return {
        "id": wo.id,
        "anomaly_id": wo.anomaly_id,
        "assigned_technician_id": wo.assigned_technician_id,
        "title": wo.title,
        "description": wo.description,
        "priority": wo.priority,
        "status": wo.status,
        "target_latitude": wo.target_latitude,
        "target_longitude": wo.target_longitude,
        "technician_notes": wo.technician_notes,
        "repair_action_taken": wo.repair_action_taken,
        "field_photo_keys": wo.field_photo_keys,
        "scheduled_for": wo.scheduled_for,
        "resolved_at": wo.resolved_at,
        "created_at": wo.created_at,
        "updated_at": wo.updated_at,
        "repairs": wo.repairs,
        "panel_custom_id": panel.panel_custom_id if panel else None,
        "anomaly_type": anomaly.anomaly_type.value if anomaly else None,
        "severity": anomaly.severity.value if anomaly else None,
        "assigned_technician_name": tech_user.full_name if tech_user else "Unassigned"
    }

@router.post("/{work_order_id}/repairs", response_model=RepairLogResponse)
def log_repair(
    work_order_id: str,
    repair_in: RepairLogCreate,
    db: Session = Depends(get_db)
):
    wo = db.query(WorkOrder).filter(WorkOrder.id == work_order_id).first()
    if not wo:
        raise HTTPException(status_code=404, detail="Work order not found")

    repair = RepairLog(
        work_order_id=work_order_id,
        action_type=repair_in.action_type,
        notes=repair_in.notes,
        parts_replaced=repair_in.parts_replaced
    )
    db.add(repair)
    wo.status = WorkOrderStatus.REPAIRED
    wo.repair_action_taken = repair_in.action_type
    wo.resolved_at = datetime.utcnow()
    db.commit()
    db.refresh(repair)
    return repair
