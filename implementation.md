# AI-Driven Public Health Program Classification System

> **Goal**: Build a complete, demo-ready NLP system that automatically classifies Indian public health programs (TB, Immunization, Mental Health, Vector-Borne Diseases) from unstructured healthcare reports.

## Design Decisions

> [!IMPORTANT]
> **Demo-First Approach**: Since this is a college project for demonstration, we will build a fully functional system using **simulated/sample data** that mirrors real-world government health reports. The NLP pipeline will use pre-trained models with fine-tuning on curated sample data, and the web dashboard will visualize real classification results.

### Tech Stack

| Layer | Technology | Rationale |
|-------|-----------|-----------|
| **Backend API** | Python + FastAPI | Async, fast, auto-docs (Swagger) |
| **NLP Engine** | Hugging Face Transformers (Bio_ClinicalBERT / distilbert) | Pre-trained clinical text understanding |
| **PDF Parsing** | PyMuPDF + pdfplumber | Handles complex govt PDF layouts |
| **Frontend** | HTML/CSS/JS (Vanilla + Chart.js) | Simple, no framework overhead, beautiful |
| **Data Storage** | JSON files + SQLite | Lightweight, no DB server needed |
| **Model Serving** | ONNX Runtime (optional) or direct PyTorch | Fast inference |

### Project Structure
```
harsh/
├── research.md                    # Existing research document
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                # FastAPI app entry point
│   │   ├── config.py              # Configuration settings
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── classifier.py      # NLP classification engine
│   │   │   └── schemas.py         # Pydantic models
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── pdf_parser.py      # PDF ingestion & text extraction
│   │   │   ├── text_processor.py  # Text preprocessing & chunking
│   │   │   └── report_generator.py # Classification report generation
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── classify.py        # Classification endpoints
│   │   │   ├── upload.py          # File upload endpoints
│   │   │   └── dashboard.py       # Dashboard data endpoints
│   │   └── data/
│   │       ├── sample_reports/    # Sample healthcare PDFs/text files
│   │       ├── training_data/     # Labeled training samples
│   │       ├── label_hierarchy.json # Health program taxonomy tree
│   │       └── results.db         # SQLite for classification results
│   ├── requirements.txt
│   └── train.py                   # Model training/fine-tuning script
├── frontend/
│   ├── index.html                 # Main dashboard page
│   ├── upload.html                # Document upload page
│   ├── results.html               # Detailed results page
│   ├── css/
│   │   └── styles.css             # Complete design system
│   ├── js/
│   │   ├── app.js                 # Main application logic
│   │   ├── charts.js              # Chart.js visualizations
│   │   ├── upload.js              # File upload & processing UI
│   │   └── api.js                 # API client module
│   └── assets/
│       └── icons/                 # SVG icons
└── docs/
    └── demo_guide.md              # Demo walkthrough instructions
```

---

## Phase 1: Project Foundation & Data Pipeline

> **Objective**: Set up the project skeleton, create sample training data, build the PDF parsing pipeline, and establish the health program taxonomy.

---

### Data & Taxonomy

#### [NEW] [label_hierarchy.json](file:///d:/webDev/more-projects/college/harsh/backend/app/data/label_hierarchy.json)
- Define the 4-level hierarchical taxonomy tree:
  - L0: `Public Health`
  - L1: `Communicable Diseases`, `Preventive Health`, `Mental & Behavioral Health`, `Non-Communicable Diseases`
  - L2: `TB Control`, `Vector-Borne Disease`, `Immunization`, `Mental Health`, `NCD Management`
  - L3: Specific programs (NTEP, UIP, RKSK, Dengue Control, etc.)
- Include keywords, acronyms, and description for each node

#### [NEW] Sample Training Data (multiple files in `training_data/`)
- Create **200+ labeled text samples** across the 4 target categories
- Each sample: a paragraph-length excerpt mimicking government health report language
- Include edge cases: code-mixed text, overlapping programs, NCD mentions (negative class)
- Format: JSON with `text`, `label`, `sub_label`, `confidence` fields

#### [NEW] Sample Reports (multiple files in `sample_reports/`)
- Create **5-8 sample healthcare report text files** simulating real MoHFW/TN policy notes
- Mix of: TB reports, immunization schedules, mental health policy notes, vector control circulars
- Include realistic formatting: headers, bullet points, table-like data, acronyms

---

### PDF Parsing Service

