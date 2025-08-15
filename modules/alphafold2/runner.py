
import asyncio
import subprocess
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
import tempfile
import json

from ..base.module_interface import BaseModule, ModuleInput, ModuleOutput

class AlphaFold2Module(BaseModule):
    """AlphaFold2 protein structure prediction module"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.model_path = Path(config.get("model_path", "./data/models/alphafold2"))
        self.conda_env = config.get("conda_env", "colabfold")
    
    async def run(self, input_data: ModuleInput) -> ModuleOutput:
        """Execute AlphaFold2 prediction"""
        start_time = time.time()
        logs = []
        
        try:
            # Validate input
            if not self.validate_input(input_data):
                raise ValueError("Invalid input data for AlphaFold2")
            
            # Create temporary directory
            temp_dir = Path(tempfile.mkdtemp(prefix=f"alphafold2_{input_data.sequence_id}_"))
            logs.append(f"Created temporary directory: {temp_dir}")
            
            # Prepare input files
            fasta_file = temp_dir / f"{input_data.sequence_id}.fasta"
            with open(fasta_file, 'w') as f:
                f.write(f">{input_data.sequence_id}\n{input_data.sequence}\n")
            
            # Get settings
            settings = input_data.settings or self.config.get("default_settings", {})
            model_type = settings.get("model_type", "auto")
            num_recycles = settings.get("num_recycles", 3)
            relax_max_iterations = settings.get("relax_max_iterations", 200)
            
            # Run ColabFold (AlphaFold2 implementation)
            cmd = [
                "colabfold_batch",
                str(fasta_file),
                str(temp_dir),
                "--model-type", model_type,
                "--num-recycle", str(num_recycles),
                "--relax-max-iter", str(relax_max_iterations),
                "--zip"
            ]
            
            logs.append(f"Running command: {' '.join(cmd)}")
            
            # Execute command
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT
            )
            
            stdout, _ = await process.communicate()
            logs.append(f"ColabFold output: {stdout.decode()}")
            
            if process.returncode != 0:
                raise RuntimeError(f"AlphaFold2 failed with return code {process.returncode}")
            
            # Parse results
            results = self._parse_results(temp_dir, input_data.sequence_id)
            output_files = self._collect_output_files(temp_dir, input_data.sequence_id)
            
            execution_time = time.time() - start_time
            
            return ModuleOutput(
                sequence_id=input_data.sequence_id,
                module_name=self.name,
                status="completed",
                results=results,
                output_files=output_files,
                logs=logs,
                execution_time=execution_time
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            logs.append(f"Error: {str(e)}")
            
            return ModuleOutput(
                sequence_id=input_data.sequence_id,
                module_name=self.name,
                status="failed",
                results={},
                output_files={},
                logs=logs,
                execution_time=execution_time,
                error=str(e)
            )
    
    def validate_input(self, input_data: ModuleInput) -> bool:
        """Validate AlphaFold2 input"""
        if not input_data.sequence:
            return False
        if len(input_data.sequence) < 10 or len(input_data.sequence) > 2000:
            return False
        # Check for valid amino acid sequence
        valid_aa = set("ACDEFGHIKLMNPQRSTVWY")
        return all(aa.upper() in valid_aa for aa in input_data.sequence)
    
    def get_required_files(self) -> List[str]:
        """Get required input files"""
        return ["sequence.fasta"]
    
    def get_output_files(self) -> List[str]:
        """Get output files produced"""
        return ["structure.pdb", "confidence.json", "pae.png", "coverage.png"]
    
    def _parse_results(self, output_dir: Path, sequence_id: str) -> Dict[str, Any]:
        """Parse AlphaFold2 results"""
        results = {}
        
        # Find result files
        pdb_files = list(output_dir.glob(f"{sequence_id}*unrelaxed*.pdb"))
        json_files = list(output_dir.glob(f"{sequence_id}*.json"))
        
        if pdb_files:
            results["structure_file"] = str(pdb_files[0])
            results["num_residues"] = self._count_residues(pdb_files[0])
        
        if json_files:
            with open(json_files[0]) as f:
                data = json.load(f)
                results["confidence_scores"] = data.get("confidenceScore", [])
                results["mean_plddt"] = sum(results["confidence_scores"]) / len(results["confidence_scores"])
                results["pae"] = data.get("pae", [])
        
        return results
    
    def _collect_output_files(self, output_dir: Path, sequence_id: str) -> Dict[str, Path]:
        """Collect output files"""
        files = {}
        
        # Structure files
        for pdb_file in output_dir.glob(f"{sequence_id}*.pdb"):
            files[f"structure_{pdb_file.stem}"] = pdb_file
        
        # Image files
        for img_file in output_dir.glob(f"{sequence_id}*.png"):
            files[f"plot_{img_file.stem}"] = img_file
        
        # JSON files
        for json_file in output_dir.glob(f"{sequence_id}*.json"):
            files[f"data_{json_file.stem}"] = json_file
        
        return files
    
    def _count_residues(self, pdb_file: Path) -> int:
        """Count residues in PDB file"""
        count = 0
        with open(pdb_file) as f:
            for line in f:
                if line.startswith("ATOM") and line[12:16].strip() == "CA":
                    count += 1
        return count