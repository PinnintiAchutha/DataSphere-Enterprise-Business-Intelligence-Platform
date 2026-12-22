# Start DataSphere Backend API and Streamlit Frontend locally (Zero API Keys)
$ErrorActionPreference = "Stop"

$env:PYTHONPATH = "$PWD\src"

Write-Host "Initializing DataSphere local database..." -ForegroundColor Cyan
python scripts/init_db.py

Write-Host "Starting FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Green
Start-Process python -ArgumentList "-m", "uvicorn", "datasphere.api.app:create_app", "--factory", "--host", "127.0.0.1", "--port", "8000"

Write-Host "Starting Streamlit Enterprise Dashboard on http://127.0.0.1:8501 ..." -ForegroundColor Green
python -m streamlit run src/datasphere/dashboard/app.py --server.port 8501
