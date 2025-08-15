# Protein Structure Modeling Suite

A comprehensive cloud-based protein modeling application that integrates AlphaFold2, RFdiffusion, DSSP, and AutoDock Vina for end-to-end protein structure prediction and analysis.

## Features

- 🧬 **AlphaFold2 Integration**: Protein structure prediction from amino acid sequences
- 🔧 **RFdiffusion Support**: Protein design and binder prediction with antibody pools
- 📊 **DSSP Analysis**: Secondary structure assignment and accessibility analysis
- ⚗️ **AutoDock Vina**: Molecular docking simulation and binding affinity prediction
- 🌐 **Web Interface**: User-friendly Streamlit frontend with real-time updates
- 🔄 **Pipeline Processing**: End-to-end or step-by-step execution modes
- 📈 **Result Visualization**: Interactive plots and 3D structure viewing
- ☁️ **Cloud Ready**: Designed for Google Cloud Platform deployment

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.9+
- Git

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd protein-modeling-app
```

2. **Set up environment variables**
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Build and start services**
```bash
docker-compose up --build
```

4. **Access the application**
- Frontend: http://localhost:8501
- API Documentation: http://localhost:8000/docs

### Manual Setup (Development)

1. **Install dependencies**
```bash
pip install -r requirements.txt
```

2. **Set up environment**
```bash
bash scripts/setup_environment.sh
```

3. **Download models**
```bash
python scripts/download_models.py
```

4. **Initialize database**
```bash
python scripts/database_init.py
```

5. **Start services**
```bash
# Terminal 1 - Backend
cd backend && python main.py

# Terminal 2 - Frontend  
cd frontend && streamlit run app.py

# Terminal 3 - Workers
python -m workers.job_worker
```

## Usage

### Basic Workflow

1. **Input**: Enter protein sequences via:
   - Direct paste (FASTA or raw sequences)
   - File upload (.fasta, .fa, .txt)
   - UniProt IDs

2. **Configure**: Adjust module settings:
   - AlphaFold2: Model type, recycling, relaxation
   - RFdiffusion: Design count, timesteps, antibody pools
   - DSSP: Accessibility calculation method
   - AutoDock: Exhaustiveness, binding site, ligands

3. **Execute**: Choose execution mode:
   - **Run All Steps**: Complete pipeline processing
   - **Run Next Step**: Execute next module in sequence
   - **Single Module**: Run specific analysis only

4. **Monitor**: Track progress in real-time
   - Job status updates every 3 seconds
   - Progress bars and log output
   - Queue position and estimated time

5. **Results**: View and download:
   - Interactive results table
   - 3D structure visualization
   - Secondary structure plots
   - Binding affinity charts
   - CSV export of all data

### Input Formats

**FASTA Format:**
```
>sequence_1
MKLLILTCLVAVALARPKHPIKHQGLPQEVLNENLLRFFVAPFPEVFGKEKVNEL
>sequence_2  
MKALIVLGLVLLSVTVQGKVFERCELARTLKRLGMDGYRGISLANWMCLAKWESG
```

**Raw Sequences:**
```
MKLLILTCLVAVALARPKHPIKHQGLPQEVLNENLLRFFVAPFPEVFGKEKVNEL
MKALIVLGLVLLSVTVQGKVFERCELARTLKRLGMDGYRGISLANWMCLAKWESG
```

**UniProt IDs:**
```
P12345
Q67890
O13579
```

### Batch Processing

For large-scale analysis:

1. Upload file with multiple sequences
2. Configure settings for all sequences
3. Click "Run All Steps" 
4. Leave job running (supports background processing)
5. Return later to view completed results

## Architecture

### Components

- **Frontend**: Streamlit web application
- **Backend**: FastAPI REST API
- **Database**: PostgreSQL for results storage
- **Queue**: Redis for job management  
- **Workers**: Background processing with Celery
- **Storage**: Google Cloud Storage for files

### Modules

- **AlphaFold2**: Structure prediction using ColabFold
- **RFdiffusion**: Protein design with antibody binder prediction
- **DSSP**: Secondary structure and accessibility analysis
- **AutoDock**: Molecular docking with multiple ligands

## Configuration

### Module Settings

Each module can be configured independently:

```yaml
# configs/production.yaml
modules:
  alphafold2:
    model_type: "auto"
    num_recycles: 3
    relax_max_iterations: 200
    
  rfdiffusion:
    num_designs: 10
    timesteps: 100
    use_antibody_pools: true
    
  dssp:
    acc_array: "Miller"
    
  autodock:
    exhaustiveness: 8
    num_modes: 9
    energy_range: 3
