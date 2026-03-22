// Health Document Classifier - Frontend JavaScript

const API_BASE_URL = window.location.origin;

const state = {
    selectedFile: null,
    selectedFiles: [],
    dashboardStats: null,
};

function showLoading() {
    document.getElementById('loadingOverlay').style.display = 'flex';
}

function hideLoading() {
    document.getElementById('loadingOverlay').style.display = 'none';
}

function formatBytes(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
}

function formatPct(value) {
    return `${(Number(value || 0) * 100).toFixed(1)}%`;
}

function getLabelClass(label) {
    const labelMap = {
        TB_Control: 'badge-tb',
        Immunization: 'badge-immunization',
        Mental_Health: 'badge-mental',
        Vector_Borne_Disease: 'badge-vector',
        Mixed: 'badge-mixed',
    };
    return labelMap[label] || 'badge-mixed';
}

function escapeHtml(str) {
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

async function apiRequest(path, options = {}) {
    const response = await fetch(`${API_BASE_URL}${path}`, options);
    let data = null;

    try {
        data = await response.json();
    } catch (err) {
        // Keep data as null if backend returned non-JSON body.
    }

    if (!response.ok) {
        const detail = data?.detail || data?.error || `${response.status} ${response.statusText}`;
        throw new Error(detail);
    }

    return data;
}

function normalizeScore(score) {
    const confidence = Number(score.confidence ?? score.score ?? 0);
    return {
        label: score.display_name || score.label || 'Unknown',
        confidence,
        percentage: formatPct(confidence),
    };
}

function normalizeClassification(result) {
    const confidence = Number(result.confidence ?? 0);
    const primaryLabel = result.primary_label || result.predicted_label || 'Unknown';

    return {
        primaryLabel,
        confidence,
        confidencePercentage: formatPct(confidence),
        processingMs: result.processing_time_ms ?? result.inference_time_ms ?? 0,
        method: result.method || 'unknown',
        allScores: Array.isArray(result.all_scores) ? result.all_scores.map(normalizeScore) : [],
    };
}

function initTabs() {
    const tabButtons = document.querySelectorAll('.tab-button');
    const tabPanes = document.querySelectorAll('.tab-pane');

    tabButtons.forEach(button => {
        button.addEventListener('click', () => {
            const tabName = button.dataset.tab;

            tabButtons.forEach(btn => btn.classList.remove('active'));
            tabPanes.forEach(pane => pane.classList.remove('active'));

            button.classList.add('active');
            document.getElementById(`tab-${tabName}`).classList.add('active');

            if (tabName === 'info' && !state.dashboardStats) {
                loadDashboardStats();
            }
        });
    });
}

async function checkModelStatus() {
    try {
        const data = await apiRequest('/health');
        const statusIndicator = document.getElementById('modelStatus');

        if (data.status === 'healthy') {
            statusIndicator.innerHTML = `
                <span class="status-dot online"></span>
                <span class="status-text">API Online</span>
            `;
        } else {
            statusIndicator.innerHTML = `
                <span class="status-dot"></span>
                <span class="status-text">API Offline</span>
            `;
        }
    } catch (error) {
        console.error('Status check failed:', error);
        document.getElementById('modelStatus').innerHTML = `
            <span class="status-dot"></span>
            <span class="status-text">Connection Error</span>
        `;
    }
}

function initTextClassification() {
    const form = document.getElementById('textForm');
    const textInput = document.getElementById('textInput');
    const charCount = document.getElementById('charCount');
    const clearBtn = document.getElementById('clearBtn');
    const exampleBtn = document.getElementById('exampleBtn');

    textInput.addEventListener('input', () => {
        const count = textInput.value.length;
        charCount.textContent = `${count} character${count !== 1 ? 's' : ''}`;
    });

    clearBtn.addEventListener('click', () => {
        textInput.value = '';
        charCount.textContent = '0 characters';
        document.getElementById('textResults').style.display = 'none';
    });

    exampleBtn.addEventListener('click', () => {
        textInput.value = 'National Vector Borne Disease Control Programme (NVBDCP) focuses on prevention and control of vector-borne diseases like malaria, dengue, chikungunya, and lymphatic filariasis through surveillance, LLIN distribution, and IRS campaigns.';
        const count = textInput.value.length;
        charCount.textContent = `${count} character${count !== 1 ? 's' : ''}`;
    });

    form.addEventListener('submit', async (e) => {
        e.preventDefault();

        const text = textInput.value.trim();
        if (text.length < 10) {
            alert('Please enter at least 10 characters');
            return;
        }

        showLoading();
        try {
            const result = await apiRequest('/api/classify/text', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text, apply_keyword_boost: true }),
            });

            if (!result.success) {
                throw new Error(result.detail || 'Classification failed');
            }

            displayTextResult(normalizeClassification(result.result));
            state.dashboardStats = null;
        } catch (error) {
            console.error('Classification error:', error);
            alert(`Error: ${error.message}`);
        } finally {
            hideLoading();
        }
    });
}

