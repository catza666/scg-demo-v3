from datetime import datetime, timezone
from fastapi.testclient import TestClient
from app.main import app


def test_monitoring_workflow():
    with TestClient(app) as client:
        payload = {
            "machine_id": "IMM-TEST", "timestamp": datetime.now(timezone.utc).isoformat(),
            "machine_status": "ALARM", "cycle_time": 25.2, "shot_count": 1,
            "injection_pressure": 120, "barrel_temperature": 200,
            "job_number": "JOB-TEST-1", "product_code": "PVC-TEST",
            "mold_id": "MOLD-1", "recipe_id": "RCP-1",
            "good_quantity": 10, "reject_quantity": 1,
            "alarm_code": "TEST-01", "alarm_message": "Test alarm"
        }
        assert client.get("/health").status_code == 200
        assert client.post("/api/v1/telemetry", json=payload).status_code == 201
        assert client.get("/api/v1/machines").status_code == 200
        assert client.get("/api/v1/summary").json()["counts"]["ALARM"] == 1
        assert client.get("/api/v1/jobs/JOB-TEST-1").status_code == 200
        assert client.get("/api/v1/alarms").status_code == 200
        assert client.get("/api/v1/history?machine_id=IMM-TEST").status_code == 200
