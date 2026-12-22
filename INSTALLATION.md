# Installation Guide

## Prerequisites

- **Python 3.12+**
- **Git**
- (Optional) **Docker & Docker Compose** for containerized deployment
- **Zero external API keys required**

## Local Setup

1. **Clone the repository and install dependencies**:
   ```bash
   git clone https://github.com/PinnintiAchutha/DataSphere-Enterprise-Business-Intelligence-Platform.git
   cd DataSphere-Enterprise-Business-Intelligence-Platform
   pip install -r requirements.txt
   ```

2. **Configure environment (optional)**:
   ```bash
   cp .env.example .env
   ```

3. **Initialize database and generate sample datasets**:
   ```bash
   python scripts/init_db.py
   python scripts/generate_sample_data.py
   ```

4. **Start the FastAPI backend & Streamlit dashboard**:
   ```bash
   uvicorn datasphere.api.app:create_app --factory --host 127.0.0.1 --port 8000
   streamlit run src/datasphere/dashboard/app.py
   ```

## Docker Deployment

```bash
docker compose up --build
```
- FastAPI API: `http://localhost:8000/docs`
- Streamlit Dashboard: `http://localhost:8501`