function renderScores(scores) {
    return scores.map(score => `
        <div class="score-item">
            <span class="score-label">${escapeHtml(score.label).replace(/_/g, ' ')}</span>
            <span class="score-value">${score.percentage}</span>
        </div>
    `).join('');
}

function displayTextResult(result) {
    const resultsDiv = document.getElementById('textResults');

    const html = `
        <div class="result-header">
            <h3 class="result-title">Classification Result</h3>
            <div class="result-meta">
                <span>Time: ${Number(result.processingMs).toFixed(1)} ms</span>
                <span>Method: ${escapeHtml(result.method)}</span>
            </div>
        </div>

        <div class="result-classification">
            <div class="predicted-label">
                <span class="label-badge ${getLabelClass(result.primaryLabel)}">
                    ${escapeHtml(result.primaryLabel).replace(/_/g, ' ')}
                </span>
            </div>

            <div class="confidence-section">
                <div class="confidence-label">Confidence Score</div>
                <div class="confidence-bar">
                    <div class="confidence-fill" style="width: ${result.confidence * 100}%">
                        ${result.confidencePercentage}
                    </div>
                </div>
            </div>

            <div class="all-scores">
                <div class="scores-title">All Category Scores</div>
                ${renderScores(result.allScores)}
            </div>
        </div>
    `;

    resultsDiv.innerHTML = html;
    resultsDiv.style.display = 'block';
    resultsDiv.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function initFileUpload() {
    const form = document.getElementById('uploadForm');
    const uploadArea = document.getElementById('uploadArea');
    const fileInput = document.getElementById('fileInput');
    const selectedFileDiv = document.getElementById('selectedFile');
    const uploadActions = document.getElementById('uploadActions');
    const cancelBtn = document.getElementById('cancelBtn');

    uploadArea.addEventListener('click', () => fileInput.click());

    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });

    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });

    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');

        const files = e.dataTransfer.files;
        if (files.length > 0) {
            handleFileSelection(files[0]);
        }
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFileSelection(e.target.files[0]);
        }
    });

    cancelBtn.addEventListener('click', () => {
        state.selectedFile = null;
        fileInput.value = '';
        selectedFileDiv.style.display = 'none';
        uploadActions.style.display = 'none';
        document.getElementById('uploadResults').style.display = 'none';
    });

    form.addEventListener('submit', async (e) => {
        e.preventDefault();

        if (!state.selectedFile) {
            alert('Please select a file');
            return;
        }

        const formData = new FormData();
        formData.append('file', state.selectedFile);

        showLoading();
        try {
            const result = await apiRequest('/api/classify/document', {
                method: 'POST',
                body: formData,
            });

            if (!result.success) {
                throw new Error(result.detail || 'Upload failed');
            }

            displayUploadResult(result);
            state.dashboardStats = null;
        } catch (error) {
            console.error('Upload error:', error);
            alert(`Error: ${error.message}`);
        } finally {
            hideLoading();
        }
    });

    function handleFileSelection(file) {
        const validTypes = ['.txt', '.pdf'];
        const fileExt = '.' + file.name.split('.').pop().toLowerCase();

        if (!validTypes.includes(fileExt)) {
            alert('Invalid file type. Please upload .txt or .pdf files.');
            return;
        }

        if (file.size > 10 * 1024 * 1024) {
            alert('File too large. Maximum size is 10MB.');
            return;
        }

        state.selectedFile = file;

        selectedFileDiv.innerHTML = `
            <div class="file-info">
                <span class="file-icon">${fileExt === '.pdf' ? 'PDF' : 'TXT'}</span>
                <div class="file-details">
                    <div class="file-name">${escapeHtml(file.name)}</div>
                    <div class="file-meta">${formatBytes(file.size)} | ${fileExt.toUpperCase()}</div>
                </div>
            </div>
        `;

        selectedFileDiv.style.display = 'block';
        uploadActions.style.display = 'flex';
    }
}

