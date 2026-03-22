# Task Tracker — Healthcare NLP Classification System

## Phase 1: Project Foundation & Data Pipeline
- [x] Create project directory structure (backend/, frontend/, docs/)
- [x] Write `requirements.txt` with all Python dependencies
- [x] Write `config.py` with project settings
- [x] Create `label_hierarchy.json` — 4-level health program taxonomy
- [x] Create training data — 200+ labeled text samples across 4 categories
- [x] Create 5-8 sample healthcare report text files
- [x] Build `pdf_parser.py` — PDF text extraction service
- [x] Build `text_processor.py` — text cleaning, chunking, entity extraction
- [x] Verify Phase 1: Parser correctly extracts text from sample files

## Phase 2: NLP Classification Engine
- [x] Build `schemas.py` — Pydantic data models
- [x] Build `classifier.py` — HealthClassifier with model loading & inference
- [x] Build keyword-boosted classification (hybrid ML + rules)
- [x] Write `train.py` — fine-tuning script with metrics
- [x] Run training and save model checkpoint
- [x] Verify Phase 2: Classifier returns correct labels on test samples

## Phase 3: Backend API (FastAPI)
- [ ] Build `main.py` — FastAPI app with CORS, lifespan, static files
- [ ] Build `classify.py` router — text & document classification endpoints
- [ ] Build `upload.py` router — file upload & validation
- [ ] Build `dashboard.py` router — stats, history, distribution endpoints
- [ ] Build `report_generator.py` — classification report generation
- [ ] Set up SQLite DB and seed with demo data
- [ ] Verify Phase 3: All API endpoints respond correctly

## Phase 4: Frontend Dashboard
- [ ] Build `styles.css` — full design system (dark theme, glassmorphism)
- [ ] Build `index.html` — dashboard with stats, charts, quick-classify
- [ ] Build `upload.html` — drag-and-drop upload with preview
- [ ] Build `results.html` — detailed taxonomy view & confidence gauges
- [ ] Build `api.js` — API client module
- [ ] Build `app.js` — main app logic & navigation
- [ ] Build `charts.js` — Chart.js visualizations (doughnut, line, bar, radar)
- [ ] Build `upload.js` — file upload & progress handling
- [ ] Verify Phase 4: Dashboard loads, charts render, upload works in browser

## Phase 5: Integration & Demo Prep
- [ ] Wire full pipeline: upload → parse → classify → display
- [ ] Seed 20-30 pre-classified documents in DB
- [ ] End-to-end test: paste text → get classification
- [ ] End-to-end test: upload file → get classification
- [ ] Cross-browser check (Chrome, Firefox)
- [ ] Performance check: classification < 3 seconds
- [ ] Write `demo_guide.md` — demo walkthrough instructions
- [ ] Final review: all pages functional, no errors
