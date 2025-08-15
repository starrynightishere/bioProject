import asyncio
import subprocess
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
import tempfile
import json

from ..base.module_interface import BaseModule, ModuleInput, ModuleOutput
from .antibody_pools.human_pool import get_human_antibody_pool
from .antibody_pools.rabbit_pool import get_rabbit_antibody_pool

class RFdiffusionModule(BaseModule):
    """RFdiffusion protein design and binder prediction module"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.rfdiffusion_path = Path(config.get("rfdiffusion_path", "./RFdiffusion"))
        self.conda_env = config.get("conda_env", "SE3nv")
    
    async def run(self, input_data: ModuleInput) -> ModuleOutput:
        """Execute RFdiffusion design"""
        start_time = time.time()
        logs = []
        
        try:
            # Validate input
            if not self.validate_input(input_data):
                raise ValueError("Invalid input data for RFdiffusion")
            
            # Create temporary directory
            temp_dir = Path(tempfile.mkdtemp(prefix=f"rfdiffusion_{input_data.sequence_id}_"))
            logs.append(f"Created temporary directory: {temp_dir}")
            
            # Get input structure from AlphaFold2 results
            input_pdb = None
            if input_data.previous_results and "alphafold2" in input_data.previous_results:
                input_pdb = input_data.previous_results["alphafold2"].get("structure_file")
            
            if not input_pdb:
                raise ValueError("RFdiffusion requires structure input from AlphaFold2")
            
            # Get settings
            settings = input_data.settings or self.config.get("default_settings", {})
            num_designs = settings.get("num_designs", 10)
            timesteps = settings.get("timesteps", 100)
            use_antibody_pools = settings.get("use_antibody_pools", True)
            
            # Run RFdiffusion
            results = {}
            output_files = {}
            
            # Binder design mode
            if use_antibody_pools:
                # Human antibody binder design
                human_results = await self._run_binder_design(
                    input_pdb, temp_dir, "human", num_designs, timesteps, logs
                )
                results.update(human_results)
                
                # Rabbit antibody binder design
                rabbit_results = await self._run_binder_design(
                    input_pdb, temp_dir, "rabbit", num_designs, timesteps, logs
                )
                results.update(rabbit_results)
            
            # Backbone redesign mode
            backbone_results = await self._run_backbone_design(
                input_pdb, temp_dir, num_designs, timesteps, logs
            )
            results.update(backbone_results)
            
            # Collect output files
            output_files = self._collect_output_files(temp_dir)
            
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
    
    async def _run_binder_design(self, input_pdb: str, output_dir: Path, 
                                species: str, num_designs: int, timesteps: int, 
                                logs: List[str]) -> Dict[str, Any]:
        """Run binder design with antibody pools"""
        
        # Get antibody pool
        if species == "human":
            antibody_pool = get_human_antibody_pool()
        elif species == "rabbit":
            antibody_pool = get_rabbit_antibody_pool()
        else:
            raise ValueError(f"Unknown species: {species}")
        
        # Create antibody pool file
        pool_file = output_dir / f"{species}_antibody_pool.pdb"
        with open(pool_file, 'w') as f:
            f.write(antibody_pool)
        
        # Run RFdiffusion binder design
        cmd = [
            "python", str(self.rfdiffusion_path / "scripts" / "run_inference.py"),
            f"inference.input_pdb={input_pdb}",
            f"inference.output_prefix={output_dir}/{species}_binder",
            f"inference.num_designs={num_designs}",
            f"denoiser.noise_scale_ca=0",
            f"denoiser.noise_scale_frame=0",
            f"contigmap.contigs=[10-40/A163-181/10-40]",  # Example contig for binder
            f"inference.ckpt_override_path={self.rfdiffusion_path}/models/ActiveSite_ckpt.pt"
        ]
        
        logs.append(f"Running {species} binder design: {' '.join(cmd)}")
        
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            cwd=self.rfdiffusion_path
        )
        
        stdout, _ = await process.communicate()
        logs.append(f"RFdiffusion {species} output: {stdout.decode()}")
        
        if process.returncode != 0:
            raise RuntimeError(f"RFdiffusion {species} binder design failed")
        
        # Parse results
        binder_files = list(output_dir.glob(f"{species}_binder_*.pdb"))
        
        return {
            f"{species}_binder_designs": len(binder_files),
            f"{species}_binder_files": [str(f) for f in binder_files]
        }
    
    async def _run_backbone_design(self, input_pdb: str, output_dir: Path, 
                                  num_designs: int, timesteps: int, 
                                  logs: List[str]) -> Dict[str, Any]:
        """Run backbone redesign"""
        
        cmd = [
            "python", str(self.rfdiffusion_path / "scripts" / "run_inference.py"),
            f"inference.input_pdb={input_pdb}",
            f"inference.output_prefix={output_dir}/backbone_design",
            f"inference.num_designs={num_designs}",
            f"diffuser.T={timesteps}",
            "contigmap.contigs=[A1-150]"  # Example: redesign entire chain A
        ]
        
        logs.append(f"Running backbone design: {' '.join(cmd)}")
        
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            cwd=self.rfdiffusion_path
        )
        
        stdout, _ = await process.communicate()
        logs.append(f"RFdiffusion backbone output: {stdout.decode()}")
        
        if process.returncode != 0:
            raise RuntimeError("RFdiffusion backbone design failed")
        
        # Parse results
        design_files = list(output_dir.glob("backbone_design_*.pdb"))
        
        return {
            "backbone_designs": len(design_files),
            "backbone_files": [str(f) for f in design_files]
        }
    
    def validate_input(self, input_data: ModuleInput) -> bool:
        """Validate RFdiffusion input"""
        # RFdiffusion needs structure input from previous step
        return bool(input_data.previous_results and "alphafold2" in input_data.previous_results)
    
    def get_required_files(self) -> List[str]:
        """Get required input files"""
        return ["input_structure.pdb"]
    
    def get_output_files(self) -> List[str]:
        """Get output files produced"""
        return ["designed_structures.pdb", "design_metrics.json"]
    
    def _collect_output_files(self, output_dir: Path) -> Dict[str, Path]:
        """Collect output files"""
        files = {}
        
        # All PDB files
        for pdb_file in output_dir.glob("*.pdb"):
            files[f"design_{pdb_file.stem}"] = pdb_file
        
        return files