#### [NEW] [pdf_parser.py](file:///d:/webDev/more-projects/college/harsh/backend/app/services/pdf_parser.py)
- `parse_pdf(file_path) -> ParsedDocument`: Extract text from PDF preserving structure
- `parse_text(raw_text) -> ParsedDocument`: Process raw text input
- `extract_tables(file_path) -> List[Table]`: Extract tabular data
- Handle multi-column layouts, headers/footers detection
- Return structured output with sections, paragraphs, and metadata

#### [NEW] [text_processor.py](file:///d:/webDev/more-projects/college/harsh/backend/app/services/text_processor.py)
- `chunk_text(text, max_length=512) -> List[Chunk]`: Split text into model-ready chunks
- `clean_text(text) -> str`: Remove noise, normalize whitespace, handle special chars
- `extract_entities(text) -> List[Entity]`: Extract program names, acronyms, locations
- Sentence-level and paragraph-level chunking strategies

---

### Project Setup

#### [NEW] [requirements.txt](file:///d:/webDev/more-projects/college/harsh/backend/requirements.txt)
- FastAPI, uvicorn, python-multipart
- transformers, torch, scikit-learn
- PyMuPDF (fitz), pdfplumber
- pydantic, python-jose, aiofiles

#### [NEW] [config.py](file:///d:/webDev/more-projects/college/harsh/backend/app/config.py)
- Model paths, API settings, CORS origins, file upload limits

---

## Phase 2: NLP Classification Engine

> **Objective**: Build the core ML classification pipeline — model loading, inference, hierarchical classification, and confidence scoring.

---

#### [NEW] [classifier.py](file:///d:/webDev/more-projects/college/harsh/backend/app/models/classifier.py)
- `HealthClassifier` class:
  - `__init__()`: Load pre-trained model + tokenizer (distilbert-base-uncased fine-tuned on health text)
  - `classify(text) -> ClassificationResult`: Run inference, return label + confidence
  - `classify_batch(texts) -> List[ClassificationResult]`: Batch inference
  - `classify_hierarchical(text) -> HierarchicalResult`: Map flat prediction to taxonomy tree
- Use **keyword-boosted classification**: combine model predictions with rule-based keyword matching from `label_hierarchy.json` for higher accuracy
- Confidence thresholds: High (>0.85), Medium (0.6-0.85), Low (<0.6)

#### [NEW] [schemas.py](file:///d:/webDev/more-projects/college/harsh/backend/app/models/schemas.py)
- Pydantic models: `ClassificationResult`, `HierarchicalResult`, `DocumentAnalysis`, `UploadResponse`, `DashboardStats`

#### [NEW] [train.py](file:///d:/webDev/more-projects/college/harsh/backend/train.py)
- Fine-tuning script for distilbert on sample training data
- Train/val split, metrics (accuracy, F1, precision, recall per class)
- Save model checkpoint to `backend/app/models/saved_model/`
- Generate classification report and confusion matrix

---

## Phase 3: Backend API

> **Objective**: Build the FastAPI server with endpoints for file upload, classification, and dashboard data retrieval.

---

#### [NEW] [main.py](file:///d:/webDev/more-projects/college/harsh/backend/app/main.py)
- FastAPI app with CORS, static file serving, lifespan events
- Load classifier model on startup
- Mount frontend as static files for single-server deployment

#### [NEW] [classify.py](file:///d:/webDev/more-projects/college/harsh/backend/app/routers/classify.py) (router)
- `POST /api/classify/text` — Classify raw text input
- `POST /api/classify/document` — Classify uploaded PDF/text file
- `GET /api/classify/history` — Get past classification results
- `GET /api/classify/{id}` — Get specific result detail

#### [NEW] [upload.py](file:///d:/webDev/more-projects/college/harsh/backend/app/routers/upload.py) (router)
- `POST /api/upload` — Handle file upload (PDF, TXT, DOCX)
- File validation, size limits, temp storage
- Return parsed text preview

#### [NEW] [dashboard.py](file:///d:/webDev/more-projects/college/harsh/backend/app/routers/dashboard.py) (router)
- `GET /api/dashboard/stats` — Aggregate stats (total docs, category distribution)
- `GET /api/dashboard/recent` — Recent classifications
- `GET /api/dashboard/distribution` — Category distribution for charts
- `GET /api/dashboard/timeline` — Classification over time

#### [NEW] [report_generator.py](file:///d:/webDev/more-projects/college/harsh/backend/app/services/report_generator.py)
- Generate downloadable classification reports (JSON summary)
- Include confidence scores, taxonomy path, extracted entities

---

## Phase 4: Frontend Dashboard

