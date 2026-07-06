import os
import pytest
import sqlite3
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

# Set mock env variables before imports
os.environ["GEMINI_API_KEY"] = "mock_key_for_testing"
os.environ["API_URL"] = "http://localhost:8000"

from database import init_db, get_db_connection, DB_PATH
from classifier import rule_based_classify, classify_complaint, TriageResult
from main import app

# Create a TestClient
client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_and_teardown_db():
    """Ensure database is clean and seeded before each test."""
    # Remove existing db if any to start fresh
    if os.path.exists(DB_PATH):
        try:
            os.remove(DB_PATH)
        except OSError:
            pass
            
    # Initialize DB (which seeds 15 mock complaints)
    init_db()
    yield
    # Clean up DB after tests
    if os.path.exists(DB_PATH):
        try:
            os.remove(DB_PATH)
        except OSError:
            pass

def test_rule_based_fallback_cases():
    """Test 5+ keyword cases against the rule-based fallback classifier."""
    # Case 1: Water issue (Critical urgency)
    res_water = rule_based_classify("The kitchen pipe burst and there is a flood")
    assert res_water.category == "water"
    assert res_water.department == "water_dept"
    assert res_water.urgency == "critical"
    assert res_water.estimated_resolution_hours == 2
    
    # Case 2: Electricity issue (High urgency)
    res_elec = rule_based_classify("Complete power outage in Block B and the lift is stuck")
    assert res_elec.category == "electricity"
    assert res_elec.department == "electricity_dept"
    assert res_elec.urgency == "high"
    assert res_elec.estimated_resolution_hours == 12

    # Case 3: Safety issue (Critical urgency)
    res_safety = rule_based_classify("There is a fire in the garbage bin on the ground floor")
    assert res_safety.category == "safety"
    assert res_safety.department == "safety_dept"
    assert res_safety.urgency == "critical"

    # Case 4: Noise issue (Medium urgency)
    res_noise = rule_based_classify("My neighbor is playing extremely loud music late at night")
    assert res_noise.category == "noise"
    assert res_noise.department == "noise_control"
    assert res_noise.urgency == "medium"

    # Case 5: Billing issue (Medium urgency)
    res_billing = rule_based_classify("Double charge on my monthly maintenance invoice")
    assert res_billing.category == "billing"
    assert res_billing.department == "billing_dept"
    assert res_billing.urgency == "medium"

    # Case 6: Maintenance issue (Low urgency)
    res_maint = rule_based_classify("The lobby walls need painting, paint is peeling")
    assert res_maint.category == "maintenance"
    assert res_maint.department == "maintenance_dept"
    assert res_maint.urgency == "low"

def test_classify_complaint_mocked_gemini():
    """Verify Gemini SDK client calls can be mocked successfully without hitting the live API."""
    mock_response = MagicMock()
    # Mock return text matching the schema
    mock_response.text = """
    {
        "category": "electricity",
        "urgency": "high",
        "department": "electricity_dept",
        "estimated_resolution_hours": 8,
        "draft_response": "We have dispatched a technician to resolve the power failure."
    }
    """
    
    # Mock Client and models.generate_content
    with patch("google.genai.Client") as MockClient:
        mock_instance = MockClient.return_value
        mock_instance.models.generate_content.return_value = mock_response
        
        # Override the key check inside classify_complaint by passing a dummy key
        result = classify_complaint("Main power panel is flickering", api_key="actual_key_placeholder")
        
        assert result.category == "electricity"
        assert result.urgency == "high"
        assert result.department == "electricity_dept"
        assert result.estimated_resolution_hours == 8
        assert "power failure" in result.draft_response
        
        # Verify that generate_content was called
        mock_instance.models.generate_content.assert_called_once()

def test_api_sorting_order():
    """Test that GET /complaints sorts critical first, then high, medium, low, then newest first."""
    # First, let's clear the database and insert a known sequence of complaints
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM complaints;")
    
    # We insert in this order: low (new), critical (old), high (new), low (old), critical (new)
    # The expected output order should be:
    # 1. critical (new)
    # 2. critical (old)
    # 3. high (new)
    # 4. low (new)
    # 5. low (old)
    
    cursor.execute("""
        INSERT INTO complaints (resident_id, text, category, urgency, department, estimated_resolution_hours, draft_response, created_at)
        VALUES ('R1', 'low new', 'maintenance', 'low', 'maintenance_dept', 72, 'draft', '2026-07-06 12:00:00')
    """)
    cursor.execute("""
        INSERT INTO complaints (resident_id, text, category, urgency, department, estimated_resolution_hours, draft_response, created_at)
        VALUES ('R2', 'critical old', 'safety', 'critical', 'safety_dept', 2, 'draft', '2026-07-06 10:00:00')
    """)
    cursor.execute("""
        INSERT INTO complaints (resident_id, text, category, urgency, department, estimated_resolution_hours, draft_response, created_at)
        VALUES ('R3', 'high new', 'water', 'high', 'water_dept', 12, 'draft', '2026-07-06 13:00:00')
    """)
    cursor.execute("""
        INSERT INTO complaints (resident_id, text, category, urgency, department, estimated_resolution_hours, draft_response, created_at)
        VALUES ('R4', 'low old', 'maintenance', 'low', 'maintenance_dept', 72, 'draft', '2026-07-06 09:00:00')
    """)
    cursor.execute("""
        INSERT INTO complaints (resident_id, text, category, urgency, department, estimated_resolution_hours, draft_response, created_at)
        VALUES ('R5', 'critical new', 'safety', 'critical', 'safety_dept', 2, 'draft', '2026-07-06 14:00:00')
    """)
    conn.commit()
    conn.close()
    
    response = client.get("/complaints")
    assert response.status_code == 200
    complaints = response.json()
    
    assert len(complaints) == 5
    assert complaints[0]["text"] == "critical new"
    assert complaints[1]["text"] == "critical old"
    assert complaints[2]["text"] == "high new"
    assert complaints[3]["text"] == "low new"
    assert complaints[4]["text"] == "low old"

def test_api_patch_status():
    """Test that PATCH /complaints/{id}/status updates only the status field."""
    # We find an existing complaint (from seeded complaints)
    response = client.get("/complaints")
    complaints = response.json()
    target_id = complaints[0]["id"]
    original_status = complaints[0]["status"]
    
    assert original_status == "open"
    
    # Patch to in_progress
    patch_res = client.patch(f"/complaints/{target_id}/status", json={"status": "in_progress"})
    assert patch_res.status_code == 200
    updated_complaint = patch_res.json()
    assert updated_complaint["status"] == "in_progress"
    
    # Query again and verify change is persisted
    get_res = client.get("/complaints")
    updated_list = get_res.json()
    target_complaint = next(c for c in updated_list if c["id"] == target_id)
    assert target_complaint["status"] == "in_progress"
