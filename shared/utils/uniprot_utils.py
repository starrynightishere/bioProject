import requests
import re
from typing import Optional

def validate_uniprot_id(uniprot_id: str) -> bool:
    """Validate UniProt ID format"""
    
    # UniProt ID patterns
    patterns = [
        r'^[OPQ][0-9][A-Z0-9]{3}[0-9],  # New format
        r'^[A-NR-Z][0-9][A-Z][A-Z0-9]{2}[0-9],  # Old format
        r'^[A-NR-Z][0-9][A-Z][A-Z0-9]{2}[0-9]-[0-9]+  # Isoform
    ]
    
    return any(re.match(pattern, uniprot_id.upper()) for pattern in patterns)

def fetch_uniprot_sequence(uniprot_id: str) -> Optional[str]:
    """Fetch protein sequence from UniProt"""
    
    url = f"https://www.uniprot.org/uniprot/{uniprot_id}.fasta"
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        
        # Parse FASTA content
        fasta_content = response.text
        if not fasta_content.startswith('>'):
            return None
        
        # Extract sequence (everything after the first line)
        lines = fasta_content.split('\n')[1:]
        sequence = ''.join(lines).replace(' ', '').replace('\n', '').upper()
        
        return sequence if sequence else None
        
    except requests.exceptions.RequestException:
        return None
