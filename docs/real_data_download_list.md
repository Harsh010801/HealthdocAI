# Real Data Download List (Official Sources)

Date prepared: 2026-03-21
Purpose: Build real, source-traceable corpus for TB_Control, Immunization, Mental_Health, Vector_Borne_Disease.

## 1) Must-Download Now (Core Corpus)

### A. NHM Quarterly MIS Reports (National + State PDFs)
- URL: https://nhm.gov.in/index4.php?lang=1&level=0&linkid=457&lid=686
- Source owner: National Health Mission, MoHFW
- What to download:
  - National Overview PDF
  - High Focus States (NE + Non-NE) PDFs
  - Non-High Focus States (Large + Small/UT) PDFs
  - Historical 7z bundles (2012-13 onward; prioritize 2019-20 to 2025-26)
- Why: High-volume policy and program language across all four target labels.

### B. NHM Resources and Reports
- URL: https://nhm.gov.in/index4.php?lang=1&level=0&linkid=39&lid=43
- URL: https://nhm.gov.in/index1.php?lang=1&level=1&sublinkid=1161&lid=649
- Source owner: NHM, MoHFW
- What to download:
  - Reports & Publications PDFs with national program coverage
  - Program performance and monitoring documents
- Why: Rich narrative and implementation details useful for paragraph-level classification.

### C. NCVBDC Guidelines and Program Documents (Vector-Borne)
- URL: https://ncvbdc.mohfw.gov.in/index1.php?lang=1&level=1&sublinkid=5899&lid=3686
- URL: https://ncvbdc.mohfw.gov.in/index1.php?lang=1&level=1&sublinkid=5879&lid=3957
- Source owner: National Centre for Vector Borne Diseases Control, MoHFW
- What to download:
  - Vector-borne disease guidelines (malaria, dengue, filariasis, JE, etc.)
  - Monthly malaria information / surveillance reports where downloadable
  - Circulars and technical specifications relevant to control operations
- Why: Highest-fidelity content for Vector_Borne_Disease label.

### D. Tamil Nadu Health and Family Welfare Policy Notes (State Official)
- URL: https://www.tn.gov.in/document.php?dep_id=MTE=&year=MjAyNg==-MjAyNw==&cate_name=YWxs
- Source owner: Government of Tamil Nadu
- What to download:
  - Health and Family Welfare Department policy notes
  - Performance budget and citizen charter documents (same page family)
- Why: Directly aligned with Tamil Nadu policy-language style in your project scope.

### E. Tamil Nadu Health and Family Welfare Government Orders
- URL: https://www.tn.gov.in/go.php?dep_id=MTE=&year=MjAyNw==
- Source owner: Government of Tamil Nadu
- What to download:
  - Health and Family Welfare G.O. PDFs (program implementation, directives)
- Why: Real administrative text for policy/action language and label grounding.

### F. Tamil Nadu Open Data Portal (Health Sector)
- URL: https://tn.data.gov.in/catalogs?sector=Health%20and%20Family%20welfare
- Source owner: Tamil Nadu OGD portal (NIC)
- What to download:
  - District/state health-family-welfare datasets in CSV/XLS/JSON where available
  - Any public-health preventive medicine datasets linked to disease control
- Why: Structured fields to pair with text corpus for better weak supervision and validation.

## 2) Program-Specific Sources (Use with Access Notes)

### TB_Control
- URL: https://nikshay.in/
- What to download/use:
  - Publicly available training materials and program information
  - If authorized account available, export relevant TB program reports
- Access note: Most analytics/reporting exports are role-based or login-gated.

### Immunization
- URL: https://hmis.mohfw.gov.in/
- URL: https://rch.nhm.gov.in/RCH/
- What to download/use:
  - Public HMIS handbook and metadata notes
  - Any publicly downloadable immunization/child-health reports on linked NHM pages
- Access note: Detailed report extraction usually requires portal login.

### Mental_Health
- URL: https://telemanas.mohfw.gov.in/
- URL: https://nhm.gov.in/index1.php?lang=1&level=2&sublinkid=818&lid=221
- What to download:
  - Tele-MANAS public announcements, program info pages
  - RKSK/Adolescent Health documents mentioning mental health implementation
- Why: Official terminology and implementation language for mental-health class.

### Vector_Borne_Disease (direct doc examples already visible)
- URL: https://ncvbdc.mohfw.gov.in/Doc/tech-specification/Decentralization-of-LLIN-2-Jan-2026.pdf
- URL: https://ncvbdc.mohfw.gov.in/Doc/Decentralized-procurement-Anti-Malaria-Drugs-NCVBDC-24-11-2025.pdf
- What to download:
  - Circular/technical PDFs for operations and procurement
- Why: Operational language maps strongly to vector control labels.

## 3) Download Targets (for Phase 1 replacement of synthetic-heavy corpus)

Minimum target set for first clean real-data batch:
- 120 to 180 PDFs from NHM + TN policy/G.O. pages
- 40 to 60 vector-borne documents from NCVBDC pages/circulars
- 30 to 50 mental-health related documents from NHM + Tele-MANAS references
- 40 to 60 TB and immunization docs from NHM/Nikshay/RCH public sources

Expected text chunks after parsing and cleaning:
- 8,000 to 20,000 paragraph chunks total

## 4) Folder Placement in This Project

Recommended local folders:
- backend/data/raw_reports/official/national/nhm/
- backend/data/raw_reports/official/national/ncvbdc/
- backend/data/raw_reports/official/state/tamil_nadu/policy_notes/
- backend/data/raw_reports/official/state/tamil_nadu/go_orders/
- backend/data/raw_reports/official/portals/hmis_rch_nikshay/

## 5) Quality Guardrails (Mandatory)

For every file, keep metadata sidecar with:
- source_url
- source_org
- download_date
- program_hint (TB, Immunization, Mental_Health, Vector_Borne_Disease, Mixed)
- access_type (public/login-gated)
- checksum_sha256

Reject any file if:
- unreadable after parser OCR fallback
- duplicate hash
- source not government/official portal

## 6) Quick Start Execution Order

1. NHM MIS and NHM Reports pages first (largest volume, broad coverage).
2. NCVBDC guideline and monthly pages second (vector-focused depth).
3. TN policy notes and G.O. third (project-local language realism).
4. HMIS/RCH/Nikshay/Tele-MANAS fourth (program specialization, login-aware).

## 7) Notes on Access Constraints

- Some official systems are intentionally login-gated (Nikshay, HMIS detailed reporting, RCH).
- Use only publicly downloadable materials unless you have approved credentials and permissions.
- Keep citation-ready source mapping for every training/evaluation sample.