```

### Environment Variables

Key environment variables in `.env`:

```bash
# Database
DATABASE_URL=postgresql://user:pass@host:port/db

# Cloud Storage
GCP_PROJECT_ID=your-project
GCP_BUCKET_NAME=your-bucket

# Security
SECRET_KEY=your-secret-key
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Job Processing
MAX_CONCURRENT_JOBS=10
JOB_TIMEOUT=7200
```

## API Reference

### Authentication

All API endpoints require authentication via JWT token:

```bash
# Login
curl -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username": "user", "password": "pass"}'

# Use token in requests
curl -X GET "http://localhost:8000/jobs" \
  -H "Authorization: Bearer <token>"
```

### Key Endpoints

- `POST /auth/register` - Register new user
- `POST /auth/login` - User authentication
- `POST /jobs/submit` - Submit analysis job
- `GET /jobs/{job_id}/status` - Check job status
- `GET /results/{job_id}` - Get job results
- `GET /results/{job_id}/download` - Download result files

### Job Submission

```json
{
  "sequences": [
    "MKLLILTCLVAVALARPKHPIKHQGLPQEVL...",
    "MKALIVLGLVLLSVTVQGKVFERCELA..."
  ],
  "mode": "all",
  "settings": {
    "alphafold2": {
      "model_type": "auto",
      "num_recycles": 3
    },
    "rfdiffusion": {
      "num_designs": 10,
      "use_antibody_pools": true
    }
  }
}
```

## Deployment

### Google Cloud Platform

1. **Set up GCP resources**
```bash
# Create project
gcloud projects create protein-modeling-app

# Enable APIs
gcloud services enable compute.googleapis.com
gcloud services enable container.googleapis.com
gcloud services enable storage-api.googleapis.com
```

2. **Deploy with Terraform**
```bash
cd cloud/deployment/terraform
terraform init
terraform plan -var="project_id=your-project"
terraform apply
```

3. **Deploy application**
```bash
# Build and push images
docker build -t gcr.io/your-project/protein-app:latest .
docker push gcr.io/your-project/protein-app:latest

# Deploy to Kubernetes
kubectl apply -f cloud/deployment/kubernetes/
```

### Manual Cloud Setup

1. **Create Compute Instance**
   - Machine type: n1-standard-4 or higher
   - GPU: NVIDIA T4 or V100 for AlphaFold2/RFdiffusion
   - Disk: 100GB+ SSD
   - OS: Ubuntu 20.04 LTS

2. **Install Dependencies**
```bash
# Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# NVIDIA Docker (for GPU support)
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | sudo tee /etc/apt/sources.list.d/nvidia-docker.list

sudo apt-get update && sudo apt-get install -y nvidia-docker2
sudo systemctl restart docker
```

3. **Deploy Application**
```bash
git clone <repo-url>
cd protein-modeling-app
cp .env.example .env
# Configure .env for production
docker-compose -f docker-compose.prod.yml up -d
```

## Development

### Adding New Modules

1. **Create module structure**
```bash
mkdir modules/new_module
touch modules/new_module/{__init__.py,runner.py,config.py,utils.py,parser.py}
```

2. **Implement module interface**
```python
# modules/new_module/runner.py
from modules.base.module_interface import BaseModule, ModuleInput, ModuleOutput

class NewModule(BaseModule):
    async def run(self, input_data: ModuleInput) -> ModuleOutput:
        # Implementation here
        pass
        
    def validate_input(self, input_data: ModuleInput) -> bool:
        # Validation logic
        pass
```

3. **Register module**
```python
# workers/job_worker.py
from modules.new_module.runner import NewModule

class JobProcessor:
    def __init__(self):
        self.modules = {
            # ... existing modules
            ModuleType.NEW_MODULE: NewModule({})
        }
```

### Testing

```bash
# Unit tests
pytest tests/unit/

# Integration tests  
pytest tests/integration/

# Test specific module
pytest tests/unit/test_modules/test_alphafold2.py

