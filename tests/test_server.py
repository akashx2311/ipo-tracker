# tests/test_server.py
import pytest
from fastapi.testclient import TestClient
from api.server import app

client = TestClient(app)

def test_health_returns_200():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_health_includes_scheduler_info():
    response = client.get("/health")
    data = response.json()
    assert "scheduler_running" in data

def test_trigger_invalid_stage_returns_422():
    response = client.post("/trigger/INVALID_STAGE?ipo_id=TEST001")
    assert response.status_code == 422

def test_trigger_valid_stage_returns_200():
    from unittest.mock import patch
    with patch("main.fetch_active_ipos", return_value=[]):
        response = client.post("/trigger/OPEN?ipo_id=TEST001")
    assert response.status_code == 200
    assert "triggered" in response.json()["message"]
