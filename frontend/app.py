import streamlit as st
import requests
import pandas as pd
import time
import json
from typing import Dict, List, Optional
from datetime import datetime
import plotly.express as px
import plotly.graph_objects as go

from components.input_section import render_input_section
from components.settings_popup import render_settings_popup
from components.results_table import render_results_table
from components.log_viewer import render_log_viewer
from components.progress_tracker import render_progress_tracker
from components.visualization import render_3d_visualization
from utils.auth import check_authentication, login_user, logout_user
from utils.session import init_session_state, get_session_value, set_session_value
from utils.helpers import format_sequence, validate_sequence

# Configure page
st.set_page_config(
    page_title="Protein Structure Modeling Suite",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
with open("frontend/static/css/style.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

def main():
    """Main application function"""
    
    # Initialize session state
    init_session_state()
    
    # Authentication check
    if not check_authentication():
        render_login_page()
        return
    
    # Main app layout
    render_main_app()

def render_login_page():
    """Render login/registration page"""
    st.title("🧬 Protein Structure Modeling Suite")
    st.markdown("---")
    
    tab1, tab2 = st.tabs(["Login", "Register"])
    
    with tab1:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            login_button = st.form_submit_button("Login")
            
            if login_button:
                if login_user(username, password):
                    st.success("Login successful!")
                    st.experimental_rerun()
                else:
                    st.error("Invalid credentials")
    
    with tab2:
        with st.form("register_form"):
            username = st.text_input("Choose Username")
            password = st.text_input("Choose Password", type="password")
            confirm_password = st.text_input("Confirm Password", type="password")
            email = st.text_input("Email")
            register_button = st.form_submit_button("Register")
            
            if register_button:
                if password != confirm_password:
                    st.error("Passwords don't match")
                else:
                    # Register user via API
                    response = requests.post(
                        f"{st.secrets['API_BASE_URL']}/auth/register",
                        json={
                            "username": username,
                            "password": password,
                            "email": email
                        }
                    )
                    if response.status_code == 201:
                        st.success("Registration successful! Please login.")
                    else:
                        st.error("Registration failed")

def render_main_app():
    """Render main application interface"""
    
    # Header
    col1, col2, col3 = st.columns([6, 1, 1])
    with col1:
        st.title("🧬 Protein Structure Modeling Suite")
    with col2:
        if st.button("Settings"):
            st.session_state.show_settings = True
    with col3:
        if st.button("Logout"):
            logout_user()
            st.experimental_rerun()
    
    st.markdown("---")
    
    # Settings popup
    if get_session_value("show_settings", False):
        render_settings_popup()
    
    # Main layout
    left_col, right_col = st.columns([1, 2])
    
    with left_col:
        # Input section
        st.subheader("📥 Input")
        sequences = render_input_section()
        
        # Action buttons
        col1, col2 = st.columns(2)
        with col1:
            if st.button("▶️ Run All Steps", type="primary"):
                if sequences:
                    run_pipeline(sequences, mode="all")
                else:
                    st.error("Please enter sequences first")
        
        with col2:
            if st.button("⏭️ Run Next Step"):
                if sequences:
                    run_pipeline(sequences, mode="next")
                else:
                    st.error("Please enter sequences first")
        
        # Progress tracker
        render_progress_tracker()
    
    with right_col:
        # Results section
        st.subheader("📊 Results")
        render_results_table()
        
        # Log section (collapsible)
        with st.expander("📝 Logs", expanded=False):
            render_log_viewer()

def run_pipeline(sequences: List[str], mode: str = "all"):
    """Run the protein analysis pipeline"""
    
    # Validate sequences
    valid_sequences = []
    for seq in sequences:
        if validate_sequence(seq):
            valid_sequences.append(seq)
        else:
            st.error(f"Invalid sequence: {seq[:20]}...")
    
    if not valid_sequences:
        st.error("No valid sequences to process")
        return
    
    # Get current settings
    settings = get_session_value("pipeline_settings", {})
    
    # Submit job to backend
    job_data = {
        "sequences": valid_sequences,
        "mode": mode,
        "settings": settings,
        "user_id": get_session_value("user_id")
    }
    
    try:
        response = requests.post(
            f"{st.secrets['API_BASE_URL']}/jobs/submit",
            json=job_data,
            headers={"Authorization": f"Bearer {get_session_value('access_token')}"}
        )
        
        if response.status_code == 201:
            job_id = response.json()["job_id"]
            set_session_value("current_job_id", job_id)
            st.success(f"Job submitted successfully! Job ID: {job_id}")
            
            # Start monitoring job progress
            monitor_job_progress(job_id)
        else:
            st.error(f"Failed to submit job: {response.text}")
            
    except requests.exceptions.RequestException as e:
        st.error(f"Connection error: {str(e)}")

def monitor_job_progress(job_id: str):
    """Monitor job progress and update UI"""
    
    progress_placeholder = st.empty()
    
    while True:
        try:
            response = requests.get(
                f"{st.secrets['API_BASE_URL']}/jobs/{job_id}/status",
                headers={"Authorization": f"Bearer {get_session_value('access_token')}"}
            )
            
            if response.status_code == 200:
                job_status = response.json()
                
                with progress_placeholder.container():
                    if job_status["status"] == "running":
                        st.info(f"Job running: {job_status.get('current_step', 'Unknown step')}")
                        st.progress(job_status.get("progress", 0) / 100)
                    elif job_status["status"] == "completed":
                        st.success("Job completed successfully!")
                        break
                    elif job_status["status"] == "failed":
                        st.error(f"Job failed: {job_status.get('error', 'Unknown error')}")
                        break
                    elif job_status["status"] == "queued":
                        st.info("Job is queued...")
                
                time.sleep(3)  # Update every 3 seconds
            else:
                st.error("Failed to get job status")
                break
                
        except requests.exceptions.RequestException:
            st.error("Connection error while monitoring job")
            break

if __name__ == "__main__":
    main()