> **Objective**: Build a visually stunning, interactive dashboard for uploading documents, viewing classifications, and exploring analytics.

---

#### [NEW] [styles.css](file:///d:/webDev/more-projects/college/harsh/frontend/css/styles.css)
- **Design system**: Dark theme with medical blue/teal accent palette
- Glassmorphism cards, smooth gradients, micro-animations
- CSS custom properties for theming
- Responsive grid layout (mobile-friendly)
- Typography: Inter font family from Google Fonts

#### [NEW] [index.html](file:///d:/webDev/more-projects/college/harsh/frontend/index.html)
- **Dashboard page**: Hero stats cards (total docs, accuracy, categories)
- Recent classifications table with confidence badges
- Category distribution chart (doughnut)
- Classification timeline chart (line)
- Quick-classify text input area
- Navigation to upload and results pages

#### [NEW] [upload.html](file:///d:/webDev/more-projects/college/harsh/frontend/upload.html)
- **Upload page**: Drag-and-drop file upload zone
- Text paste area for direct input
- Real-time upload progress with animated indicator
- Preview of extracted text before classification
- "Classify Now" button with loading state

#### [NEW] [results.html](file:///d:/webDev/more-projects/college/harsh/frontend/results.html)
- **Results page**: Detailed classification breakdown
- Hierarchical taxonomy visualization (tree view)
- Confidence gauge/meter per category
- Extracted entities highlighted in original text
- Export results button

#### [NEW] [app.js](file:///d:/webDev/more-projects/college/harsh/frontend/js/app.js)
- Page routing/navigation
- Dashboard data fetching and rendering
- Quick-classify form handler

#### [NEW] [charts.js](file:///d:/webDev/more-projects/college/harsh/frontend/js/charts.js)
- Chart.js configuration for:
  - Doughnut chart (category distribution)
  - Line chart (classifications over time)
  - Horizontal bar chart (confidence scores)
  - Radar chart (program coverage)

#### [NEW] [upload.js](file:///d:/webDev/more-projects/college/harsh/frontend/js/upload.js)
- Drag-and-drop file handler
- FormData upload to API
- Progress tracking and result display

#### [NEW] [api.js](file:///d:/webDev/more-projects/college/harsh/frontend/js/api.js)
- API client wrapper with base URL config
- Methods: `classifyText()`, `uploadDocument()`, `getStats()`, `getHistory()`
- Error handling and retry logic

---

## Phase 5: Integration, Testing & Demo Prep

> **Objective**: Wire everything together, seed demo data, test the full pipeline, and prepare for demonstration.

---

#### [NEW] [demo_guide.md](file:///d:/webDev/more-projects/college/harsh/docs/demo_guide.md)
- Step-by-step demo walkthrough
- Sample inputs to try during demo
- Expected outputs for each sample
- Talking points for each feature

#### Integration Tasks
- Seed SQLite DB with 20-30 pre-classified documents for the dashboard
- Ensure PDF upload → parse → classify → display pipeline works end-to-end
- Cross-browser testing of dashboard (Chrome, Firefox)
- Performance check: classification should complete in <3 seconds

---

## Verification Plan

### Automated Tests
1. **Backend API tests**: Run `python -m pytest backend/tests/ -v` to verify:
   - `/api/classify/text` returns valid classification with correct schema
   - `/api/upload` accepts PDF/TXT files and rejects invalid formats
   - `/api/dashboard/stats` returns aggregate data
   - Text processor correctly chunks long documents
   - Classifier returns predictions for all 4 target categories

2. **NLP Pipeline tests**: Run `python backend/train.py --test-only` to verify:
   - Model loads successfully
   - Classification accuracy on test set > 80%
   - All 4 categories produce non-zero predictions
   - Confidence scores are in [0, 1] range

### Browser Verification
3. **Dashboard UI check**: Start server with `cd backend && uvicorn app.main:app --reload` then use the browser tool to:
   - Verify dashboard loads with stats cards and charts
   - Upload a sample text and see classification result
   - Check responsive layout at mobile viewport
   - Verify all charts render with correct data

### Manual Verification
4. **End-to-end demo flow** (for the user):
   - Start the server: `cd d:\webDev\more-projects\college\harsh\backend && uvicorn app.main:app --reload --port 8000`
   - Open `http://localhost:8000` in browser
   - Paste a sample health report text and click "Classify"
   - Verify it shows the correct category (TB/Immunization/Mental Health/Vector-Borne)
   - Upload a sample PDF and verify classification results
   - Check the dashboard shows updated statistics
