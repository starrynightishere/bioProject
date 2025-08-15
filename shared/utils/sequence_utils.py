import re
from typing import List, Tuple, Optional
from Bio import SeqIO
from io import StringIO

def parse_sequences(input_text: str) -> List[str]:
    """Parse sequences from various input formats"""
    
    input_text = input_text.strip()
    if not input_text:
        return []
    
    # Check if it's FASTA format
    if input_text.startswith('>'):
        return parse_fasta_sequences(input_text)
    else:
        return parse_raw_sequences(input_text)

def parse_fasta_sequences(fasta_text: str) -> List[str]:
    """Parse FASTA format sequences"""
    
    sequences = []
    fasta_io = StringIO(fasta_text)
    
    try:
        for record in SeqIO.parse(fasta_io, "fasta"):
            sequence = str(record.seq).upper()
            if validate_sequence(sequence):
                sequences.append(sequence)
            else:
                raise ValueError(f"Invalid amino acid sequence: {record.id}")
    except Exception as e:
        raise ValueError(f"Error parsing FASTA: {str(e)}")
    
    return sequences

def parse_raw_sequences(raw_text: str) -> List[str]:
    """Parse raw sequences (one per line)"""
    
    sequences = []
    lines = raw_text.split('\n')
    
    for line in lines:
        sequence = clean_sequence(line)
        if sequence:
            if validate_sequence(sequence):
                sequences.append(sequence)
            else:
                raise ValueError(f"Invalid amino acid sequence: {sequence[:20]}...")
    
    return sequences

def clean_sequence(sequence: str) -> str:
    """Clean and format a sequence"""
    
    # Remove whitespace and convert to uppercase
    sequence = ''.join(sequence.split()).upper()
    
    # Remove non-amino acid characters except standard amino acids
    sequence = re.sub(r'[^ACDEFGHIKLMNPQRSTVWY]', '', sequence)
    
    return sequence

def validate_sequence(sequence: str) -> bool:
    """Validate amino acid sequence"""
    
    if not sequence:
        return False
    
    # Check length
    if len(sequence) < 10 or len(sequence) > 2000:
        return False
    
    # Check for valid amino acids
    valid_aa = set('ACDEFGHIKLMNPQRSTVWY')
    return all(aa in valid_aa for aa in sequence.upper())

def format_sequence_for_display(sequence: str, line_length: int = 60) -> str:
    """Format sequence for display with line breaks"""
    
    formatted_lines = []
    for i in range(0, len(sequence), line_length):
        formatted_lines.append(sequence[i:i+line_length])
    
    return '\n'.join(formatted_lines)

def get_sequence_composition(sequence: str) -> dict:
    """Get amino acid composition of sequence"""
    
    composition = {}
    total = len(sequence)
    
    for aa in 'ACDEFGHIKLMNPQRSTVWY':
        count = sequence.count(aa)
        composition[aa] = {
            'count': count,
            'percentage': (count / total) * 100 if total > 0 else 0
        }
    
    return composition
