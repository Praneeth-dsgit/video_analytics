param(
  [int]$Port = 8000
)

Write-Host "Starting FastAPI server on port $Port..."
python -m uvicorn app.main:app --host 0.0.0.0 --port $Port --reload

