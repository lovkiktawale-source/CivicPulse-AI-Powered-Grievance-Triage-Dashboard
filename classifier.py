import os
import time
import random
from typing import Literal
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

CategoryType = Literal['water', 'electricity', 'safety', 'noise', 'maintenance', 'billing']
UrgencyType = Literal['low', 'medium', 'high', 'critical']
DeptType = Literal['water_dept', 'electricity_dept', 'safety_dept', 'noise_control', 'maintenance_dept', 'billing_dept']

class TriageResult(BaseModel):
    category: CategoryType = Field(description="The general category of the grievance.")
    urgency: UrgencyType = Field(description="The urgency level based on severity and risk.")
    department: DeptType = Field(description="The department responsible for resolving the issue. Must match the department enum exactly.")
    estimated_resolution_hours: int = Field(description="Estimated hours to resolve the issue.")
    draft_response: str = Field(description="A helpful, professional response to draft for the resident acknowledging their specific issue.")

def rule_based_classify(text: str) -> TriageResult:
    """Fallback rule-based keyword classifier if Gemini is unavailable."""
    text_lower = text.lower()
    
    # 1. Determine category and department
    category: CategoryType = "maintenance"
    department: DeptType = "maintenance_dept"
    
    # Keywords matching
    if any(k in text_lower for k in ["water", "leak", "pipe", "plumb", "drain", "sewer", "flood", "faucet", "flush", "tap", "clog"]):
        category = "water"
        department = "water_dept"
    elif any(k in text_lower for k in ["electricity", "power", "outage", "fuse", "electric", "meter", "blackout", "shock", "wire", "spark", "flicker"]):
        category = "electricity"
        department = "electricity_dept"
    elif any(k in text_lower for k in ["safety", "security", "guard", "thief", "theft", "stranger", "camera", "cctv", "trespass", "dog", "fire", "extinguisher"]):
        category = "safety"
        department = "safety_dept"
    elif any(k in text_lower for k in ["noise", "loud", "music", "party", "disturb", "bark", "construction", "quiet hour"]):
        category = "noise"
        department = "noise_control"
    elif any(k in text_lower for k in ["billing", "charge", "invoice", "payment", "fee", "bill", "rent", "cost"]):
        category = "billing"
        department = "billing_dept"
    elif any(k in text_lower for k in ["maintenance", "lift", "elevator", "pothole", "paint", "crack", "lobby", "cleaning", "garbage", "trash", "gate"]):
        category = "maintenance"
        department = "maintenance_dept"
        
    # 2. Determine urgency
    urgency: UrgencyType = "low"
    if any(k in text_lower for k in ["smoke", "fire", "burning", "burst", "flood", "shock", "spark", "injury", "danger", "emergency", "trapped"]):
        urgency = "critical"
    elif any(k in text_lower for k in ["stuck", "broken", "outage", "leak", "theft", "no water", "no power", "urgent", "robbery"]):
        urgency = "high"
    elif any(k in text_lower for k in ["noise", "loud", "disturb", "flicker", "pothole", "cancel", "double charge"]):
        urgency = "medium"
        
    # 3. Estimated resolution hours
    hours_map = {
        "critical": 2,
        "high": 12,
        "medium": 24,
        "low": 72
    }
    estimated_resolution_hours = hours_map[urgency]
    
    # 4. Draft response
    draft_response = (
        f"Thank you for reporting this issue. We have categorized your complaint under '{category}' "
        f"and assigned it to '{department}' with '{urgency}' priority. "
        f"We expect our team to resolve this issue within {estimated_resolution_hours} hours."
    )
    
    return TriageResult(
        category=category,
        urgency=urgency,
        department=department,
        estimated_resolution_hours=estimated_resolution_hours,
        draft_response=draft_response
    )

def classify_complaint(text: str, api_key: str = None) -> TriageResult:
    """
    Classify a complaint text using Gemini with Structured Outputs.
    Applies exponential backoff with jitter on API failure.
    Falls back to a keyword-based classifier if Gemini is unavailable or fails after retries.
    """
    key = api_key or os.environ.get("GEMINI_API_KEY")
    if not key or key == "mock_key_for_testing":
        # Fallback directly for tests or when no key is present
        return rule_based_classify(text)
        
    try:
        client = genai.Client(api_key=key)
        
        max_retries = 3
        base_delay = 1.0
        
        for attempt in range(max_retries + 1):
            try:
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=(
                        f"Analyze the following residential society/smart city complaint and categorize it. "
                        f"Provide your response using the schema exactly. \n"
                        f"Complaint text: {text}"
                    ),
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=TriageResult,
                    )
                )
                
                # Parse output and return
                return TriageResult.model_validate_json(response.text)
                
            except Exception as e:
                if attempt == max_retries:
                    raise e
                # Exponential backoff with jitter
                delay = (base_delay * (2 ** attempt)) + (random.random() * 0.5)
                time.sleep(delay)
                
    except Exception as e:
        print(f"Gemini API classification failed after retries: {e}. Falling back to rule-based classifier.")
        return rule_based_classify(text)
