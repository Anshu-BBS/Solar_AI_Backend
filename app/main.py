import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import engine, Base, SessionLocal
from app.models.organization import Organization
from app.models.user import User, UserRole
from app.models.farm import Farm, Block, Inverter, SolarString
from app.models.inspection import Inspection
from app.core.security import get_password_hash

# Include API Routers
from app.api.auth import router as auth_router
from app.api.farms import router as farms_router
from app.api.inspections import router as inspections_router
from app.api.datasets import router as datasets_router
from app.api.processing import router as processing_router
from app.api.panels import router as panels_router
from app.api.faults import router as faults_router
from app.api.technicians import router as technicians_router
from app.api.reports import router as reports_router
from app.api.storage_serve import router as storage_router

def init_seed_data():
    """Seeds initial organization, admin user, and sample 10-acre solar farm."""
    # Ensure database tables exist
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # 1. Organization
        org = db.query(Organization).first()
        if not org:
            org = Organization(
                name="SunRay Energy & Utilities",
                slug="sunray-energy",
                description="Industrial Solar Farm Asset Management & Aerial Thermography"
            )
            db.add(org)
            db.commit()
            db.refresh(org)

        # 2. Super Admin User
        admin_user = db.query(User).filter(User.email == "admin@solarai.com").first()
        if not admin_user:
            admin_user = User(
                org_id=org.id,
                email="admin@solarai.com",
                full_name="Chief Operations Engineer",
                hashed_password=get_password_hash("admin123"),
                role=UserRole.SUPER_ADMIN,
                is_active=True
            )
            db.add(admin_user)
            db.commit()

        # 3. Technician User
        tech_user = db.query(User).filter(User.email == "tech@solarai.com").first()
        if not tech_user:
            tech_user = User(
                org_id=org.id,
                email="tech@solarai.com",
                full_name="Priya Sharma (Field Lead)",
                hashed_password=get_password_hash("tech123"),
                role=UserRole.TECHNICIAN,
                is_active=True
            )
            db.add(tech_user)
            db.commit()

        # 4. Default 10-Acre Solar Farm (Matching real DJI GPS coordinates from Petia flight)
        farm = db.query(Farm).first()
        if not farm:
            farm = Farm(
                org_id=org.id,
                name="Gujarat Petia Solar Park (10 MW)",
                description="Utility scale ground-mounted bifacial photovoltaic installation with tracking strings.",
                capacity_mw=10.0,
                area_acres=10.5,
                location_name="Petia, Gujarat, India",
                center_latitude=21.5265,
                center_longitude=73.3272,
                boundary_geojson={
                    "type": "Polygon",
                    "coordinates": [[
                        [73.3268, 21.5248],
                        [73.3276, 21.5248],
                        [73.3276, 21.5282],
                        [73.3268, 21.5282],
                        [73.3268, 21.5248]
                    ]]
                }
            )
            db.add(farm)
            db.commit()
            db.refresh(farm)

            # Create Blocks and Inverters
            for b_idx in [1, 2]:
                block = Block(farm_id=farm.id, name=f"Block {chr(64+b_idx)}", block_code=f"B{b_idx:02d}")
                db.add(block)
                db.commit()
                db.refresh(block)

                for inv_idx in range(1, 3):
                    inv = Inverter(block_id=block.id, name=f"Inverter {inv_idx:02d}", inverter_code=f"INV{b_idx:02d}{inv_idx:02d}")
                    db.add(inv)
            db.commit()

        # 5. Default Flight Inspection
        insp = db.query(Inspection).first()
        if not insp and farm:
            insp = Inspection(
                farm_id=farm.id,
                title="Mission 01: Midday Aerial Thermography (DJI M4T)",
                operator_name="AirInspect Global",
                drone_model="DJI Matrice 4T RTK",
                ambient_temp_c=32.5,
                solar_irradiance_wm2=890.0,
                wind_speed_ms=2.8,
                flight_altitude_m=30.0,
                status="PLANNED"
            )
            db.add(insp)
            db.commit()

    finally:
        db.close()

# Initialize immediately on module load for seamless test runner & dev server compatibility
init_seed_data()

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_seed_data()
    yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Enterprise Drone Thermal Inspection & Photogrammetry SaaS Platform for Solar Farms",
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Routers
app.include_router(auth_router, prefix=settings.API_V1_STR)
app.include_router(farms_router, prefix=settings.API_V1_STR)
app.include_router(inspections_router, prefix=settings.API_V1_STR)
app.include_router(datasets_router, prefix=settings.API_V1_STR)
app.include_router(processing_router, prefix=settings.API_V1_STR)
app.include_router(panels_router, prefix=settings.API_V1_STR)
app.include_router(faults_router, prefix=settings.API_V1_STR)
app.include_router(technicians_router, prefix=settings.API_V1_STR)
app.include_router(reports_router, prefix=settings.API_V1_STR)
app.include_router(storage_router, prefix=settings.API_V1_STR)

@app.get("/")
def root():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "docs": "/docs"
    }
