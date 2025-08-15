import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, Any, List, Optional
import requests
import json

def render_results_table():
    """Render the results table component"""
    
    # Get results from session state or API
    results_data = get_results_data()
    
    if not results_data:
        st.info("No results available. Submit a job to see results here.")
        return
    
    # Convert to DataFrame for better display
    df = create_results_dataframe(results_data)
    
    # Filter and search options
    with st.expander("Filters", expanded=False):
        col1, col2 = st.columns(2)
        
        with col1:
            sequence_filter = st.selectbox(
                "Filter by Sequence",
                ["All"] + list(df['sequence_id'].unique()) if 'sequence_id' in df.columns else []
            )
        
        with col2:
            status_filter = st.selectbox(
                "Filter by Status",
                ["All", "Completed", "Running", "Failed", "Queued"]
            )
    
    # Apply filters
    filtered_df = apply_filters(df, sequence_filter, status_filter)
    
    # Main results table
    if not filtered_df.empty:
        st.subheader("📊 Results")
        
        # Interactive table with st.data_editor for better functionality
        edited_df = st.data_editor(
            filtered_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "sequence_id": st.column_config.TextColumn("Sequence ID", width="medium"),
                "alphafold2_confidence": st.column_config.ProgressColumn(
                    "AF2 Confidence", 
                    min_value=0, 
                    max_value=100,
                    format="%.1f%%"
                ),
                "dssp_alpha_helix": st.column_config.ProgressColumn(
                    "α-Helix %",
                    min_value=0,
                    max_value=100,
                    format="%.1f%%"
                ),
                "dssp_beta_sheet": st.column_config.ProgressColumn(
                    "β-Sheet %",
                    min_value=0,
                    max_value=100,
                    format="%.1f%%"
                ),
                "autodock_best_affinity": st.column_config.NumberColumn(
                    "Best Affinity (kcal/mol)",
                    format="%.2f"
                ),
                "view_3d": st.column_config.LinkColumn("3D View", display_text="View"),
                "download": st.column_config.LinkColumn("Download", display_text="💾")
            }
        )
        
        # Action buttons for selected rows
        render_action_buttons(edited_df)
        
        # Visualization section
        render_results_visualizations(filtered_df)
    
    else:
        st.warning("No results match the current filters.")

