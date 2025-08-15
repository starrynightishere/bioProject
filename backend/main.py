from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from contextlib import asynccontextmanager
import uvicorn
import logging
from typing import List, Optional

from api.auth import router as auth_router
from api.jobs import router as jobs_router
from api.results import router as results_router
from api.websocket import router as websocket_router
from core.config import settings
from core.database import engine, Base
from core.security import verify_token
from services.job_queue import JobQueue
from workers.job_worker import start_workers

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting Protein Modeling Application...")
    
    # Create database tables
    Base.metadata.create_all(bind=engine)
    
    # Initialize job queue
    job_queue = JobQueue()
    app.state.job_queue = job_queue
    
    # Start background workers
    start_workers()
    
    logger.info("Application started successfully!")
    
    yield
    
    # Shutdown
    logger.info("Shutting down application...")

# Create FastAPI app
app = FastAPI(
    title="Protein Structure Modeling API",
    description="API for protein structure prediction and analysis",
    version="1.0.0",
    lifespan=lifespan
)

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Get current authenticated user"""
    token = credentials.credentials
    user_id = verify_token(token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid authentication")
    return user_id

# Include routers
app.include_router(auth_router, prefix="/auth", tags=["authentication"])
app.include_router(jobs_router, prefix="/jobs", tags=["jobs"])
app.include_router(results_router, prefix="/results", tags=["results"])
app.include_router(websocket_router, prefix="/ws", tags=["websocket"])

@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "Protein Structure Modeling API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        workers=1 if settings.DEBUG else settings.WORKERS
    )

# =============================================================================
# shared/constants.py - Application Constants
# =============================================================================

from enum import Enum

class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running" 
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class ModuleType(str, Enum):
    ALPHAFOLD2 = "alphafold2"
    RFDIFFUSION = "rfdiffusion"
    DSSP = "dssp"
    AUTODOCK = "autodock"

class PipelineMode(str, Enum):
    ALL = "all"
    NEXT = "next"
    SINGLE = "single"

# File extensions
SUPPORTED_SEQUENCE_FORMATS = [".fasta", ".fa", ".txt"]
OUTPUT_FORMATS = {
    "csv": "text/csv",
    "json": "application/json",
    "pdb": "chemical/x-pdb",
    "pdbqt": "chemical/x-pdbqt"
}

# Validation constants
MAX_SEQUENCE_LENGTH = 2000
MIN_SEQUENCE_LENGTH = 10
MAX_SEQUENCES_PER_JOB = 1000
MAX_LOG_ENTRIES = 1000

# Default settings
DEFAULT_SETTINGS = {
    "alphafold2": {
        "model_type": "auto",
        "num_recycles": 3,
        "relax_max_iterations": 200
    },
    "rfdiffusion": {
        "num_designs": 10,
        "timesteps": 100,
        "use_antibody_pools": True
    },
    "dssp": {
        "acc_array": "Miller"
    },
    "autodock": {
        "exhaustiveness": 8,
        "num_modes": 9,
        "energy_range": 3
    }
}

# API endpoints
API_ENDPOINTS = {
    "uniprot": "https://www.uniprot.org/uniprot/{}.fasta",
    "pdb": "https://files.rcsb.org/download/{}.pdb"
}
