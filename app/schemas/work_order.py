from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel
from app.models.work_order import WorkOrderStatus, WorkOrderPriority

class RepairLogCreate(BaseModel):
    action_type: str
    notes: Optional[str] = None
    parts_replaced: Optional[str] = None

class RepairLogResponse(BaseModel):
    id: str
    work_order_id: str
    technician_id: Optional[str] = None
    action_type: str
    notes: Optional[str] = None
    parts_replaced: Optional[str] = None
    logged_at: datetime

    class Config:
        from_attributes = True

class WorkOrderBase(BaseModel):
    title: str
    description: Optional[str] = None
    priority: WorkOrderPriority = WorkOrderPriority.MEDIUM

class WorkOrderCreate(WorkOrderBase):
    anomaly_id: str
    assigned_technician_id: Optional[str] = None

class WorkOrderUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[WorkOrderPriority] = None
    status: Optional[WorkOrderStatus] = None
    assigned_technician_id: Optional[str] = None
    technician_notes: Optional[str] = None
    repair_action_taken: Optional[str] = None

class WorkOrderResponse(WorkOrderBase):
    id: str
    anomaly_id: str
    assigned_technician_id: Optional[str] = None
    status: WorkOrderStatus
    target_latitude: float
    target_longitude: float
    technician_notes: Optional[str] = None
    repair_action_taken: Optional[str] = None
    field_photo_keys: Optional[List[str]] = None
    scheduled_for: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    repairs: List[RepairLogResponse] = []
    
    # Augmented info for display
    panel_custom_id: Optional[str] = None
    anomaly_type: Optional[str] = None
    severity: Optional[str] = None
    assigned_technician_name: Optional[str] = None

    class Config:
        from_attributes = True
