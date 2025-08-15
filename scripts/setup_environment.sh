#!/bin/bash

set -e

echo "Setting up Protein Modeling Application Environment..."

# Create directories
mkdir -p data/{uploads,results,temp,models/{alphafold2,rfdiffusion}}
mkdir -p logs

# Download AlphaFold2 parameters (ColabFold)
echo "Downloading AlphaFold2 parameters..."
cd data/models/alphafold2
colabfold_batch --help > /dev/null 2>&1 || echo "ColabFold not installed yet"

# Setup RFdiffusion
echo "Setting up RFdiffusion..."
if [ ! -d "data/models/rfdiffusion" ]; then
    cd data/models
    git clone https://github.com/RosettaCommons/RFdiffusion.git rfdiffusion
    cd rfdiffusion
    # Follow RFdiffusion installation instructions
    pip install -e .
    cd ../../../
fi 

# Download test data
echo "Downloading test sequences..."
cat > data/reference/test_proteins/test_sequences.fasta << 'EOF'
>test_sequence_1
MKLLILTCLVAVALARPKHPIKHQGLPQEVLNENLLRFFVAPFPEVFGKEKVNEL
>test_sequence_2
MKALIVLGLVLLSVTVQGKVFERCELARTLKRLGMDGYRGISLANWMCLAKWESGYNTRATNYNAGDRSTDYGIFQINSRYWCNDGKTPGAVNACHLSCSALLQDNIADAVACAKRVVRDPQGIRAWVAWRNRCQNRDVRQYVQGCGV
EOF

echo "Environment setup complete!"
