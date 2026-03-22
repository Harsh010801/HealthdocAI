# DEPLOYMENT GUIDE

## Health Document Classification API & Frontend

Complete deployment guide for the FastAPI backend and web frontend.

---

## 📁 PROJECT STRUCTURE

```
harsh/
├── backend/
│   ├── app.py                      # FastAPI application
│   ├── inference.py                # Simplified model inference
│   ├── evaluate_model.py           # Model evaluation script
│   ├── train_classifier.py         # Model training script
│   ├── generate_training_data.py   # Dataset generation
│   ├── pdf_parser.py              # PDF text extraction
│   ├── text_processor.py          # Text processing utilities
│   ├── config.py                  # Configuration settings
│   ├── models/
│   │   ├── model_best.pt           # Trained model weights (255MB)
│   │   ├── model_final.pt          # Final model
│   │   ├── metadata.json           # Training metadata
│   │   └── evaluation_report.json  # Evaluation metrics
│   └── data/
│       ├── training_dataset.jsonl  # Training data (4,258 samples)
│       └── raw_reports/official/   # Source PDFs (58 files)
├── frontend/
│   ├── index.html                  # Web interface
│   ├── styles.css                  # Styling
│   └── app.js                      # Frontend JavaScript
├── requirements.txt                # Python dependencies
└── MODEL_EVALUATION_SUMMARY.md     # Evaluation report

```

---

## 🚀 QUICK START

### 1. Install Dependencies

```bash
# Navigate to project directory
cd d:/webDev/more-projects/college/harsh

# Install Python packages
pip install -r requirements.txt
```

### 2. Start the API Server

```bash
# Navigate to backend directory
cd backend

# Start server (with auto-reload for development)
python app.py

# Server will start on: http://localhost:8000
```

### 3. Access the Application

- **Web Interface**: http://localhost:8000/app/index.html
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

---

## 🔧 API ENDPOINTS

### Base URL: `http://localhost:8000`

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | API information |
| `/health` | GET | Health check |
| `/api/model-info` | GET | Model metadata |
| `/api/classify` | POST | Classify text |
| `/api/classify-batch` | POST | Batch text classification |
| `/api/upload` | POST | Upload & classify file |
| `/api/upload-batch` | POST | Upload & classify multiple files |
| `/docs` | GET | Interactive API documentation |

---

## 📝 API USAGE EXAMPLES

### 1. Classify Text

**Request:**
```bash
curl -X POST "http://localhost:8000/api/classify" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "National Vector Borne Disease Control Programme (NVBDCP) focuses on malaria, dengue, and chikungunya prevention using IRS and LLIN."
  }'
```

**Response:**
```json
{
  "success": true,
  "data": {
    "predicted_label": "Vector_Borne_Disease",
    "confidence": 0.9982,
    "confidence_percentage": "99.82%",
    "all_scores": [
      {"label": "Vector_Borne_Disease", "confidence": 0.9982, "percentage": "99.82%"},
      {"label": "Mixed", "confidence": 0.0010, "percentage": "0.10%"},
      ...
    ],
    "text_preview": "National Vector Borne Disease...",
    "text_length": 142,
    "inference_time_ms": 12.5,
    "device": "cuda",
    "model": "distilbert-base-uncased"
  }
}
```

### 2. Upload File

**Request:**
```bash
curl -X POST "http://localhost:8000/api/upload" \
  -F "file=@document.pdf"
```

**Response:**
```json
{
  "success": true,
  "data": {
    "classification": {
      "predicted_label": "Vector_Borne_Disease",
      "confidence": 0.9982,
      ...
    },
    "file_info": {
      "filename": "document.pdf",
      "file_type": ".pdf",
      "file_size_bytes": 52480,
      "file_size_kb": 51.25,
      "extracted_text_length": 3420
    }
  }
}
```

### 3. Batch Classification

