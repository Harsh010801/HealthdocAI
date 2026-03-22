"""
schemas.py — Pydantic v2 data models for the Health Classification API
"""

from __future__ import annotations
from enum import Enum
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class HealthLabel(str, Enum):
    TB_CONTROL          = "TB_Control"
    IMMUNIZATION        = "Immunization"
    MENTAL_HEALTH       = "Mental_Health"
    VECTOR_BORNE        = "Vector_Borne_Disease"


class SubLabelInfo(BaseModel):
    name:        str
    confidence:  float = Field(ge=0, le=1)
    keywords:    list[str] = Field(default_factory=list)


class LabelScore(BaseModel):
    label:       str
    label_id:    int
    display_name: str
    confidence:  float = Field(ge=0, le=1)
    colour:      str
    icon:        str
    keyword_boost: float = 0.0
    matched_keywords: list[str] = Field(default_factory=list)
    sub_labels:  list[SubLabelInfo] = Field(default_factory=list)


class ClassificationResult(BaseModel):
    primary_label:    str
    primary_label_id: int
    confidence:       float = Field(ge=0, le=1)
    all_scores:       list[LabelScore]
    method:           str = "distilbert+keyword_boost"
    processing_time_ms: float = 0.0
    text_preview:     str = ""


class HierarchyPathNode(BaseModel):
    name: str
    level: int


class HierarchicalResult(BaseModel):
    flat_result: ClassificationResult
    hierarchy_path: list[HierarchyPathNode] = Field(default_factory=list)
    confidence_band: str = Field(default="Low")


class DocumentAnalysis(BaseModel):
    filename: str = ""
    num_pages: int = 0
    num_chunks: int = 0
    extracted_entities: list[str] = Field(default_factory=list)
    classification: ClassificationResult


class TextClassifyRequest(BaseModel):
    text: str = Field(..., min_length=10, max_length=50_000,
                      description="Raw public health program text to classify")
    apply_keyword_boost: bool = True


class TextClassifyResponse(BaseModel):
    success:  bool = True
    result:   ClassificationResult


class DocumentClassifyResponse(BaseModel):
    success:    bool = True
    filename:   str
    num_pages:  int
    num_chunks: int
    result:     ClassificationResult


class UploadResponse(BaseModel):
    success:    bool = True
    upload_id:  str
    filename:   str
    size_bytes: int
    message:    str = "File uploaded successfully"


class HistoryItem(BaseModel):
    id:            int
    filename:      str
    primary_label: str
    confidence:    float
    created_at:    datetime
    method:        str


class DashboardStats(BaseModel):
    total_classified: int
    label_distribution: dict[str, int]
    avg_confidence:   float
    recent_items:     list[HistoryItem]


class ErrorResponse(BaseModel):
    success: bool = False
    error:   str
    detail:  Optional[str] = None
