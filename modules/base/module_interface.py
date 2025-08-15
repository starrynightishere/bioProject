from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from pathlib import Path
import logging

@dataclass
class ModuleInput:
    """Input data structure for modules"""
    sequence: str
    sequence_id: str
    previous_results: Optional[Dict[str, Any]] = None
    settings: Optional[Dict[str, Any]] = None
    input_files: Optional[Dict[str, Path]] = None

@dataclass
class ModuleOutput:
    """Output data structure for modules"""
    sequence_id: str
    module_name: str
    status: str
    results: Dict[str, Any]
    output_files: Dict[str, Path]
    logs: List[str]
    execution_time: float
    error: Optional[str] = None

class BaseModule(ABC):
    """Base class for all protein analysis modules"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(self.__class__.__name__)
        self.name = self.__class__.__name__.lower().replace("module", "")
    
    @abstractmethod
    async def run(self, input_data: ModuleInput) -> ModuleOutput:
        """Execute the module with given input"""
        pass
    
    @abstractmethod
    def validate_input(self, input_data: ModuleInput) -> bool:
        """Validate input data"""
        pass
    
    @abstractmethod
    def get_required_files(self) -> List[str]:
        """Get list of required input files"""
        pass
    
    @abstractmethod
    def get_output_files(self) -> List[str]:
        """Get list of output files produced"""
        pass
    
    def setup_environment(self) -> bool:
        """Setup module environment (download models, etc.)"""
        return True
    
    def cleanup(self, temp_dir: Path) -> None:
        """Cleanup temporary files"""
        try:
            if temp_dir.exists():
                import shutil
                shutil.rmtree(temp_dir)
        except Exception as e:
            self.logger.warning(f"Failed to cleanup {temp_dir}: {e}")