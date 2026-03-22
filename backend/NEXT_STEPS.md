# Next Steps: Enhancing the Data Collection

This document outlines the next steps to complete the data collection for all four program categories.

---

## ✅ What's Already Done

- **65 PDFs downloaded** with full metadata
- **Vector-Borne Disease:** Excellent coverage (48 NCVBDC documents)
- **Mixed Health Programs:** Good coverage (15 NHM documents)
- **Metadata tracking:** Complete with source URLs, checksums, org, dates
- **Scripts created:**
  - `data_downloader.py` - Main downloader
  - `reorganize_downloads.py` - File reorganization
  - `verify_downloads.py` - Integrity verification
  - `DATA_COLLECTION_REPORT.md` - Comprehensive summary

---

## 🎯 Gaps to Fill

### 1. TB_Control (High Priority)

**Current Status:** Minimal coverage in current batch

**Recommended Actions:**

#### A. Nikshay Portal (Login-Gated)
- URL: https://nikshay.in/
- **Public Materials:**
  - Training modules (if available without login)
  - Program brochures
  - Annual reports
- **Note:** Most detailed reports require authorized access

#### B. NHM TB Program Pages
- URL: https://nhm.gov.in/index1.php?lang=1&level=2&sublinkid=1071&lid=392
- Look for:
  - National Strategic Plan for TB Elimination
  - NTEP guidelines and SOPs
  - State TB program reports
  - Training materials

#### C. Central TB Division, MoHFW
- URL: https://tbcindia.gov.in/
- Download:
  - India TB Report (annual)
  - Technical and operational guidelines
  - Training modules for health workers
  - District-level TB elimination plans

**Target:** 30-40 TB-specific documents

---

### 2. Immunization (High Priority)

**Current Status:** Partial coverage in NHM MIS reports

**Recommended Actions:**

#### A. Universal Immunization Programme (UIP)
- URL: https://nhm.gov.in/index1.php?lang=1&level=2&sublinkid=824&lid=220
- Download:
  - UIP operational guidelines
  - Immunization handbook for health workers
  - State immunization action plans
  - Cold chain maintenance guidelines

#### B. RCH Portal (Reproductive and Child Health)
- URL: https://rch.nhm.gov.in/RCH/
- **Public Access:**
  - Immunization program reports
  - Mother and Child Tracking System (MCTS) guidelines
  - Child health program documents
- **Note:** Detailed dashboards may require login

#### C. Mission Indradhanush Documents
- Search NHM site for:
  - Mission Indradhanush implementation guides
  - Intensified Mission Indradhanush reports
  - State-specific immunization campaigns
  - Training materials for ANMs and ASHAs

**Target:** 30-40 Immunization-specific documents

---

### 3. Mental_Health (High Priority)

**Current Status:** Very limited in current batch

**Recommended Actions:**

#### A. Tele-MANAS Resources
- URL: https://telemanas.mohfw.gov.in/
- Download:
  - Program implementation guidelines
  - Mental health awareness materials
  - Counselor training modules
  - State implementation plans

#### B. National Mental Health Programme (NMHP)
- URL: https://nhm.gov.in/index1.php?lang=1&level=2&sublinkid=818&lid=221
- Download:
  - NMHP operational guidelines
  - District Mental Health Program (DMHP) documents
  - Community mental health initiatives
  - Integration guidelines with primary care

#### C. RKSK (Rashtriya Kishor Swasthya Karyakram)
- URL: https://nhm.gov.in/index1.php?lang=1&level=3&sublinkid=1245&lid=705
- Download:
  - Adolescent health program materials (includes mental health)
  - Peer educator training modules
  - School health program documents

#### D. NIMHANS Resources (if publicly available)
- National Institute of Mental Health and Neurosciences
- Training manuals and guidelines
- Public mental health resources

**Target:** 20-30 Mental Health documents

---

### 4. Tamil Nadu-Specific Documents (Medium Priority)

**Current Status:** Only 1-2 documents (Tamil anthem PDF - not relevant)

**Recommended Actions:**

#### A. Manual Download from TN Portals
The automated scraping found limited PDFs. Try these approaches:

**TN Health Portal:**
- URL: https://www.tn.gov.in/deptst/health.htm
- Manually navigate to:
  - Directorate of Public Health documents
  - Family Welfare department reports
  - District health society reports

**TN Open Data Portal:**
- URL: https://tn.data.gov.in/catalogs?sector=Health%20and%20Family%20welfare
- Download datasets (CSV/JSON format):
  - District health facility data
  - Disease surveillance data
  - Program performance metrics

**Direct Contact:**
- Email: TN State Health Mission office
- Request: Policy notes, G.O.s, and program reports for:
  - TB control in Tamil Nadu
  - Immunization programs
  - Mental health initiatives
  - Vector-borne disease control

#### B. TN Specific Program Documents
Look for:
- Tamil Nadu State Program Implementation Plans (SPIPs)
- District Action Plans
- State-level training modules (Tamil + English)
- Performance review reports