**Request:**
```bash
curl -X POST "http://localhost:8000/api/classify-batch" \
  -H "Content-Type: application/json" \
  -d '{
    "texts": [
      "Text about malaria control...",
      "Text about immunization programs...",
      "Text about mental health services..."
    ],
    "batch_size": 16
  }'
```

---

## 🌐 FRONTEND FEATURES

### 1. Text Classification Tab
- ✅ Paste text directly
- ✅ Real-time character counter
- ✅ Example text loader
- ✅ Confidence visualization
- ✅ All category scores display

### 2. File Upload Tab
- ✅ Drag-and-drop support
- ✅ PDF and TXT file support
-  ✅ File preview with metadata
- ✅ Classification results with file info

### 3. Batch Processing Tab
- ✅ Multiple file upload (max 20)
- ✅ Progress tracking
- ✅ Individual results for each file
- ✅ Error reporting

### 4. Model Info Tab
- ✅ Model architecture details
- ✅ Training metrics display
- ✅ Supported categories list
- ✅ Real-time model status

---

## 📊 MODEL SPECIFICATIONS

| Attribute | Value |
|-----------|-------|
| **Architecture** | DistilBERT-base-uncased |
| **Parameters** | 66.9 million |
| **Model Size** | 255.46 MB |
| **Accuracy** | 99.65% |
| **F1 Score** | 99.65% |
| **Inference Speed** | 1,362 samples/second (GPU) |
| **Device** | CUDA (GPU) / CPU fallback |
| **Max Sequence Length** | 512 tokens |

### Supported Categories
1. **TB_Control** - Tuberculosis control programs
2. **Immunization** - Vaccination programs
3. **Mental_Health** - Mental health services
4. **Vector_Borne_Disease** - Malaria, dengue, filariasis
5. **Mixed** - Multi-program documents

---

## 🔐 PRODUCTION DEPLOYMENT

### Environment Variables

Create a `.env` file:

```bash
# Server Configuration
HOST=0.0.0.0
PORT=8000
WORKERS=4

# Model Configuration
MODEL_PATH=backend/models/model_best.pt
DEVICE=cuda  # or "cpu"
MAX_SEQ_LEN=512

# File Upload
MAX_FILE_SIZE_MB=10
MAX_BATCH_SIZE=20

# CORS (update for production)
ALLOWED_ORIGINS=https://yourdomain.com
```

### Using Gunicorn (Production Server)

```bash
# Install gunicorn
pip install gunicorn

# Run with multiple workers
cd backend
gunicorn app:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --timeout 300 \
  --access-logfile - \
  --error-logfile -
```

### Using Docker

Create `Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY backend/ ./backend/
COPY frontend/ ./frontend/

# Expose port
EXPOSE 8000

# Run application
CMD ["python", "backend/app.py"]
```

Build and run:

```bash
# Build image
docker build -t health-classifier .

# Run container
docker run -p 8000:8000 \
  --gpus all \  # If using GPU
  health-classifier
```

### Using Docker Compose

Create `docker-compose.yml`:

```yaml
version: '3.8'

services:
  api:
    build: .
    ports:
      - "8000:8000"
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
    volumes:
      - ./backend/models:/app/backend/models
      - ./backend/data:/app/backend/data
    environment:
      - DEVICE=cuda
      - PORT=8000
    restart: unless-stopped
```

Run:

```bash
docker-compose up -d
```

---

## 🔍 TESTING

### Test API Endpoints

```bash
# Health check
curl http://localhost:8000/health

# Model info
curl http://localhost:8000/api/model-info

# Classify text
curl -X POST http://localhost:8000/api/classify \
  -H "Content-Type: application/json" \
  -d '{"text":"National Vector Borne Disease Control Programme..."}'
```

### Test Frontend

1. Open browser: http://localhost:8000/app/index.html
2. Test text classification with example
3. Test file upload with sample PDF
4. Check model info tab

###Use Interactive API Docs

