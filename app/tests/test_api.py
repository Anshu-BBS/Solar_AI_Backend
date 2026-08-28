import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "SolarPulse" in data["service"]

def test_auth_login():
    response = client.post(
        "/api/auth/login",
        data={"username": "admin@solarai.com", "password": "admin123"}
    )
    assert response.status_code == 200
    token_data = response.json()
    assert "access_token" in token_data
    assert token_data["role"] == "SUPER_ADMIN"

def test_list_farms():
    response = client.get("/api/farms")
    assert response.status_code == 200
    farms = response.json()
    assert len(farms) >= 1
    assert "Gujarat Petia" in farms[0]["name"]

def test_sample_demo_and_processing_pipeline():
    # 1. Get initial inspection
    resp = client.get("/api/inspections")
    assert resp.status_code == 200
    inspections = resp.json()
    assert len(inspections) >= 1
    insp_id = inspections[0]["id"]

    # 2. Ingest sample demo dataset
    demo_resp = client.post("/api/datasets/sample-demo", data={"inspection_id": insp_id})
    assert demo_resp.status_code == 200
    dataset = demo_resp.json()
    assert dataset["has_gps"] is True
    assert dataset["camera_make"] == "DJI"

    # 3. Trigger processing job synchronously
    from app.database import SessionLocal
    from app.services.job_runner import PipelineJobRunner
    from app.models.job import ProcessingJob, JobStatus, StageName

    db = SessionLocal()
    try:
        job = ProcessingJob(
            inspection_id=insp_id,
            status=JobStatus.QUEUED,
            current_stage=StageName.VALIDATING,
            progress_pct=0.0
        )
        db.add(job)
        db.commit()
        db.refresh(job)

        PipelineJobRunner.execute_job(db, job.id)

        # Check job completion
        db.refresh(job)
        assert job.status == JobStatus.COMPLETED
        assert job.progress_pct == 100.0
        assert job.performance_metrics["panels_segmented"] > 0
    finally:
        db.close()

    # 4. Verify Panels GeoJSON endpoint
    geojson_resp = client.get(f"/api/inspections/{insp_id}/geojson")
    assert geojson_resp.status_code == 200
    fc = geojson_resp.json()
    assert fc["type"] == "FeatureCollection"
    assert len(fc["features"]) > 0

    # 5. Verify Anomalies list
    anom_resp = client.get(f"/api/anomalies?inspection_id={insp_id}")
    assert anom_resp.status_code == 200
    anomalies = anom_resp.json()
    assert len(anomalies) > 0

    # 6. Verify PDF Report Download
    pdf_resp = client.get(f"/api/reports/inspections/{insp_id}/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert len(pdf_resp.content) > 1000