**Target:** 20-30 Tamil Nadu documents

---

## 🚀 Implementation Strategy

### Phase 1: Quick Wins (This Week)
1. **Run reorganization:**
   ```bash
   cd backend
   python reorganize_downloads.py
   python verify_downloads.py
   ```

2. **Download TB documents:**
   - Visit tbcindia.gov.in
   - Download India TB Report (latest 3 years)
   - Get NTEP guidelines
   - Automate with WebFetch or manual download

3. **Download Immunization documents:**
   - Visit UIP page on NHM
   - Download operational guidelines
   - Get Mission Indradhanush reports

### Phase 2: Fill Remaining Gaps (Next Week)
4. **Mental Health collection:**
   - Tele-MANAS resources
   - NMHP guidelines
   - DMHP implementation documents

5. **Tamil Nadu enhancement:**
   - Manual download from TN portals
   - Contact TN health department
   - Collect district reports

### Phase 3: Quality Check (Week 3)
6. **Verify coverage:**
   - Run verification script
   - Check program balance
   - Ensure 8,000-20,000 paragraph target

7. **Parse and label:**
   - Extract text from all PDFs
   - Create labeled training dataset
   - Validate label distribution

---

## 🤖 Automation Scripts

### Enhance data_downloader.py

Add functions for specific sources:

```python
def download_tb_documents(self, max_files: int = 40):
    """Download TB Control documents from tbcindia.gov.in"""
    # Implementation for TB-specific scraping
    pass

def download_immunization_documents(self, max_files: int = 40):
    """Download UIP documents from NHM"""
    # Implementation for immunization-specific scraping
    pass

def download_mental_health_documents(self, max_files: int = 30):
    """Download mental health documents"""
    # Implementation for mental health scraping
    pass
```

### Usage:
```python
downloader = OfficialDataDownloader()
downloader.download_tb_documents(max_files=40)
downloader.download_immunization_documents(max_files=40)
downloader.download_mental_health_documents(max_files=30)
downloader.generate_summary_report()
```

---

## 📊 Target Distribution (Final Goal)

| Category | Current | Target | Gap | Priority |
|----------|---------|--------|-----|----------|
| **Vector_Borne_Disease** | 48 | 50-60 | ✅ Near target | Low |
| **TB_Control** | ~5 | 40-50 | ⚠️ 35-45 needed | **HIGH** |
| **Immunization** | ~10 | 40-50 | ⚠️ 30-40 needed | **HIGH** |
| **Mental_Health** | ~2 | 30-40 | ⚠️ 28-38 needed | **HIGH** |
| **Mixed/General** | 15 | 20-30 | ⚠️ 5-15 needed | Medium |
| **Tamil Nadu-specific** | 2 | 30-40 | ⚠️ 28-38 needed | Medium |
| **TOTAL** | **65** | **250-350** | **185-285** | **ONGOING** |

---

## 📝 Data Collection Checklist

### Immediate Tasks
- [ ] Run `python backend/reorganize_downloads.py`
- [ ] Run `python backend/verify_downloads.py`
- [ ] Download TB documents from tbcindia.gov.in
- [ ] Download UIP/immunization documents
- [ ] Download NMHP/Tele-MANAS documents

### Short-term Tasks
- [ ] Enhance TN document collection
- [ ] Add program-specific download functions to data_downloader.py
- [ ] Re-run complete download cycle
- [ ] Verify 8,000-20,000 paragraph chunks target

### Quality Assurance
- [ ] Remove duplicates (using checksums)
- [ ] Filter irrelevant files (Tamil anthem, etc.)
- [ ] Validate metadata completeness
- [ ] Check program category balance

### Dataset Preparation
- [ ] Parse all PDFs to text
- [ ] Extract paragraph-level chunks
- [ ] Apply program labels using metadata hints
- [ ] Validate against label_hierarchy.json
- [ ] Split into train/val/test sets

---

## 🔗 Quick Links

**National Portals:**
- NHM: https://nhm.gov.in/
- NCVBDC: https://ncvbdc.mohfw.gov.in/
- TB India: https://tbcindia.gov.in/
- Tele-MANAS: https://telemanas.mohfw.gov.in/

**State Portals:**
- TN Health: https://www.tn.gov.in/deptst/health.htm
- TN Data Portal: https://tn.data.gov.in/

**Program-Specific:**
- UIP: https://nhm.gov.in/index1.php?lang=1&level=2&sublinkid=824&lid=220
- NMHP: https://nhm.gov.in/index1.php?lang=1&level=2&sublinkid=818&lid=221
- NTEP: https://nhm.gov.in/index1.php?lang=1&level=2&sublinkid=1071&lid=392

---

**Last Updated:** 2026-03-22
**Status:** Phase 1 complete (65/250-350 files). Continue with Phase 2 gap-filling.
