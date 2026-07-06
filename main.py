from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Literal, List
import sqlite3

from database import init_db, get_db_connection
from classifier import classify_complaint, TriageResult

# Initialize Database on Startup
init_db()

app = FastAPI(title="Community Voice AI API")

# Add CORS Middleware so Streamlit (or other frontends) can access the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models for request/response bodies
class ComplaintCreate(BaseModel):
    resident_id: str
    text: str

class StatusUpdate(BaseModel):
    status: Literal['open', 'in_progress', 'resolved']

class ComplaintResponse(BaseModel):
    id: int
    resident_id: str
    text: str
    category: str
    urgency: str
    department: str
    estimated_resolution_hours: int
    draft_response: str
    status: str
    created_at: str

@app.get("/")
def read_root():
    return {
        "message": "Welcome to CivicPulse Community Voice AI API",
        "docs_url": "http://127.0.0.1:8000/docs",
        "endpoints": {
            "GET /complaints": "Retrieve priority-sorted complaints queue",
            "POST /complaints": "Submit and triage a new complaint",
            "PATCH /complaints/{id}/status": "Update the status of a complaint"
        }
    }

@app.post("/complaints", response_model=ComplaintResponse, status_code=status.HTTP_201_CREATED)
def create_complaint(payload: ComplaintCreate):
    if not payload.resident_id.strip():
        raise HTTPException(status_code=400, detail="resident_id cannot be empty")
    if not payload.text.strip():
        raise HTTPException(status_code=400, detail="Complaint text cannot be empty")
        
    # Classify the complaint text
    triage: TriageResult = classify_complaint(payload.text)
    
    # Save to Database
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO complaints (
                resident_id, text, category, urgency, department, 
                estimated_resolution_hours, draft_response, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'open')
        """, (
            payload.resident_id,
            payload.text,
            triage.category,
            triage.urgency,
            triage.department,
            triage.estimated_resolution_hours,
            triage.draft_response
        ))
        complaint_id = cursor.lastrowid
        conn.commit()
        
        # Retrieve the newly inserted complaint
        cursor.execute("SELECT * FROM complaints WHERE id = ?", (complaint_id,))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            raise HTTPException(status_code=500, detail="Failed to retrieve created complaint")
            
        return dict(row)
    except sqlite3.Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")

@app.get("/complaints", response_model=List[ComplaintResponse])
def get_complaints():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Sort order: Critical (0) > High (1) > Medium (2) > Low (3), then newest created_at first
        query = """
            SELECT * FROM complaints
            ORDER BY 
                CASE urgency 
                    WHEN 'critical' THEN 0 
                    WHEN 'high' THEN 1 
                    WHEN 'medium' THEN 2 
                    WHEN 'low' THEN 3 
                END ASC, 
                created_at DESC;
        """
        cursor.execute(query)
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
    except sqlite3.Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")

@app.patch("/complaints/{id}/status", response_model=ComplaintResponse)
def update_complaint_status(id: int, payload: StatusUpdate):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if complaint exists
        cursor.execute("SELECT * FROM complaints WHERE id = ?", (id,))
        row = cursor.fetchone()
        if not row:
            conn.close()
            raise HTTPException(status_code=404, detail="Complaint not found")
            
        # Update the status
        cursor.execute("UPDATE complaints SET status = ? WHERE id = ?", (payload.status, id))
        conn.commit()
        
        # Get updated record
        cursor.execute("SELECT * FROM complaints WHERE id = ?", (id,))
        updated_row = cursor.fetchone()
        conn.close()
        
        return dict(updated_row)
    except sqlite3.Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
