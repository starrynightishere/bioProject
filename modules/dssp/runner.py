import asyncio
import subprocess
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
import tempfile
from Bio.PDB.DSSP import DSSP, dssp_dict_from_pdb_file
from Bio.PDB import PDBParser

from ..base.module_interface import BaseModule, ModuleInput, ModuleOutput

class DSSPModule(BaseModule):
    """DSSP secondary structure assignment module"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.dssp_executable = config.get("dssp_executable", "mkdssp")
    
    async def run(self, input_data: ModuleInput) -> ModuleOutput:
        """Execute DSSP analysis"""
        start_time = time.time()
        logs = []
        
        try:
            # Validate input
            if not self.validate_input(input_data):
                raise ValueError("Invalid input data for DSSP")
            
            # Get input structure
            input_pdb = None
            if input_data.previous_results:
                if "alphafold2" in input_data.previous_results:
                    input_pdb = input_data.previous_results["alphafold2"].get("structure_file")
                elif "rfdiffusion" in input_data.previous_results:
                    # Use first design from RFdiffusion
                    designs = input_data.previous_results["rfdiffusion"].get("backbone_files", [])
                    if designs:
                        input_pdb = designs[0]
            
            if not input_pdb or not Path(input_pdb).exists():
                raise ValueError("DSSP requires structure input from previous steps")
            
            # Create temporary directory
            temp_dir = Path(tempfile.mkdtemp(prefix=f"dssp_{input_data.sequence_id}_"))
            logs.append(f"Created temporary directory: {temp_dir}")
            
            # Get settings
            settings = input_data.settings or self.config.get("default_settings", {})
            acc_array = settings.get("acc_array", "Miller")
            
            # Run DSSP analysis
            results = await self._run_dssp_analysis(
                input_pdb, temp_dir, acc_array, logs
            )
            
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
    
    async def _run_dssp_analysis(self, input_pdb: str, output_dir: Path, 
                                acc_array: str, logs: List[str]) -> Dict[str, Any]:
        """Run DSSP analysis"""
        
        # Generate DSSP file
        dssp_file = output_dir / "structure.dssp"
        
        cmd = [self.dssp_executable, "-i", input_pdb, "-o", str(dssp_file)]
        logs.append(f"Running DSSP: {' '.join(cmd)}")
        
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT
        )
        
        stdout, _ = await process.communicate()
        logs.append(f"DSSP output: {stdout.decode()}")
        
        if process.returncode != 0:
            logs.append("Direct DSSP failed, trying BioPython DSSP")
        
        # Parse DSSP using BioPython
        try:
            # Method 1: Direct from PDB
            dssp_dict = dssp_dict_from_pdb_file(input_pdb)[0]
            logs.append("Successfully parsed DSSP from PDB file")
        except:
            # Method 2: Using structure object
            parser = PDBParser(QUIET=True)
            structure = parser.get_structure("protein", input_pdb)
            model = structure[0]
            dssp_dict = dict(DSSP(model, input_pdb, acc_array=acc_array))
            logs.append(f"Successfully parsed DSSP using {acc_array} accessibility")
        
        # Analyze secondary structure
        ss_analysis = self._analyze_secondary_structure(dssp_dict)
        
        # Analyze accessibility
        acc_analysis = self._analyze_accessibility(dssp_dict)
        
        results = {
            "dssp_data": self._format_dssp_data(dssp_dict),
            "secondary_structure": ss_analysis,
            "accessibility": acc_analysis,
            "total_residues": len(dssp_dict)
        }
        
        return results
    
    def _analyze_secondary_structure(self, dssp_dict: Dict) -> Dict[str, Any]:
        """Analyze secondary structure composition"""
        ss_counts = {"H": 0, "B": 0, "E": 0, "G": 0, "I": 0, "T": 0, "S": 0, "-": 0}
        ss_sequence = []
        
        for residue_data in dssp_dict.values():
            ss = residue_data[1] if len(residue_data) > 1 else "-"
            ss_counts[ss] = ss_counts.get(ss, 0) + 1
            ss_sequence.append(ss)
        
        total = len(dssp_dict)
        ss_percentages = {ss: (count / total) * 100 for ss, count in ss_counts.items()}
        
        return {
            "counts": ss_counts,
            "percentages": ss_percentages,
            "sequence": "".join(ss_sequence),
            "alpha_helix_percent": ss_percentages.get("H", 0),
            "beta_sheet_percent": ss_percentages.get("E", 0),
            "turn_percent": ss_percentages.get("T", 0) + ss_percentages.get("S", 0)
        }
    
    def _analyze_accessibility(self, dssp_dict: Dict) -> Dict[str, Any]:
        """Analyze surface accessibility"""
        exposed_threshold = 0.25
        exposed = 0
        buried = 0
        accessibility_values = []
        
        for residue_data in dssp_dict.values():
            if len(residue_data) > 2:
                acc = residue_data[2]  # Relative accessibility
                accessibility_values.append(acc)
                if acc >= exposed_threshold:
                    exposed += 1
                else:
                    buried += 1
        
        total = len(accessibility_values)
        
        return {
            "exposed_residues": exposed,
            "buried_residues": buried,
            "exposed_percent": (exposed / total) * 100 if total > 0 else 0,
            "buried_percent": (buried / total) * 100 if total > 0 else 0,
            "mean_accessibility": sum(accessibility_values) / total if accessibility_values else 0,
            "accessibility_values": accessibility_values
        }
    
    def _format_dssp_data(self, dssp_dict: Dict) -> List[Dict[str, Any]]:
        """Format DSSP data for output table"""
        formatted_data = []
        
        for (chain_id, res_id), residue_data in dssp_dict.items():
            residue_info = {
                "chain": chain_id,
                "residue_number": res_id[1],
                "amino_acid": residue_data[0] if len(residue_data) > 0 else "X",
                "secondary_structure": residue_data[1] if len(residue_data) > 1 else "-",
                "accessibility": residue_data[2] if len(residue_data) > 2 else 0.0,
                "phi": residue_data[3] if len(residue_data) > 3 else None,
                "psi": residue_data[4] if len(residue_data) > 4 else None
            }
            formatted_data.append(residue_info)
        
        return formatted_data
    
    def validate_input(self, input_data: ModuleInput) -> bool:
        """Validate DSSP input"""
        # DSSP needs structure input from previous steps
        if input_data.previous_results:
            return ("alphafold2" in input_data.previous_results or 
                   "rfdiffusion" in input_data.previous_results)
        return False
    
    def get_required_files(self) -> List[str]:
        """Get required input files"""
        return ["structure.pdb"]
    
    def get_output_files(self) -> List[str]:
        """Get output files produced"""
        return ["structure.dssp", "secondary_structure.json"]
    
    def _collect_output_files(self, output_dir: Path) -> Dict[str, Path]:
        """Collect output files"""
        files = {}
        
        # DSSP files
        for dssp_file in output_dir.glob("*.dssp"):
            files[f"dssp_{dssp_file.stem}"] = dssp_file
        
        return files