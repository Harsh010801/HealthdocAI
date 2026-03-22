#!/usr/bin/env python3
"""
app.py - FastAPI application for Health Document Classification
Provides REST API endpoints for document classification and batch processing
"""

from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional
import time
from pathlib import Path
import io

# PDF text extraction
try:
    import PyPDF2
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False
    print("[WARNING] PyPDF2 not installed - PDF upload support disabled")

from inference import get_classifier

# Initialize FastAPI app
app = FastAPI(
    title="Health Document Classifier API",
    description="DistilBERT-based classifier for Indian public health program documents",
    version="1.0.0"
)

# Enable CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load classifier on startup
classifier = None

@app.on_event("startup")
async def startup_event():
    """Load model on application startup."""
    global classifier
    print("[INFO] Loading classifier...")
    try:
        classifier = get_classifier()
        print("[SUCCESS] Classifier loaded successfully!")
    except Exception as e:
        print(f"[ERROR] Failed to load classifier: {e}")
        raise


# ─────────────────────────────────────────────────────────────
#  Request/Response Models
# ─────────────────────────────────────────────────────────────

class ClassifyRequest(BaseModel):
    """Request model for text classification."""
    text: str
    min_length: Optional[int] = 10

class BatchClassifyRequest(BaseModel):
    """Request model for batch classification."""
    texts: List[str]
    batch_size: Optional[int] = 16


# ─────────────────────────────────────────────────────────────
#  API Endpoints
# ─────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    """Root endpoint - API information."""
    return {
        "name": "Health Document Classifier API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "health": "/health",
            "classify": "/api/classify",
            "classify_batch": "/api/classify-batch",
            "upload": "/api/upload",
            "model_info": "/api/model-info"
        },
        "documentation": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "model_loaded": classifier is not None,
        "timestamp": time.time()
    }


@app.get("/api/model-info")
async def get_model_info():
    """Get model information and metadata."""
    if classifier is None:
        raise HTTPException(status_code=503, detail="Classifier not loaded")

    try:
        info = classifier.get_model_info()
        return {
            "success": True,
            "data": info
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting model info: {str(e)}")


@app.post("/api/classify")
async def classify_text(request: ClassifyRequest):
    """
    Classify a single text document.

    Args:
        request: ClassifyRequest with text and optional min_length

    Returns:
        Classification result with predicted label and confidence scores
    """
    if classifier is None:
        raise HTTPException(status_code=503, detail="Classifier not loaded")

    # Validate input
    if not request.text or len(request.text.strip()) < request.min_length:
        raise HTTPException(
            status_code=400,
            detail=f"Text must be at least {request.min_length} characters long"
        )

    try:
        result = classifier.classify_text(request.text)
        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Classification error: {str(e)}")


@app.post("/api/classify-batch")
async def classify_batch(request: BatchClassifyRequest):
    """
    Classify multiple text documents in batch.

    Args:
        request: BatchClassifyRequest with list of texts and optional batch_size

    Returns:
        List of classification results
    """
    if classifier is None:
        raise HTTPException(status_code=503, detail="Classifier not loaded")

    # Validate input
    if not request.texts or len(request.texts) == 0:
        raise HTTPException(status_code=400, detail="Texts list cannot be empty")

    if len(request.texts) > 100:
        raise HTTPException(
            status_code=400,
            detail="Maximum 100 texts per batch. Use multiple requests for larger batches."
        )

    try:
        start_time = time.time()
        results = classifier.classify_batch(request.texts, batch_size=request.batch_size)
        total_time = time.time() - start_time

        return {
            "success": True,
            "data": {
                "results": results,
                "total_documents": len(results),
                "total_time_seconds": round(total_time, 3),
                "avg_time_per_doc_ms": round((total_time / len(results)) * 1000, 2)
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch classification error: {str(e)}")


@app.post("/api/upload")
async def upload_and_classify(
    file: UploadFile = File(...),
    extract_method: str = Form("auto")
):
    """
    Upload a document file and classify its content.

    Supports:
    - Plain text files (.txt)
    - PDF files (.pdf) - requires PyPDF2

    Args:
        file: Uploaded file
        extract_method: Text extraction method (auto, simple, full)

    Returns:
        Classification result with file metadata
    """
    if classifier is None:
        raise HTTPException(status_code=503, detail="Classifier not loaded")

    # Check file type
    filename = file.filename.lower()
    file_ext = Path(filename).suffix

    try:
        # Read file content
        content = await file.read()

        # Extract text based on file type
        if file_ext == ".txt":
            text = content.decode("utf-8")

        elif file_ext == ".pdf":
            if not PDF_SUPPORT:
                raise HTTPException(
                    status_code=400,
                    detail="PDF support not available. Install PyPDF2 to enable PDF uploads."
                )

            # Extract text from PDF
            pdf_file = io.BytesIO(content)
            pdf_reader = PyPDF2.PdfReader(pdf_file)

            text_parts = []
            for page in pdf_reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)

            text = "\n".join(text_parts)

            if not text or len(text.strip()) < 50:
                raise HTTPException(
                    status_code=400,
                    detail="Could not extract sufficient text from PDF. File may be scanned/image-based."
                )

        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {file_ext}. Supported types: .txt, .pdf"
            )

        # Classify extracted text
        result = classifier.classify_text(text)

        # Add file metadata
        file_info = {
            "filename": file.filename,
            "file_type": file_ext,
            "file_size_bytes": len(content),
            "file_size_kb": round(len(content) / 1024, 2),
            "extracted_text_length": len(text)
        }

        return {
            "success": True,
            "data": {
                "classification": result,
                "file_info": file_info
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File processing error: {str(e)}")


@app.post("/api/upload-batch")
async def upload_batch(files: List[UploadFile] = File(...)):
    """
    Upload and classify multiple documents.

    Args:
        files: List of uploaded files (max 20)

    Returns:
        Batch classification results with file metadata
    """
    if classifier is None:
        raise HTTPException(status_code=503, detail="Classifier not loaded")

    if len(files) > 20:
        raise HTTPException(
            status_code=400,
            detail="Maximum 20 files per batch upload"
        )

    results = []
    errors = []

    for idx, file in enumerate(files):
        try:
            # Process each file
            content = await file.read()
            filename = file.filename.lower()
            file_ext = Path(filename).suffix

            # Extract text
            if file_ext == ".txt":
                text = content.decode("utf-8")
            elif file_ext == ".pdf" and PDF_SUPPORT:
                pdf_file = io.BytesIO(content)
                pdf_reader = PyPDF2.PdfReader(pdf_file)
                text_parts = [page.extract_text() for page in pdf_reader.pages if page.extract_text()]
                text = "\n".join(text_parts)
            else:
                errors.append({
                    "file_index": idx,
                    "filename": file.filename,
                    "error": f"Unsupported file type: {file_ext}"
                })
                continue

            # Classify
            classification = classifier.classify_text(text)

            results.append({
                "file_index": idx,
                "filename": file.filename,
                "file_type": file_ext,
                "file_size_kb": round(len(content) / 1024, 2),
                "classification": classification
            })

        except Exception as e:
            errors.append({
                "file_index": idx,
                "filename": file.filename,
                "error": str(e)
            })

    return {
        "success": True,
        "data": {
            "results": results,
            "errors": errors,
            "total_files": len(files),
            "successful": len(results),
            "failed": len(errors)
        }
    }


# ─────────────────────────────────────────────────────────────
#  Serve static frontend files
# ─────────────────────────────────────────────────────────────

# Mount frontend directory if it exists
frontend_dir = Path(__file__).parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/app", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")


# ─────────────────────────────────────────────────────────────
#  Run server
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
