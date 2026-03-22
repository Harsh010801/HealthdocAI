"""
routers/classify.py — Text & document classification endpoints
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Depends
from fastapi.responses import JSONResponse
from loguru import logger
import tempfile, shutil
from pathlib import Path

from schemas import (
    TextClassifyRequest, TextClassifyResponse,
    DocumentClassifyResponse, ErrorResponse
)
from classifier import get_classifier, HealthClassifier
from text_processor import get_processor, TextProcessor
from pdf_parser import get_parser, PDFParser
from database import insert_classification

router = APIRouter(prefix="/classify", tags=["Classification"])


# ─────────────────────────────────────────────────────────────
#  POST /classify/text
# ─────────────────────────────────────────────────────────────
@router.post(
    "/text",
    response_model=TextClassifyResponse,
    summary="Classify a plain-text snippet",
    description="Returns top-4 label probabilities with optional keyword boost.",
)
async def classify_text(
    body: TextClassifyRequest,
    classifier: HealthClassifier = Depends(get_classifier),
    processor:  TextProcessor    = Depends(get_processor),
):
    try:
        cleaned = processor.clean(body.text)
        result  = classifier.classify(cleaned, apply_boost=body.apply_keyword_boost)

        # Persist to history (non-blocking; ignore errors)
        try:
            insert_classification(
                filename="text_input",
                raw_text=cleaned[:500],
                primary_label=result.primary_label,
                confidence=result.confidence,
                all_scores=result.all_scores,
                method=result.method,
            )
        except Exception as db_exc:
            logger.warning(f"DB write failed: {db_exc}")

        return TextClassifyResponse(success=True, result=result)

    except Exception as exc:
        logger.exception("classify_text error")
        raise HTTPException(status_code=500, detail=str(exc))


# ─────────────────────────────────────────────────────────────
#  POST /classify/document
# ─────────────────────────────────────────────────────────────
@router.post(
    "/document",
    response_model=DocumentClassifyResponse,
    summary="Classify an uploaded PDF or TXT document",
)
async def classify_document(
    file:       UploadFile       = File(...),
    classifier: HealthClassifier = Depends(get_classifier),
    processor:  TextProcessor    = Depends(get_processor),
    pdf_parser: PDFParser        = Depends(get_parser),
):
    allowed_types = {"application/pdf", "text/plain"}
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type: {file.content_type}. Use PDF or TXT.",
        )

    # Save to temp file
    suffix = Path(file.filename or "file.pdf").suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = Path(tmp.name)

    try:
        if suffix.lower() == ".pdf":
            parsed = pdf_parser.extract(tmp_path)
            raw_text  = parsed.full_text
            num_pages = parsed.num_pages
        else:
            raw_text  = tmp_path.read_text(encoding="utf-8", errors="ignore")
            num_pages = 1

        cleaned = processor.clean(raw_text)
        chunks  = processor.chunk(cleaned)

        if not chunks:
            raise ValueError("No extractable text found in document")

        result = classifier.classify_chunks(chunks, apply_boost=True)

        # Persist
        try:
            insert_classification(
                filename=file.filename or "document",
                raw_text=cleaned[:500],
                primary_label=result.primary_label,
                confidence=result.confidence,
                all_scores=result.all_scores,
                method=result.method,
            )
        except Exception as db_exc:
            logger.warning(f"DB write failed: {db_exc}")

        return DocumentClassifyResponse(
            success=True,
            filename=file.filename or "document",
            num_pages=num_pages,
            num_chunks=len(chunks),
            result=result,
        )

    except ValueError as ve:
        raise HTTPException(status_code=422, detail=str(ve))
    except Exception as exc:
        logger.exception("classify_document error")
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        tmp_path.unlink(missing_ok=True)