function displayUploadResult(data) {
    const resultsDiv = document.getElementById('uploadResults');
    const classification = normalizeClassification(data.result || {});

    const html = `
        <div class="result-header">
            <h3 class="result-title">Classification Result</h3>
            <div class="result-meta">
                <span>File: ${escapeHtml(data.filename || 'document')}</span>
                <span>Pages: ${Number(data.num_pages || 0)}</span>
                <span>Chunks: ${Number(data.num_chunks || 0)}</span>
            </div>
        </div>

        <div class="result-classification">
            <div class="predicted-label">
                <span class="label-badge ${getLabelClass(classification.primaryLabel)}">
                    ${escapeHtml(classification.primaryLabel).replace(/_/g, ' ')}
                </span>
            </div>

            <div class="confidence-section">
                <div class="confidence-label">Confidence Score</div>
                <div class="confidence-bar">
                    <div class="confidence-fill" style="width: ${classification.confidence * 100}%">
                        ${classification.confidencePercentage}
                    </div>
                </div>
            </div>

            <div class="all-scores">
                <div class="scores-title">All Category Scores</div>
                ${renderScores(classification.allScores)}
            </div>
        </div>
    `;

    resultsDiv.innerHTML = html;
    resultsDiv.style.display = 'block';
    resultsDiv.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function initBatchProcessing() {
    const form = document.getElementById('batchForm');
    const uploadArea = document.getElementById('batchUploadArea');
    const fileInput = document.getElementById('batchFileInput');
    const fileListDiv = document.getElementById('batchFileList');
    const batchActions = document.getElementById('batchActions');
    const cancelBtn = document.getElementById('batchCancelBtn');
    const progressFill = document.getElementById('progressFill');
    const progressText = document.getElementById('progressText');

    uploadArea.addEventListener('click', () => fileInput.click());

    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });

    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });

    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');

        const files = Array.from(e.dataTransfer.files);
        handleBatchFileSelection(files);
    });

    fileInput.addEventListener('change', (e) => {
        const files = Array.from(e.target.files);
        handleBatchFileSelection(files);
    });

    cancelBtn.addEventListener('click', () => {
        state.selectedFiles = [];
        fileInput.value = '';
        fileListDiv.style.display = 'none';
        batchActions.style.display = 'none';
        document.getElementById('batchResults').style.display = 'none';
        document.getElementById('batchProgress').style.display = 'none';
        progressFill.style.width = '0%';
    });

    form.addEventListener('submit', async (e) => {
        e.preventDefault();

        if (state.selectedFiles.length === 0) {
            alert('Please select files');
            return;
        }

        const results = [];
        const errors = [];
        const totalFiles = state.selectedFiles.length;

        showLoading();
        document.getElementById('batchProgress').style.display = 'block';

        try {
            for (let i = 0; i < totalFiles; i += 1) {
                const file = state.selectedFiles[i];
                progressFill.style.width = `${((i + 1) / totalFiles) * 100}%`;
                progressText.textContent = `Processing ${i + 1}/${totalFiles}: ${file.name}`;

                const formData = new FormData();
                formData.append('file', file);

                try {
                    const response = await apiRequest('/api/classify/document', {
                        method: 'POST',
                        body: formData,
                    });

                    if (!response.success) {
                        throw new Error(response.detail || 'Classification failed');
                    }

                    results.push({
                        filename: file.name,
                        classification: normalizeClassification(response.result || {}),
                    });
                } catch (err) {
                    errors.push({
                        filename: file.name,
                        error: err.message,
                    });
                }
            }

            displayBatchResults({
                results,
                errors,
                total_files: totalFiles,
                successful: results.length,
                failed: errors.length,
            });
            state.dashboardStats = null;
        } finally {
            hideLoading();
            progressText.textContent = 'Batch processing complete';
        }
    });

    function handleBatchFileSelection(files) {
        let candidateFiles = files;

        if (candidateFiles.length > 20) {
            alert('Maximum 20 files allowed. Only first 20 files will be used.');
            candidateFiles = candidateFiles.slice(0, 20);
        }

        const validFiles = candidateFiles.filter(file => {
            const fileExt = '.' + file.name.split('.').pop().toLowerCase();
            return ['.txt', '.pdf'].includes(fileExt);
        });

        if (validFiles.length !== candidateFiles.length) {
            alert('Some files were skipped (invalid type). Only .txt and .pdf files are supported.');
        }

        state.selectedFiles = validFiles;

        const html = validFiles.map(file => {
            const fileExt = '.' + file.name.split('.').pop().toLowerCase();
            return `
                <div class="batch-file-item">
                    <span class="batch-file-icon">${fileExt === '.pdf' ? 'PDF' : 'TXT'}</span>
                    <div class="batch-file-info">
                        <div class="batch-file-name">${escapeHtml(file.name)}</div>
                        <div class="batch-file-size">${formatBytes(file.size)}</div>
                    </div>
                </div>
            `;
        }).join('');

        fileListDiv.innerHTML = html;
        fileListDiv.style.display = validFiles.length ? 'block' : 'none';
        batchActions.style.display = validFiles.length ? 'flex' : 'none';
    }
}

