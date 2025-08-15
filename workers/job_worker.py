import asyncio
import json
import logging
from typing import Dict, Any, List
from pathlib import Path
import tempfile
import shutil

from modules.alphafold2.runner import AlphaFold2Module
from modules.rfdiffusion.runner import RFdiffusionModule  
from modules.dssp.runner import DSSPModule
from modules.autodock.runner import AutoDockModule
from modules.base.module_interface import ModuleInput, ModuleOutput
from shared.constants import JobStatus, ModuleType
from backend.core.config import settings

logger = logging.getLogger(__name__)

class JobProcessor:
    """Process protein modeling jobs"""
    
    def __init__(self):
        self.modules = {
            ModuleType.ALPHAFOLD2: AlphaFold2Module({}),
            ModuleType.RFDIFFUSION: RFdiffusionModule({}),
            ModuleType.DSSP: DSSPModule({}),
            ModuleType.AUTODOCK: AutoDockModule({})
        }
    
    async def process_job(self, job_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process a complete job"""
        
        job_id = job_data["job_id"]
        sequences = job_data["sequences"]
        mode = job_data.get("mode", "all")
        user_settings = job_data.get("settings", {})
        
        logger.info(f"Processing job {job_id} with {len(sequences)} sequences")
        
        results = {}
        
        try:
            for i, sequence in enumerate(sequences):
                sequence_id = f"seq_{job_id}_{i}"
                logger.info(f"Processing sequence {sequence_id}")
                
                sequence_results = await self._process_sequence(
                    sequence, sequence_id, mode, user_settings
                )
                
                results[sequence_id] = sequence_results
                
                # Update job progress
                progress = ((i + 1) / len(sequences)) * 100
                await self._update_job_progress(job_id, progress, f"Processed {i+1}/{len(sequences)} sequences")
            
            await self._update_job_status(job_id, JobStatus.COMPLETED, results)
            logger.info(f"Job {job_id} completed successfully")
            
        except Exception as e:
            logger.error(f"Job {job_id} failed: {str(e)}")
            await self._update_job_status(job_id, JobStatus.FAILED, results, str(e))
        
        return results
    
    async def _process_sequence(self, sequence: str, sequence_id: str, 
                               mode: str, user_settings: Dict[str, Any]) -> Dict[str, Any]:
        """Process a single sequence through the pipeline"""
        
        results = {}
        previous_results = {}
        
        # Define pipeline order
        pipeline_order = [
            ModuleType.ALPHAFOLD2,
            ModuleType.RFDIFFUSION, 
            ModuleType.DSSP,
            ModuleType.AUTODOCK
        ]
        
        if mode == "next":
            # Only run the next step (would need more logic to determine which)
            pipeline_order = pipeline_order[:1]
        
        for module_type in pipeline_order:
            try:
                logger.info(f"Running {module_type} for sequence {sequence_id}")
                
                module = self.modules[module_type]
                module_settings = user_settings.get(module_type.value, {})
                
                module_input = ModuleInput(
                    sequence=sequence,
                    sequence_id=sequence_id,
                    previous_results=previous_results,
                    settings=module_settings
                )
                
                module_output = await module.run(module_input)
                
                if module_output.status == "completed":
                    results[module_type.value] = module_output.results
                    previous_results[module_type.value] = module_output.results
                    logger.info(f"Completed {module_type} for sequence {sequence_id}")
                else:
                    logger.error(f"Failed {module_type} for sequence {sequence_id}: {module_output.error}")
                    results[module_type.value] = {"error": module_output.error}
                    
                    if mode == "all":
                        # If running all steps and one fails, continue with next sequence
                        break
                
            except Exception as e:
                logger.error(f"Error running {module_type} for sequence {sequence_id}: {str(e)}")
                results[module_type.value] = {"error": str(e)}
                
                if mode == "all":
                    break
        
        return results
    
    async def _update_job_progress(self, job_id: str, progress: float, message: str):
        """Update job progress in database"""
        # This would update the database with current progress
        logger.info(f"Job {job_id} progress: {progress:.1f}% - {message}")
    
    async def _update_job_status(self, job_id: str, status: JobStatus, 
                                results: Dict[str, Any], error: str = None):
        """Update job status in database"""
        # This would update the database with final results
        logger.info(f"Job {job_id} status: {status}")

def start_workers():
    """Start background workers"""
    logger.info("Starting background workers...")
    # This would start the actual worker processes using Celery or similar
        