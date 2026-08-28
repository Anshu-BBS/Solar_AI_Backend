import uuid
from datetime import datetime
from sqlalchemy import Column, String, DateTime, Float, ForeignKey, Text, Integer, JSON
from sqlalchemy.orm import relationship
from app.database import Base

class Farm(Base):
    __tablename__ = "farms"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    capacity_mw = Column(Float, default=0.0)
    area_acres = Column(Float, default=10.0)
    location_name = Column(String(255), nullable=True)
    center_latitude = Column(Float, nullable=False, default=21.5265)
    center_longitude = Column(Float, nullable=False, default=73.3272)
    boundary_geojson = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    organization = relationship("Organization", back_populates="farms")
    blocks = relationship("Block", back_populates="farm", cascade="all, delete-orphan")
    inspections = relationship("Inspection", back_populates="farm", cascade="all, delete-orphan")
    panels = relationship("Panel", back_populates="farm", cascade="all, delete-orphan")

class Block(Base):
    __tablename__ = "blocks"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    farm_id = Column(String(36), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)  # e.g., "Block A"
    block_code = Column(String(50), nullable=False)  # e.g., "B01"
    inverters = relationship("Inverter", back_populates="block", cascade="all, delete-orphan")
    farm = relationship("Farm", back_populates="blocks")

class Inverter(Base):
    __tablename__ = "inverters"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    block_id = Column(String(36), ForeignKey("blocks.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)  # e.g., "Inverter 01"
    inverter_code = Column(String(50), nullable=False)  # e.g., "INV01"
    nominal_power_kw = Column(Float, default=50.0)
    block = relationship("Block", back_populates="inverters")
    strings = relationship("SolarString", back_populates="inverter", cascade="all, delete-orphan")

class SolarString(Base):
    __tablename__ = "solar_strings"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    inverter_id = Column(String(36), ForeignKey("inverters.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(100), nullable=False)  # e.g., "String 01"
    string_code = Column(String(50), nullable=False)  # e.g., "STR01"
    inverter = relationship("Inverter", back_populates="strings")