function displayBatchResults(data) {
    const resultsDiv = document.getElementById('batchResults');

    const html = `
        <div class="result-header">
            <h3 class="result-title">Batch Processing Results</h3>
            <div class="result-meta">
                <span>Successful: ${data.successful}</span>
                ${data.failed > 0 ? `<span>Failed: ${data.failed}</span>` : ''}
                <span>Total: ${data.total_files}</span>
            </div>
        </div>

        ${data.results.map(result => `
            <div class="result-classification">
                <div class="predicted-label">
                    <span>${escapeHtml(result.filename)}</span>
                    <span class="label-badge ${getLabelClass(result.classification.primaryLabel)}">
                        ${escapeHtml(result.classification.primaryLabel).replace(/_/g, ' ')}
                    </span>
                </div>

                <div class="confidence-section">
                    <div class="confidence-label">Confidence: ${result.classification.confidencePercentage}</div>
                    <div class="confidence-bar">
                        <div class="confidence-fill" style="width: ${result.classification.confidence * 100}%"></div>
                    </div>
                </div>

                <div class="all-scores">
                    ${renderScores(result.classification.allScores)}
                </div>
            </div>
        `).join('')}

        ${data.errors.length > 0 ? `
            <div class="alert alert-error">
                <span class="alert-icon">!</span>
                <div class="alert-content">
                    <div class="alert-title">Errors</div>
                    <div class="alert-message">
                        ${data.errors.map(err => `<div>${escapeHtml(err.filename)}: ${escapeHtml(err.error)}</div>`).join('')}
                    </div>
                </div>
            </div>
        ` : ''}
    `;

    resultsDiv.innerHTML = html;
    resultsDiv.style.display = 'block';
    resultsDiv.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

async function loadDashboardStats() {
    const infoDiv = document.getElementById('modelInfo');
    infoDiv.innerHTML = '<div class="loading">Loading dashboard statistics...</div>';

    try {
        const stats = await apiRequest('/api/dashboard/stats');
        state.dashboardStats = stats;
        displayDashboardInfo(stats);
    } catch (error) {
        console.error('Error loading dashboard stats:', error);
        infoDiv.innerHTML = `
            <div class="alert alert-error">
                <span class="alert-icon">!</span>
                <div class="alert-content">
                    <div class="alert-title">Error</div>
                    <div class="alert-message">Failed to load dashboard data: ${escapeHtml(error.message)}</div>
                </div>
            </div>
        `;
    }
}

function displayDashboardInfo(data) {
    const infoDiv = document.getElementById('modelInfo');
    const distEntries = Object.entries(data.label_distribution || {});
    const recentItems = Array.isArray(data.recent_items) ? data.recent_items : [];

    const html = `
        <div class="info-section">
            <div class="info-title">Dashboard Summary</div>
            <div class="info-grid">
                <div class="info-item">
                    <div class="info-label">Total Classified</div>
                    <div class="info-value">${Number(data.total_classified || 0).toLocaleString()}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Average Confidence</div>
                    <div class="info-value">${formatPct(data.avg_confidence || 0)}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Tracked Labels</div>
                    <div class="info-value">${distEntries.length}</div>
                </div>
            </div>
        </div>

        <div class="info-section">
            <div class="info-title">Label Distribution</div>
            <div class="all-scores">
                ${distEntries.length === 0 ? '<div class="loading">No records available yet.</div>' : distEntries.map(([label, count]) => `
                    <div class="score-item">
                        <span class="score-label">${escapeHtml(label).replace(/_/g, ' ')}</span>
                        <span class="score-value">${Number(count).toLocaleString()}</span>
                    </div>
                `).join('')}
            </div>
        </div>

        <div class="info-section">
            <div class="info-title">Recent Classifications</div>
            <div class="all-scores">
                ${recentItems.length === 0 ? '<div class="loading">No recent activity.</div>' : recentItems.map(item => `
                    <div class="score-item">
                        <span class="score-label">${escapeHtml(item.filename)} - ${escapeHtml(item.primary_label).replace(/_/g, ' ')}</span>
                        <span class="score-value">${formatPct(item.confidence)}</span>
                    </div>
                `).join('')}
            </div>
        </div>
    `;

    infoDiv.innerHTML = html;
}

document.addEventListener('DOMContentLoaded', () => {
    initTabs();
    initTextClassification();
    initFileUpload();
    initBatchProcessing();
    checkModelStatus();
    initLandingPage();

    setInterval(checkModelStatus, 30000);
});


// ─────────────────────────────────────────────────────────
//  Landing Page Interactions
// ─────────────────────────────────────────────────────────

function initLandingPage() {
    // Navbar scroll effect
    const navbar = document.getElementById('navbar');
    if (navbar) {
        window.addEventListener('scroll', () => {
            if (window.scrollY > 50) {
                navbar.classList.add('scrolled');
            } else {
                navbar.classList.remove('scrolled');
            }
        }, { passive: true });
    }

    // Mobile hamburger menu
    const hamburger = document.getElementById('navHamburger');
    const navLinks = document.getElementById('navLinks');
    if (hamburger && navLinks) {
        hamburger.addEventListener('click', () => {
            navLinks.classList.toggle('open');
        });

        // Close mobile menu when a link is clicked
        navLinks.querySelectorAll('a').forEach(link => {
            link.addEventListener('click', () => {
                navLinks.classList.remove('open');
            });
        });
    }

    // Scroll animations with IntersectionObserver
    const animatedElements = document.querySelectorAll('.animate-on-scroll');
    if (animatedElements.length > 0 && 'IntersectionObserver' in window) {
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('visible');
                    observer.unobserve(entry.target);
                }
            });
        }, {
            threshold: 0.15,
            rootMargin: '0px 0px -40px 0px'
        });

        animatedElements.forEach(el => observer.observe(el));
    }
}