# Run with coverage
pytest --cov=. tests/
```

### Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Make changes and add tests
4. Commit changes (`git commit -m 'Add amazing feature'`)
5. Push to branch (`git push origin feature/amazing-feature`)
6. Open Pull Request

## Troubleshooting

### Common Issues

**1. Memory errors during AlphaFold2 prediction**
```bash
# Reduce sequence length or use smaller model
# Increase Docker memory limit
docker run --memory=16g --memory-swap=32g ...
```

**2. RFdiffusion conda environment issues**
```bash
# Recreate environment
conda remove -n SE3nv --all
conda create -n SE3nv python=3.8
conda activate SE3nv
cd RFdiffusion && pip install -e .
```

**3. DSSP executable not found**
```bash
# Ubuntu/Debian
sudo apt-get install dssp

# Or compile from source
wget https://github.com/cmbi/dssp/archive/refs/tags/4.0.4.tar.gz
tar -xzf 4.0.4.tar.gz && cd dssp-4.0.4
cmake -S . -B build && cmake --build build
sudo cmake --install build
```

**4. AutoDock Vina preparation failures**
```bash
# Install MGLTools
conda install -c bioconda mgltools

# Check prepare scripts are accessible
which prepare_receptor4.py
which prepare_ligand4.py
```

**5. Database connection issues**
```bash
# Check PostgreSQL status
docker-compose logs postgres

# Reset database
docker-compose down -v
docker-compose up postgres
python scripts/database_init.py
```

### Logging and Debugging

**Enable debug mode**
```bash
export DEBUG=True
export LOG_LEVEL=DEBUG
```

**View logs**
```bash
# Application logs
docker-compose logs -f backend

# Worker logs  
docker-compose logs -f worker

# Database logs
docker-compose logs postgres
```

**Monitor job queue**
```bash
# Redis CLI
docker-compose exec redis redis-cli
> KEYS *
> LLEN job_queue
```

### Performance Optimization

**1. GPU Utilization**
- Use NVIDIA A100 or V100 for best performance
- Enable GPU monitoring: `nvidia-smi -l 1`
- Batch multiple sequences when possible

**2. Database Optimization**
- Use connection pooling
- Add database indexes for frequent queries
- Regular VACUUM and ANALYZE operations

**3. Storage Optimization**
- Use Google Cloud Storage for large files
- Enable compression for temporary files
- Regular cleanup of old results

## Security

### Authentication & Authorization
- JWT token-based authentication
- Role-based access control (future)
- API rate limiting

### Data Protection  
- Input validation and sanitization
- Secure file uploads with type checking
- Encrypted connections (HTTPS/TLS)

### Cloud Security
- Service account with minimal permissions
- VPC networks and firewall rules
- Regular security updates

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [AlphaFold2](https://github.com/deepmind/alphafold) by DeepMind
- [ColabFold](https://github.com/sokrypton/ColabFold) by Mirdita et al.
- [RFdiffusion](https://github.com/RosettaCommons/RFdiffusion) by Watson et al.
- [DSSP](https://github.com/cmbi/dssp) by CMBI
- [AutoDock Vina](https://github.com/ccsb-scripps/AutoDock-Vina) by Scripps Research
- [BioPython](https://biopython.org/) community

## Support

- 📧 Email: support@protein-modeling.com
- 💬 Issues: [GitHub Issues](https://github.com/your-org/protein-modeling-app/issues)
- 📖 Documentation: [Full Documentation](https://docs.protein-modeling.com)
- 🎥 Tutorials: [Video Tutorials](https://tutorials.protein-modeling.com)

---

**Note**: This application is for research purposes. Please ensure compliance with your institution's computational resource policies and ethical guidelines for protein design research.

## Changelog

### v1.0.0 (2024-01-XX)
- Initial release
- AlphaFold2 integration via ColabFold
- RFdiffusion protein design support
- DSSP secondary structure analysis
- AutoDock Vina molecular docking
- Streamlit web interface
- FastAPI backend with job queue
- Docker containerization
- GCP deployment support

### Future Versions
- v1.1.0: Advanced visualization with ChimeraX integration
- v1.2.0: ESMFold alternative to AlphaFold2
- v1.3.0: Protein-protein docking with HDOCK
- v1.4.0: Machine learning-based binding prediction
- v1.5.0: Multi-user collaboration features