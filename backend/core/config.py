from pydantic_settings import BaseSettings
from typing import List, Optional
import os

class Settings(BaseSettings):
    """Application settings"""
    
    # Basic settings
    APP_NAME: str = "Protein Structure Modeling Suite"
    VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Server settings
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 4
    
    # Database
    DATABASE_URL: str = "postgresql://postgres:password@localhost:5432/protein_modeling"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    ALGORITHM: str = "HS256"
    
    # CORS
    ALLOWED_ORIGINS: List[str] = ["http://localhost:8501", "http://localhost:3000"]
    
    # Cloud Storage
    GCP_PROJECT_ID: Optional[str] = None
    GCP_BUCKET_NAME: Optional[str] = None
    
    # Module paths
    ALPHAFOLD2_PATH: str = "/opt/alphafold2"
    RFDIFFUSION_PATH: str = "/opt/RFdiffusion"
    DSSP_EXECUTABLE: str = "mkdssp"
    VINA_EXECUTABLE: str = "vina"
    
    # Job queue settings
    MAX_CONCURRENT_JOBS: int = 5
    JOB_TIMEOUT: int = 3600  # 1 hour
    CLEANUP_INTERVAL: int = 86400  # 24 hours
    
    # File storage
    UPLOAD_DIR: str = "./data/uploads"
    RESULTS_DIR: str = "./data/results"
    TEMP_DIR: str = "./data/temp"
    
    class Config:
        env_file = ".env"

settings = Settings()