def get_results_data() -> Optional[Dict[str, Any]]:
    """Get results data from API or session state"""
    
    # Check if we have a current job
    current_job_id = st.session_state.get("current_job_id")
    
    if current_job_id:
        try:
            response = requests.get(
                f"{st.secrets['API_BASE_URL']}/results/{current_job_id}",
                headers={"Authorization": f"Bearer {st.session_state.get('access_token')}"}
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                st.error(f"Failed to fetch results: {response.status_code}")
                return None
                
        except requests.exceptions.RequestException as e:
            st.error(f"Connection error: {str(e)}")
            return None
    
    # Return cached results if available
    return st.session_state.get("cached_results")

def create_results_dataframe(results_data: Dict[str, Any]) -> pd.DataFrame:
    """Convert results data to DataFrame"""
    
    rows = []
    
    for sequence_id, sequence_results in results_data.items():
        row = {"sequence_id": sequence_id}
        
        # AlphaFold2 results
        if "alphafold2" in sequence_results:
            af2_results = sequence_results["alphafold2"]
            row["alphafold2_confidence"] = af2_results.get("mean_plddt", 0)
            row["alphafold2_residues"] = af2_results.get("num_residues", 0)
        
        # RFdiffusion results
        if "rfdiffusion" in sequence_results:
            rf_results = sequence_results["rfdiffusion"]
            row["rfdiffusion_designs"] = rf_results.get("backbone_designs", 0)
            row["rfdiffusion_human_binders"] = rf_results.get("human_binder_designs", 0)
            row["rfdiffusion_rabbit_binders"] = rf_results.get("rabbit_binder_designs", 0)
        
        # DSSP results
        if "dssp" in sequence_results:
            dssp_results = sequence_results["dssp"]
            ss_analysis = dssp_results.get("secondary_structure", {})
            row["dssp_alpha_helix"] = ss_analysis.get("alpha_helix_percent", 0)
            row["dssp_beta_sheet"] = ss_analysis.get("beta_sheet_percent", 0)
            row["dssp_turn"] = ss_analysis.get("turn_percent", 0)
            
            acc_analysis = dssp_results.get("accessibility", {})
            row["dssp_exposed"] = acc_analysis.get("exposed_percent", 0)
        
        # AutoDock results
        if "autodock" in sequence_results:
            dock_results = sequence_results["autodock"]
            best_affinity = float('inf')
            total_poses = 0
            
            for ligand, ligand_results in dock_results.items():
                if isinstance(ligand_results, dict) and "best_affinity" in ligand_results:
                    if ligand_results["best_affinity"] < best_affinity:
                        best_affinity = ligand_results["best_affinity"]
                    total_poses += ligand_results.get("num_poses", 0)
            
            row["autodock_best_affinity"] = best_affinity if best_affinity != float('inf') else None
            row["autodock_total_poses"] = total_poses
        
        # Add action links
        row["view_3d"] = f"/view_3d/{sequence_id}"
        row["download"] = f"/download/{sequence_id}"
        
        rows.append(row)
    
    return pd.DataFrame(rows)

def apply_filters(df: pd.DataFrame, sequence_filter: str, status_filter: str) -> pd.DataFrame:
    """Apply filters to the DataFrame"""
    
    filtered_df = df.copy()
    
    if sequence_filter != "All":
        filtered_df = filtered_df[filtered_df['sequence_id'] == sequence_filter]
    
    # Status filtering would require status information in the data
    # This is simplified for now
    
    return filtered_df

def render_action_buttons(df: pd.DataFrame):
    """Render action buttons for selected rows"""
    
    if not df.empty:
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            if st.button("🔍 View Selected"):
                st.info("3D visualization feature coming soon!")
        
        with col2:
            if st.button("📊 Compare"):
                st.info("Comparison feature coming soon!")
        
        with col3:
            if st.button("💾 Download All"):
                st.info("Bulk download feature coming soon!")
        
        with col4:
            if st.button("🔄 Rerun"):
                st.info("Rerun feature coming soon!")

def render_results_visualizations(df: pd.DataFrame):
    """Render result visualizations"""
    
    if df.empty:
        return
    
    st.subheader("📈 Visualizations")
    
    tab1, tab2, tab3 = st.tabs(["Confidence Scores", "Secondary Structure", "Binding Affinity"])
    
    with tab1:
        if "alphafold2_confidence" in df.columns:
            fig = px.bar(
                df,
                x="sequence_id",
                y="alphafold2_confidence",
                title="AlphaFold2 Confidence Scores",
                labels={"alphafold2_confidence": "Confidence Score (%)", "sequence_id": "Sequence ID"}
            )
            fig.add_hline(y=70, line_dash="dash", line_color="green", annotation_text="High Confidence")
            fig.add_hline(y=50, line_dash="dash", line_color="orange", annotation_text="Medium Confidence")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No confidence data available")
    
    with tab2:
        if all(col in df.columns for col in ["dssp_alpha_helix", "dssp_beta_sheet", "dssp_turn"]):
            ss_data = df[["sequence_id", "dssp_alpha_helix", "dssp_beta_sheet", "dssp_turn"]].melt(
                id_vars=["sequence_id"],
                var_name="structure_type",
                value_name="percentage"
            )
            
            fig = px.bar(
                ss_data,
                x="sequence_id",
                y="percentage",
                color="structure_type",
                title="Secondary Structure Composition",
                labels={"percentage": "Percentage (%)", "sequence_id": "Sequence ID"}
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No secondary structure data available")
    
    with tab3:
        if "autodock_best_affinity" in df.columns:
            df_dock = df.dropna(subset=["autodock_best_affinity"])
            if not df_dock.empty:
                fig = px.scatter(
                    df_dock,
                    x="sequence_id",
                    y="autodock_best_affinity",
                    title="Best Binding Affinity",
                    labels={"autodock_best_affinity": "Binding Affinity (kcal/mol)", "sequence_id": "Sequence ID"}
                )
                fig.add_hline(y=-7, line_dash="dash", line_color="green", annotation_text="Strong Binding")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No binding affinity data available")
        else:
            st.info("No docking data available")