- Open: http://localhost:8000/docs
- Try all endpoints with built-in interface
- View request/response schemas

---

## 🐛 TROUBLESHOOTING

### Model Not Loading

**Issue**: "Model not found" error

**Solution**:
```bash
# Verify model file exists
ls -lh backend/models/model_best.pt

# Check file permissions
chmod 644 backend/models/model_best.pt
```

### CUDA Out of Memory

**Issue**: GPU memory error

**Solution**:
```python
# In app.py, force CPU mode
DEVICE = "cpu"  # Change from "cuda"

# Or reduce batch size in inference.py
```

### PDF Upload Fails

**Issue**: "Could not extract text from PDF"

**Solution**:
- PDF might be scanned/image-based
- Install Tesseract OCR for scanned PDFs
- Use PDF with extractable text

### CORS Errors

**Issue**: Frontend can't connect to API

**Solution**:
```python
# In app.py, update CORS origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Add your frontend URL
    ...
)
```

---

## 📈 MONITORING

### Health Endpoint

```bash
# Check if API is running
curl http://localhost:8000/health

# Example response:
{
  "status": "healthy",
  "model_loaded": true,
  "timestamp": 1710123456.789
}
```

### Logs

```bash
# View server logs
tail -f /var/log/classifier/access.log
tail -f /var/log/classifier/error.log
```

### Performance Metrics

```python
# Add to app.py for monitoring
from fastapi.middleware.cors import CORSMiddleware
import time

@app.middleware("http")
async def log_requests(request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = time.time() - start
    print(f"{request.method} {request.url.path} - {duration:.3f}s")
    return response
```

---

## 🔄 UPDATES & MAINTENANCE

### Update Model

```bash
# Stop server
# Replace model file
cp new_model.pt backend/models/model_best.pt

# Restart server
python backend/app.py
```

### Retrain Model

```bash
# Generate new dataset
cd backend
python generate_training_data.py

# Train model
python train_classifier.py --epochs 3 --batch-size 16

# Evaluate
python evaluate_model.py

# Model will be saved to backend/models/model_best.pt
```

### Backup Data

```bash
# Backup models
tar -czf models_backup_$(date +%Y%m%d).tar.gz backend/models/

# Backup data
tar -czf data_backup_$(date +%Y%m%d).tar.gz backend/data/
```

---

## 📞 SUPPORT

### Common Commands

```bash
# Start server (development)
python backend/app.py

# Start server (production)
gunicorn backend.app:app --workers 4 --worker-class uvicorn.workers.UvicornWorker

# Run tests
pytest backend/tests/

# Check dependencies
pip list | grep -E "fastapi|torch|transformers"

# Update dependencies
pip install -r requirements.txt --upgrade
```

### Useful URLs

- **API Docs**: http://localhost:8000/docs
- **Redoc**: http://localhost:8000/redoc
- **Health**: http://localhost:8000/health
- **Frontend**: http://localhost:8000/app/index.html

---

## ✅ DEPLOYMENT CHECKLIST

- [ ] Install all dependencies from requirements.txt
- [ ] Verify model file exists (backend/models/model_best.pt)
- [ ] Test health endpoint (/health)
- [ ] Test classification endpoint (/api/classify)
- [ ] Test file upload endpoint (/api/upload)
- [ ] Access frontend interface (/app/index.html)
- [ ] Check API documentation (/docs)
- [ ] Configure CORS for production domain
- [ ] Set up SSL/TLS certificates (for HTTPS)
- [ ] Configure firewall rules
- [ ] Set up monitoring and logging
- [ ] Create backup strategy
- [ ] Test with production data
- [ ] Load test for expected traffic
- [ ] Document deployment procedures
- [ ] Train team on API usage

---

**Deployment Status**: ✅ **READY FOR PRODUCTION**

**Next Steps**: Navigate to http://localhost:8000/app/index.html to start using the application!
