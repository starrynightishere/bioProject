import streamlit as st
import requests
from typing import List, Optional
from shared.utils.sequence_utils import parse_sequences, validate_uniprot_id
from shared.utils.uniprot_utils import fetch_uniprot_sequence

def render_input_section() -> List[str]:
    """Render the input section and return parsed sequences"""
    
    # Input method selection
    input_method = st.radio(
        "Input Method",
        ["Paste Sequences", "Upload File", "UniProt IDs"],
        horizontal=True
    )
    
    sequences = []
    
    if input_method == "Paste Sequences":
        sequences = render_text_input()
    elif input_method == "Upload File":
        sequences = render_file_input()
    elif input_method == "UniProt IDs":
        sequences = render_uniprot_input()
    
    # Display sequence summary
    if sequences:
        render_sequence_summary(sequences)
    
    return sequences

def render_text_input() -> List[str]:
    """Render text area for sequence input"""
    
    input_text = st.text_area(
        "Enter sequences (one per line or FASTA format)",
        height=200,
        placeholder="MKLLILTCLVAVALARPKHPIKHQGLPQEVLNENLLR...\n\nor\n\n>sequence_1\nMKLLILTCLVAVALARPKHPIKHQGLPQEVLNENLLR...\n>sequence_2\nMKALIVLGLVLLSVTVQGKVFERCELARTLKRLGMDGY..."
    )
    
    if input_text:
        try:
            sequences = parse_sequences(input_text)
            return sequences
        except Exception as e:
            st.error(f"Error parsing sequences: {str(e)}")
            return []
    
    return []

def render_file_input() -> List[str]:
    """Render file upload for sequences"""
    
    uploaded_file = st.file_uploader(
        "Upload sequence file",
        type=['fasta', 'fa', 'txt'],
        help="Upload a FASTA file or text file with sequences"
    )
    
    if uploaded_file is not None:
        try:
            content = uploaded_file.read().decode('utf-8')
            sequences = parse_sequences(content)
            return sequences
        except Exception as e:
            st.error(f"Error reading file: {str(e)}")
            return []
    
    return []

def render_uniprot_input() -> List[str]:
    """Render UniProt ID input"""
    
    uniprot_ids = st.text_area(
        "Enter UniProt IDs (one per line)",
        placeholder="P12345\nQ67890\nO13579",
        height=100
    )
    
    if uniprot_ids:
        ids = [uid.strip() for uid in uniprot_ids.split('\n') if uid.strip()]
        
        if st.button("Fetch Sequences"):
            sequences = []
            progress_bar = st.progress(0)
            
            for i, uniprot_id in enumerate(ids):
                if validate_uniprot_id(uniprot_id):
                    try:
                        sequence = fetch_uniprot_sequence(uniprot_id)
                        if sequence:
                            sequences.append(sequence)
                        else:
                            st.warning(f"Could not fetch sequence for {uniprot_id}")
                    except Exception as e:
                        st.error(f"Error fetching {uniprot_id}: {str(e)}")
                else:
                    st.error(f"Invalid UniProt ID: {uniprot_id}")
                
                progress_bar.progress((i + 1) / len(ids))
            
            st.success(f"Fetched {len(sequences)} sequences")
            return sequences
    
    return []

def render_sequence_summary(sequences: List[str]):
    """Display summary of input sequences"""
    
    with st.expander("Sequence Summary", expanded=True):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Sequences", len(sequences))
        
        with col2:
            lengths = [len(seq) for seq in sequences]
            avg_length = sum(lengths) / len(lengths) if lengths else 0
            st.metric("Average Length", f"{avg_length:.0f}")
        
        with col3:
            max_length = max(lengths) if lengths else 0
            st.metric("Max Length", max_length)
        
        # Show first few sequences
        if len(sequences) <= 5:
            for i, seq in enumerate(sequences):
                st.text(f"Seq {i+1} ({len(seq)} aa): {seq[:50]}{'...' if len(seq) > 50 else ''}")
        else:
            st.info(f"Showing first 3 of {len(sequences)} sequences:")
            for i in range(3):
                seq = sequences[i]
                st.text(f"Seq {i+1} ({len(seq)} aa): {seq[:50]}{'...' if len(seq) > 50 else ''}")
