import streamlit as st
import requests
import os
import pandas as pd
import matplotlib.pyplot as plt
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

API_URL = os.environ.get("API_URL", "http://localhost:8000").rstrip("/")

# Page Configuration
st.set_page_config(
    page_title="CivicPulse - Community Voice AI",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Theme Toggle State
if "theme" not in st.session_state:
    st.session_state.theme = "dark"  # Default to dark mode for rich aesthetics

def toggle_theme():
    st.session_state.theme = "light" if st.session_state.theme == "dark" else "dark"

IS_DARK = st.session_state.theme == "dark"

# Inject CSS Design System
css_style = f"""
<style>
    :root {{
        --bg: {"#09090b" if IS_DARK else "#ffffff"};
        --bg-subtle: {"#0c0c0f" if IS_DARK else "#f9fafb"};
        --card: {"#0c0c0f" if IS_DARK else "#ffffff"};
        --card-hover: {"#131316" if IS_DARK else "#f4f4f5"};
        --border: {"#1e1e24" if IS_DARK else "#e4e4e7"};
        --border-subtle: {"#16161a" if IS_DARK else "#f0f0f2"};
        --text: {"#fafafa" if IS_DARK else "#09090b"};
        --text-muted: #71717a;
        --text-dim: {"#52525b" if IS_DARK else "#a1a1aa"};
        --accent: #2563eb;
        --accent-muted: #1d4ed8;
        --green: {"#22c55e" if IS_DARK else "#16a34a"};
        --green-muted: {"rgba(34,197,94,0.12)" if IS_DARK else "rgba(22,163,74,0.08)"};
        --red: {"#ef4444" if IS_DARK else "#dc2626"};
        --red-muted: {"rgba(239,68,68,0.12)" if IS_DARK else "rgba(220,38,38,0.08)"};
        --amber: {"#f59e0b" if IS_DARK else "#d97706"};
        --amber-muted: {"rgba(245,158,11,0.12)" if IS_DARK else "rgba(217,119,6,0.08)"};
        --shadow: {"none" if IS_DARK else "0 1px 3px rgba(0,0,0,0.04), 0 1px 2px rgba(0,0,0,0.03)"};
        --radius: 10px;
    }}
    
    /* Hide Streamlit default components */
    header[data-testid="stHeader"], #MainMenu, footer, [data-testid="stToolbar"],
    [data-testid="stDecoration"], [data-testid="stStatusWidget"], .stDeployButton,
    div[data-testid="stSidebarCollapsedControl"] {{
        display: none !important;
    }}
    
    /* Global App Styling */
    html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"], .main, .block-container, section[data-testid="stMain"] {{
        background-color: var(--bg) !important;
        color: var(--text) !important;
        font-family: 'DM Sans', -apple-system, sans-serif !important;
    }}
    
    .block-container {{
        padding: 2rem 2.5rem 3rem !important;
        max-width: 1400px !important;
    }}
    
    /* Dashboard Cards */
    .dashboard-card {{
        background: var(--card);
        border: 1px solid var(--border);
        border-radius: var(--radius);
        padding: 1.5rem;
        box-shadow: var(--shadow);
        margin-bottom: 1.25rem;
    }}
    
    /* KPI Metrics */
    .metric-card {{ 
        background: var(--card); 
        border: 1px solid var(--border); 
        border-radius: var(--radius); 
        padding: 1.25rem 1.4rem; 
        box-shadow: var(--shadow); 
        text-align: center;
        margin-bottom: 1rem;
    }}
    .metric-label {{ 
        font-size: 0.78rem; 
        color: var(--text-muted); 
        font-weight: 600; 
        text-transform: uppercase; 
        letter-spacing: 0.05em; 
    }}
    .metric-value {{ 
        font-size: 2.25rem; 
        font-weight: 700; 
        color: var(--text); 
        letter-spacing: -0.03em; 
        margin-top: 0.25rem; 
    }}
    
    /* Priority Urgency Badges */
    .badge {{ 
        display: inline-block; 
        padding: 4px 10px; 
        border-radius: 6px; 
        font-size: 0.72rem; 
        font-weight: 600; 
        text-align: center;
        text-transform: uppercase;
        letter-spacing: 0.02em;
    }}
    .badge-critical {{ color: var(--red); background: var(--red-muted); border: 1px solid var(--red); }}
    .badge-high {{ color: var(--amber); background: var(--amber-muted); border: 1px solid var(--amber); }}
    .badge-medium {{ color: var(--accent); background: rgba(37,99,235,0.1); border: 1px solid var(--accent); }}
    .badge-low {{ color: var(--text-muted); background: var(--border-subtle); border: 1px solid var(--border); }}
    
    /* Horizontal gaps */
    [data-testid="stHorizontalBlock"] {{ gap: 1.25rem !important; }}
    
    /* Status classes */
    .status-open {{ color: var(--amber); font-weight: bold; }}
    .status-progress {{ color: var(--accent); font-weight: bold; }}
    .status-resolved {{ color: var(--green); font-weight: bold; }}
</style>
"""
st.markdown(css_style, unsafe_allow_html=True)

# Callback to handle status changes
def handle_status_change(complaint_id, state_key):
    new_status = st.session_state[state_key]
    try:
        res = requests.patch(
            f"{API_URL}/complaints/{complaint_id}/status",
            json={"status": new_status}
        )
        if res.status_code == 200:
            st.toast(f"Complaint #{complaint_id} status updated to {new_status}!", icon="✅")
        else:
            st.error(f"Failed to update status: {res.text}")
    except Exception as e:
        st.error(f"Error communicating with backend: {e}")

# Fetch complaints helper
@st.fragment
def fetch_complaints():
    try:
        res = requests.get(f"{API_URL}/complaints")
        if res.status_code == 200:
            return res.json()
        else:
            st.error(f"API Error ({res.status_code}): {res.text}")
            return []
    except Exception as e:
        st.error(f"Unable to connect to the backend API at {API_URL}. Is the backend running? ({e})")
        return []

# Custom metric card rendering
def render_metric_card(label, value):
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
    </div>
    """, unsafe_allow_html=True)

# Layout Brand Header
head_left, head_right = st.columns([8, 2])
with head_left:
    st.markdown(f"""
    <div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 1.5rem;">
        <span style="font-size: 2.2rem; color: #2563eb; font-weight: 800;">◆</span>
        <div>
            <h1 style="margin: 0; font-size: 1.8rem; font-weight: 800; letter-spacing: -0.02em;">CivicPulse</h1>
            <p style="margin: 0; font-size: 0.85rem; color: var(--text-muted);">AI-Powered Grievance Triage Dashboard</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

with head_right:
    theme_label = "☀️ Light Theme" if IS_DARK else "🌙 Dark Theme"
    st.button(theme_label, on_click=toggle_theme, use_container_width=True)

# Load data
complaints_data = fetch_complaints()
df_complaints = pd.DataFrame(complaints_data)

# KPI Counters Row
total_complaints = len(complaints_data)
critical_count = sum(1 for c in complaints_data if c['urgency'] == 'critical' and c['status'] != 'resolved')
high_count = sum(1 for c in complaints_data if c['urgency'] == 'high' and c['status'] != 'resolved')
open_count = sum(1 for c in complaints_data if c['status'] == 'open')

kpi_c1, kpi_c2, kpi_c3, kpi_c4 = st.columns(4)
with kpi_c1:
    render_metric_card("Active Critical Issues", critical_count)
with kpi_c2:
    render_metric_card("Active High Issues", high_count)
with kpi_c3:
    render_metric_card("Total Open Grievances", open_count)
with kpi_c4:
    render_metric_card("Total Registered", total_complaints)

# Content area Split: Left column (Form & Stats), Right column (Queue & Chart)
col_left, col_right = st.columns([4, 6])

with col_left:
    st.markdown("### 📥 Submit New Grievance")
    with st.container(border=True):
        with st.form("grievance_form", clear_on_submit=True):
            resident_id = st.text_input("Resident ID", placeholder="e.g. RES204", help="Your unique apartment or resident identifier.")
            complaint_text = st.text_area("Describe the Issue", placeholder="e.g. There is a water leak on the 3rd floor staircase...")
            
            submit_btn = st.form_submit_button("Submit & Analyze", use_container_width=True)
            
            if submit_btn:
                if not resident_id.strip() or not complaint_text.strip():
                    st.warning("Please fill out both the Resident ID and Complaint fields.")
                else:
                    with st.spinner("Analyzing complaint with Gemini AI..."):
                        try:
                            payload = {"resident_id": resident_id.strip(), "text": complaint_text.strip()}
                            res = requests.post(f"{API_URL}/complaints", json=payload)
                            if res.status_code == 201:
                                data = res.json()
                                st.success(f"Grievance submitted successfully as #{data['id']}!")
                                # Show classification details
                                st.markdown(f"**AI Triage Results:**")
                                col_t1, col_t2 = st.columns(2)
                                with col_t1:
                                    st.markdown(f"- **Category**: `{data['category']}`")
                                    st.markdown(f"- **Department**: `{data['department']}`")
                                with col_t2:
                                    st.markdown(f"- **Urgency**: `{data['urgency']}`")
                                    st.markdown(f"- **Resolution ETA**: `{data['estimated_resolution_hours']} hrs`")
                                st.markdown(f"**AI Draft Response:**\n*{data['draft_response']}*")
                                
                                st.rerun()
                            else:
                                st.error(f"Error from API ({res.status_code}): {res.text}")
                        except Exception as e:
                            st.error(f"Failed to submit complaint: {e}")

    st.markdown("### 📊 Category Distribution")
    with st.container(border=True):
        if not df_complaints.empty:
            counts = df_complaints['category'].value_counts()
            
            bg_color = "#0c0c0f" if IS_DARK else "#ffffff"
            text_color = "#fafafa" if IS_DARK else "#09090b"
            
            # Use modern matching colors
            colors = ['#2563eb', '#f59e0b', '#22c55e', '#ef4444', '#a855f7', '#06b6d4']
            
            fig, ax = plt.subplots(figsize=(5, 4.2), facecolor=bg_color)
            ax.set_facecolor(bg_color)
            
            wedges, texts, autotexts = ax.pie(
                counts.values,
                labels=counts.index,
                autopct='%1.1f%%',
                startangle=140,
                colors=colors[:len(counts)],
                textprops=dict(color=text_color, fontsize=10),
                wedgeprops=dict(width=0.4, edgecolor=bg_color, linewidth=2)  # Donut chart
            )
            
            for autotext in autotexts:
                autotext.set_color('#ffffff')
                autotext.set_fontsize(8)
                autotext.set_weight('bold')
                
            ax.set_title("Registered Grievances by Category", color=text_color, fontsize=12, fontweight='bold', pad=15)
            fig.tight_layout()
            
            st.pyplot(fig)
        else:
            st.info("No registered complaints to display distribution.")

with col_right:
    st.markdown("### 📋 Grievance Queue (Priority Sorted)")
    if not complaints_data:
        st.info("No grievances in the system. Use the form on the left to submit a complaint.")
    else:
        for comp in complaints_data:
            # Build card layout for each complaint
            with st.container(border=True):
                # Header row: ID, Resident ID, Urgency, Status
                c_head1, c_head2, c_head3 = st.columns([1.5, 3, 2.5])
                with c_head1:
                    st.markdown(f"**Grievance #{comp['id']}**")
                with c_head2:
                    st.markdown(f"Resident: `{comp['resident_id']}`")
                with c_head3:
                    urg = comp['urgency']
                    st.markdown(f'<div style="text-align: right;"><span class="badge badge-{urg}">{urg}</span></div>', unsafe_allow_html=True)
                
                # Text content
                st.markdown(f"**Complaint:**\n{comp['text']}")
                
                # Meta info: Category, Department, ETA
                c_meta1, c_meta2 = st.columns(2)
                with c_meta1:
                    st.markdown(f"**Category:** `{comp['category']}` | **Dept:** `{comp['department']}`")
                with c_meta2:
                    st.markdown(f"**Resolution ETA:** `{comp['estimated_resolution_hours']} hours`")
                
                # Expandable Draft Response
                with st.expander("📝 View AI Draft Response", expanded=False):
                    st.info(comp['draft_response'])
                
                # Update Status Action
                opts = ["open", "in_progress", "resolved"]
                idx = opts.index(comp['status']) if comp['status'] in opts else 0
                
                st.selectbox(
                    label=f"Update Status for #{comp['id']}",
                    options=opts,
                    index=idx,
                    key=f"status_select_{comp['id']}",
                    on_change=handle_status_change,
                    args=(comp['id'], f"status_select_{comp['id']}"),
                )
