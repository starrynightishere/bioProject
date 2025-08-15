#!/usr/bin/env python3

import os
import subprocess
import urllib.request
from pathlib import Path

def download_alphafold2_models():
    """Download AlphaFold2 model parameters"""
    print("Downloading AlphaFold2 models...")
    
    model_dir = Path("data/models/alphafold2")
    model_dir.mkdir(parents=True, exist_ok=True)
    
    # ColabFold will download models automatically on first use
    print("AlphaFold2 models will be downloaded automatically by ColabFold")

def download_rfdiffusion_models():
    """Download RFdiffusion model checkpoints"""
    print("Downloading RFdiffusion models...")
    
    model_dir = Path("data/models/rfdiffusion")
    model_dir.mkdir(parents=True, exist_ok=True)
    
    models = [
        "https://files.ipd.uw.edu/pub/RFdiffusion/6f5902ac237024bdd0c176cb93063dc4/Base_ckpt.pt",
        "https://files.ipd.uw.edu/pub/RFdiffusion/e29311f6f1bf1af907f9ef9f44b8328b/Complex_base_ckpt.pt",
        "https://files.ipd.uw.edu/pub/RFdiffusion/60f09a193fb5e5ccdc4980417708dbab/Complex_Fold_base_ckpt.pt"
    ]
    
    for model_url in models:
        model_name = model_url.split("/")[-1]
        model_path = model_dir / model_name
        
        if not model_path.exists():
            print(f"Downloading {model_name}...")
            urllib.request.urlretrieve(model_url, model_path)
            print(f"Downloaded {model_name}")
        else:
            print(f"{model_name} already exists")

def setup_antibody_pools():
    """Setup antibody sequence pools"""
    print("Setting up antibody pools...")
    
    # This would download real antibody databases
    # For now, we'll use the placeholder pools in the modules
    print("Using built-in antibody pools")

def main():
    """Main function"""
    print("Starting model download...")
    
    download_alphafold2_models()
    download_rfdiffusion_models()
    setup_antibody_pools()
    
    print("Model download complete!")

if __name__ == "__main__":
    main()