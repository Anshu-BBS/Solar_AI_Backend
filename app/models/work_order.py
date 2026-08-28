import enum
import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Float, ForeignKey, Enum, Text, JSON
from sqlalchemy.orm import relationship
from app.database import Base

class WorkOrderStatus(str, enum.Enum):
    OPEN = "OPEN"
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    REPAIRED = "REPAIRED"
    VERIFIED = "VERIFIED"
    CLOSED = "CLOSED"

class WorkOrderPriority(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    EMERGENCY = "EMERGENCY"

class WorkOrder(Base):
    __tablename__ = "work_orders"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    anomaly_id = Column(String(36), ForeignKey("anomalies.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_technician_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    priority = Column(Enum(WorkOrderPriority), default=WorkOrderPriority.MEDIUM, nullable=False)
    status = Column(Enum(WorkOrderStatus), default=WorkOrderStatus.OPEN, nullable=False)
    
    # Field Technician GPS Location target
    target_latitude = Column(Float, nullable=False)
    target_longitude = Column(Float, nullable=False)
    
    # Technician Field Inputs
    technician_notes = Column(Text, nullable=True)
    repair_action_taken = Column(String(255), nullable=True)  # e.g., "Replaced Bypass Diode", "Cleaned Module", "Rewired String"
    field_photo_keys = Column(JSON, nullable=True)  # ["photos/repair_1.jpg", ...]
    
    scheduled_for = Column(DateTime, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    anomaly = relationship("Anomaly", back_populates="work_orders")
    assigned_technician = relationship("User", back_populates="assigned_work_orders")
    repairs = relationship("RepairLog", back_populates="work_order", cascade="all, delete-orphan")

class RepairLog(Base):
    __tablename__ = "repair_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    work_order_id = Column(String(36), ForeignKey("work_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    technician_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    
    action_type = Column(String(100), nullable=False)  # INSPECTION, CLEANING, REPLACEMENT, WIRING_FIX
    notes = Column(Text, nullable=True)
    parts_replaced = Column(String(255), nullable=True)
    logged_at = Column(DateTime, default=datetime.utcnow)

    work_order = relationship("WorkOrder", back_populates="repairs")
