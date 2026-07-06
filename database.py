import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "complaints.db")

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create the complaints table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resident_id TEXT NOT NULL,
            text TEXT NOT NULL,
            category TEXT NOT NULL,
            urgency TEXT NOT NULL,
            department TEXT NOT NULL,
            estimated_resolution_hours INTEGER NOT NULL,
            draft_response TEXT NOT NULL,
            status TEXT DEFAULT 'open',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.commit()
    
    # Check if table is empty
    cursor.execute("SELECT COUNT(*) FROM complaints;")
    count = cursor.fetchone()[0]
    
    if count == 0:
        # Seed 15 diverse mock complaints
        mock_complaints = [
            # 1. Water - Critical
            (
                "RES101",
                "Water main pipe burst in Block A basement, flooding the parking area. Water has been shut down for the entire block.",
                "water",
                "critical",
                "water_dept",
                2,
                "A plumbing emergency dispatch team has been routed to Block A basement to shut off the main valve and repair the burst pipe. We expect to restore water service within 2 hours. We apologize for the inconvenience."
            ),
            # 2. Electricity - Critical
            (
                "RES102",
                "Power outage in Block C with smoke coming out of the main electric meter panel on the ground floor. Smells like burning plastic.",
                "electricity",
                "critical",
                "electricity_dept",
                1,
                "Critical safety hazard! An emergency electrician is on their way to Block C to inspect the smoking meter panel. Please stay away from the meter room. Resolution is expected within 1 hour."
            ),
            # 3. Safety - Critical
            (
                "RES103",
                "Stray dogs entered the playground area and are barking aggressively at children. Parents are trapped inside the clubhouse.",
                "safety",
                "critical",
                "safety_dept",
                1,
                "Security team has been dispatched immediately to the playground to safely remove the stray dogs and ensure the safety of the residents. Expected response and resolution time is within 1 hour."
            ),
            # 4. Water - High
            (
                "RES104",
                "No water supply in Block B, flat 402 for the last 6 hours. Other flats seem to have low pressure too.",
                "water",
                "high",
                "water_dept",
                6,
                "We have logged your complaint regarding water supply in Block B. A plumber is assigned to check the booster pump and line valve for Block B. Expected resolution is within 6 hours."
            ),
            # 5. Electricity - High
            (
                "RES105",
                "Passenger lift in Block D is stuck between 3rd and 4th floor. The alarm bell is ringing, someone might be inside.",
                "electricity",
                "high",
                "electricity_dept",
                2,
                "The lift maintenance technician has been alerted and is heading to Block D to release the passengers and inspect the lift cabin. Expected resolution within 2 hours."
            ),
            # 6. Safety - High
            (
                "RES106",
                "Main gate CCTV camera appears to be broken or spray-painted black. Security guards are unaware.",
                "safety",
                "high",
                "safety_dept",
                8,
                "Thank you for reporting this issue. A technician has been scheduled to inspect and clean/replace the main gate CCTV camera to restore visual monitoring. Estimated resolution time is 8 hours."
            ),
            # 7. Noise - Medium
            (
                "RES107",
                "Resident in flat 805 is playing extremely loud music at 11:30 PM on a weekday, disturbing sleep.",
                "noise",
                "medium",
                "noise_control",
                4,
                "We apologize for the disturbance. Our on-duty security patrol has been instructed to visit flat 805 and request them to comply with society quiet hours immediately."
            ),
            # 8. Maintenance - Medium
            (
                "RES108",
                "Large pothole has developed right at the entrance gate, causing cars to scrape their bottom when entering.",
                "maintenance",
                "medium",
                "maintenance_dept",
                24,
                "Thank you for the feedback. The maintenance team will fill the pothole at the main entrance gate with asphalt patch tomorrow morning. Estimated resolution time is 24 hours."
            ),
            # 9. Billing - Medium
            (
                "RES109",
                "Maintenance invoice for July 2026 shows double charges for gym membership that I cancelled last month.",
                "billing",
                "medium",
                "billing_dept",
                48,
                "We have received your billing query. Our accounting department will review your gym membership cancellation request from last month and apply a credit note if double-charged. Resolution expected within 48 hours."
            ),
            # 10. Water - Low
            (
                "RES110",
                "Slow dripping leak from the common area faucet near the garden path. Wasting water.",
                "water",
                "low",
                "water_dept",
                24,
                "Thank you for pointing this out. A plumber will replace the washer on the garden faucet during routine maintenance tomorrow. Expected resolution within 24 hours."
            ),
            # 11. Electricity - Low
            (
                "RES111",
                "The street light outside Block F has been flickering continuously for the last two days.",
                "electricity",
                "low",
                "electricity_dept",
                48,
                "We have noted the flickering street light outside Block F. A maintenance technician will replace the LED bulb/choke during their next daily rounds. Expected resolution within 48 hours."
            ),
            # 12. Noise - Low
            (
                "RES112",
                "Lawn mower being operated very early on Sunday morning (6:30 AM), disrupting quiet hours.",
                "noise",
                "low",
                "noise_control",
                12,
                "Thank you for notifying us. We have instructed the gardening staff to not operate heavy machinery before 8:00 AM on weekends."
            ),
            # 13. Maintenance - Low
            (
                "RES113",
                "The walls in the lobby of Block E have peeling paint and water stains from last week's rain.",
                "maintenance",
                "low",
                "maintenance_dept",
                72,
                "We have logged your report about the paint peeling in Block E lobby. Painting and waterproofing repairs are scheduled for later this week. Expected resolution is within 72 hours."
            ),
            # 14. Billing - Low
            (
                "RES114",
                "Late fee applied to my account despite paying two days before the due date. Please check payment logs.",
                "billing",
                "low",
                "billing_dept",
                72,
                "Thank you for reaching out. We will verify your transaction clearance date with the bank logs and adjust any mistakenly applied late fees. Expected resolution is within 72 hours."
            ),
            # 15. Safety - Medium
            (
                "RES115",
                "The fire extinguisher in Block B, 2nd floor has expired inspection tag from last year.",
                "safety",
                "medium",
                "safety_dept",
                24,
                "Thank you for bringing this safety concern to our attention. A security team member will inspect and replace/refill the fire extinguisher on Block B 2nd floor tomorrow. Expected resolution is within 24 hours."
            ),
        ]
        
        cursor.executemany("""
            INSERT INTO complaints (resident_id, text, category, urgency, department, estimated_resolution_hours, draft_response)
            VALUES (?, ?, ?, ?, ?, ?, ?);
        """, mock_complaints)
        conn.commit()
        print(f"Database initialized and seeded with {len(mock_complaints)} complaints.")
    else:
        print("Database already contains data. Skipping seeding.")
        
    conn.close()

if __name__ == "__main__":
    init_db()
