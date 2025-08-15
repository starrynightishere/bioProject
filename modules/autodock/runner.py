import asyncio
import subprocess
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
import tempfile
import json

from ..base.module_interface import BaseModule, ModuleInput, ModuleOutput

class AutoDockModule(BaseModule):
    """AutoDock Vina molecular docking module"""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.vina_executable = config.get("vina_executable", "vina")
        self.obabel_executable = config.get("obabel_executable", "obabel")
        self.prepare_receptor_script = config.get("prepare_receptor_script", "prepare_receptor4.py")
        self.prepare_ligand_script = config.get("prepare_ligand_script", "prepare_ligand4.py")
    
    async def run(self, input_data: ModuleInput) -> ModuleOutput:
        """Execute AutoDock Vina docking"""
        start_time = time.time()
        logs = []
        
        try:
            # Validate input
            if not self.validate_input(input_data):
                raise ValueError("Invalid input data for AutoDock")
            
            # Get input structure
            input_pdb = self._get_input_structure(input_data)
            if not input_pdb:
                raise ValueError("AutoDock requires structure input from previous steps")
            
            # Create temporary directory
            temp_dir = Path(tempfile.mkdtemp(prefix=f"autodock_{input_data.sequence_id}_"))
            logs.append(f"Created temporary directory: {temp_dir}")
            
            # Get settings
            settings = input_data.settings or self.config.get("default_settings", {})
            
            # Get ligands (this would be configurable)
            ligands = settings.get("ligands", self._get_default_ligands())
            
            results = {}
            output_files = {}
            
            # Process each ligand
            for ligand_name, ligand_data in ligands.items():
                logs.append(f"Processing ligand: {ligand_name}")
                
                ligand_results = await self._dock_ligand(
                    input_pdb, ligand_data, temp_dir, ligand_name, settings, logs
                )
                
                results[ligand_name] = ligand_results
            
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
    
    def _get_input_structure(self, input_data: ModuleInput) -> Optional[str]:
        """Get input structure from previous results"""
        if not input_data.previous_results:
            return None
        
        # Priority order: RFdiffusion -> AlphaFold2
        if "rfdiffusion" in input_data.previous_results:
            designs = input_data.previous_results["rfdiffusion"].get("backbone_files", [])
            if designs:
                return designs[0]
        
        if "alphafold2" in input_data.previous_results:
            return input_data.previous_results["alphafold2"].get("structure_file")
        
        return None
    
    async def _dock_ligand(self, receptor_pdb: str, ligand_data: Dict[str, Any], 
                          output_dir: Path, ligand_name: str, settings: Dict[str, Any], 
                          logs: List[str]) -> Dict[str, Any]:
        """Dock a single ligand"""
        
        # Prepare receptor
        receptor_pdbqt = await self._prepare_receptor(receptor_pdb, output_dir, logs)
        
        # Prepare ligand
        ligand_pdbqt = await self._prepare_ligand(ligand_data, output_dir, ligand_name, logs)
        
        # Define binding site (this would be more sophisticated in practice)
        binding_site = self._define_binding_site(receptor_pdb, settings)
        
        # Create configuration file
        config_file = output_dir / f"config_{ligand_name}.txt"
        self._create_config_file(config_file, receptor_pdbqt, ligand_pdbqt, binding_site, settings)
        
        # Run Vina
        output_file = output_dir / f"output_{ligand_name}.pdbqt"
        log_file = output_dir / f"log_{ligand_name}.txt"
        
        cmd = [
            self.vina_executable,
            "--config", str(config_file),
            "--out", str(output_file),
            "--log", str(log_file)
        ]
        
        logs.append(f"Running Vina for {ligand_name}: {' '.join(cmd)}")
        
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT
        )
        
        stdout, _ = await process.communicate()
        logs.append(f"Vina output for {ligand_name}: {stdout.decode()}")
        
        if process.returncode != 0:
            raise RuntimeError(f"Vina failed for ligand {ligand_name}")
        
        # Parse results
        return self._parse_docking_results(output_file, log_file, logs)
    
    async def _prepare_receptor(self, pdb_file: str, output_dir: Path, logs: List[str]) -> str:
        """Prepare receptor for docking"""
        
        # Clean PDB (remove water, heteroatoms except ligands)
        clean_pdb = output_dir / "receptor_clean.pdb"
        with open(pdb_file, 'r') as infile, open(clean_pdb, 'w') as outfile:
            for line in infile:
                if line.startswith('ATOM') or line.startswith('TER'):
                    outfile.write(line)
            outfile.write('END\n')
        
        # Convert to PDBQT using MGLtools
        receptor_pdbqt = output_dir / "receptor.pdbqt"
        
        cmd = [
            "python2", self.prepare_receptor_script,
            "-r", str(clean_pdb),
            "-o", str(receptor_pdbqt),
            "-A", "hydrogens",
            "-U", "nphs_lps",
            "-v"
        ]
        
        logs.append(f"Preparing receptor: {' '.join(cmd)}")
        
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT
        )
        
        stdout, _ = await process.communicate()
        logs.append(f"Receptor preparation output: {stdout.decode()}")
        
        if process.returncode != 0 or not receptor_pdbqt.exists():
            raise RuntimeError("Failed to prepare receptor")
        
        return str(receptor_pdbqt)
    
    async def _prepare_ligand(self, ligand_data: Dict[str, Any], output_dir: Path, 
                             ligand_name: str, logs: List[str]) -> str:
        """Prepare ligand for docking"""
        
        ligand_format = ligand_data.get("format", "smiles")
        ligand_content = ligand_data.get("content", "")
        
        if ligand_format == "smiles":
            # Convert SMILES to 3D structure
            mol2_file = output_dir / f"{ligand_name}.mol2"
            
            cmd = [
                self.obabel_executable,
                "-:", ligand_content,
                "-O", str(mol2_file),
                "--gen3d", "best",
                "-p", "7.4",
                "--canonical"
            ]
            
            logs.append(f"Converting SMILES to MOL2: {' '.join(cmd)}")
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT
            )
            
            stdout, _ = await process.communicate()
            logs.append(f"SMILES conversion output: {stdout.decode()}")
            
            if process.returncode != 0:
                raise RuntimeError(f"Failed to convert SMILES for {ligand_name}")
            
            input_file = mol2_file
        
        elif ligand_format == "sdf":
            # Save SDF content
            sdf_file = output_dir / f"{ligand_name}.sdf"
            with open(sdf_file, 'w') as f:
                f.write(ligand_content)
            input_file = sdf_file
        
        else:
            raise ValueError(f"Unsupported ligand format: {ligand_format}")
        
        # Convert to PDBQT using MGLtools
        ligand_pdbqt = output_dir / f"{ligand_name}.pdbqt"
        
        cmd = [
            "python2", self.prepare_ligand_script,
            "-l", str(input_file),
            "-o", str(ligand_pdbqt),
            "-U", "nphs_lps",
            "-v"
        ]
        
        logs.append(f"Preparing ligand {ligand_name}: {' '.join(cmd)}")
        
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT
        )
        
        stdout, _ = await process.communicate()
        logs.append(f"Ligand preparation output: {stdout.decode()}")
        
        if process.returncode != 0 or not ligand_pdbqt.exists():
            raise RuntimeError(f"Failed to prepare ligand {ligand_name}")
        
        return str(ligand_pdbqt)
    
    def _define_binding_site(self, pdb_file: str, settings: Dict[str, Any]) -> Dict[str, float]:
        """Define binding site for docking"""
        
        # This is a simplified version - in practice, you'd want more sophisticated
        # binding site detection or allow user to specify coordinates
        
        if "binding_site" in settings:
            return settings["binding_site"]
        
        # Default: center on the protein
        coords = []
        with open(pdb_file, 'r') as f:
            for line in f:
                if line.startswith('ATOM') and line[12:16].strip() == 'CA':
                    x = float(line[30:38])
                    y = float(line[38:46])
                    z = float(line[46:54])
                    coords.append((x, y, z))
        
        if not coords:
            raise ValueError("No CA atoms found in structure")
        
        # Calculate center
        center_x = sum(coord[0] for coord in coords) / len(coords)
        center_y = sum(coord[1] for coord in coords) / len(coords)
        center_z = sum(coord[2] for coord in coords) / len(coords)
        
        return {
            "center_x": center_x,
            "center_y": center_y,
            "center_z": center_z,
            "size_x": 20,
            "size_y": 20,
            "size_z": 20
        }
    
    def _create_config_file(self, config_file: Path, receptor: str, ligand: str, 
                           binding_site: Dict[str, float], settings: Dict[str, Any]):
        """Create Vina configuration file"""
        
        exhaustiveness = settings.get("exhaustiveness", 8)
        num_modes = settings.get("num_modes", 9)
        energy_range = settings.get("energy_range", 3)
        
        config_content = f"""# AutoDock Vina configuration file
        receptor = {receptor}
        ligand = {ligand}

        center_x = {binding_site['center_x']:.3f}
        center_y = {binding_site['center_y']:.3f}
        center_z = {binding_site['center_z']:.3f}

        size_x = {binding_site['size_x']}
        size_y = {binding_site['size_y']}
        size_z = {binding_site['size_z']}

        exhaustiveness = {exhaustiveness}
        num_modes = {num_modes}
        energy_range = {energy_range}
        """
        
        with open(config_file, 'w') as f:
            f.write(config_content)
    
    def _parse_docking_results(self, output_file: Path, log_file: Path, 
                              logs: List[str]) -> Dict[str, Any]:
        """Parse AutoDock Vina results"""
        
        results = {
            "poses": [],
            "best_affinity": None,
            "num_poses": 0
        }
        
        # Parse log file for binding affinities
        if log_file.exists():
            with open(log_file, 'r') as f:
                log_content = f.read()
                logs.append(f"Vina log content: {log_content}")
                
                # Extract binding affinities
                lines = log_content.split('\n')
                in_results = False
                
                for line in lines:
                    if 'mode |   affinity | dist from best mode' in line:
                        in_results = True
                        continue
                    
                    if in_results and line.strip():
                        parts = line.split('|')
                        if len(parts) >= 3:
                            try:
                                mode = int(parts[0].strip())
                                affinity = float(parts[1].strip())
                                results["poses"].append({
                                    "mode": mode,
                                    "affinity": affinity
                                })
                                
                                if results["best_affinity"] is None or affinity < results["best_affinity"]:
                                    results["best_affinity"] = affinity
                            except (ValueError, IndexError):
                                continue
                    elif in_results and not line.strip():
                        break
        
        results["num_poses"] = len(results["poses"])
        
        # Add output file path
        if output_file.exists():
            results["output_file"] = str(output_file)
        
        return results
    
    def _get_default_ligands(self) -> Dict[str, Dict[str, str]]:
        """Get default ligands for testing"""
        return {
            "caffeine": {
                "format": "smiles",
                "content": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"
            },
            "aspirin": {
                "format": "smiles", 
                "content": "CC(=O)OC1=CC=CC=C1C(=O)O"
            },
            "ibuprofen": {
                "format": "smiles",
                "content": "CC(C)CC1=CC=C(C=C1)C(C)C(=O)O"
            }
        }
    
    def validate_input(self, input_data: ModuleInput) -> bool:
        """Validate AutoDock input"""
        # AutoDock needs structure input from previous steps
        if input_data.previous_results:
            return ("alphafold2" in input_data.previous_results or 
                   "rfdiffusion" in input_data.previous_results)
        return False
    
    def get_required_files(self) -> List[str]:
        """Get required input files"""
        return ["receptor.pdb", "ligands.sdf"]
    
    def get_output_files(self) -> List[str]:
        """Get output files produced"""
        return ["docking_results.pdbqt", "binding_affinities.json"]
    
    def _collect_output_files(self, output_dir: Path) -> Dict[str, Path]:
        """Collect output files"""
        files = {}
        
        # Docking result files
        for pdbqt_file in output_dir.glob("output_*.pdbqt"):
            files[f"docking_{pdbqt_file.stem}"] = pdbqt_file
        
        # Log files
        for log_file in output_dir.glob("log_*.txt"):
            files[f"log_{log_file.stem}"] = log_file
        
        # Configuration files
        for config_file in output_dir.glob("config_*.txt"):
            files[f"config_{config_file.stem}"] = config_file
        
        return files