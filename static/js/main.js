/**
 * TalentScout — Frontend Application Logic
 * Handles file upload, JD analysis, candidate display, filtering, and exports
 */

// ─── State ────────────────────────────────────────────────────────────────────
const state = {
  sessionId: null,
  candidates: [],        // All fetched candidates
  filtered: [],          // After filter/search
  sortCol: 'match_score',
  sortDir: 'desc',
  page: 0,
  isLoading: false,
  isLoadingMore: false,
};

// ─── DOM Refs ─────────────────────────────────────────────────────────────────
const $ = id => document.getElementById(id);

// ─── File Handling ────────────────────────────────────────────────────────────
const fileInput = $('fileInput');
const uploadZone = $('uploadZone');
const uploadInner = $('uploadInner');
const uploadPreview = $('uploadPreview');

let selectedFile = null;

// Drag-and-drop
uploadInner.addEventListener('dragover', e => {
  e.preventDefault();
  uploadInner.classList.add('dragover');
});

uploadInner.addEventListener('dragleave', () => {
  uploadInner.classList.remove('dragover');
});

uploadInner.addEventListener('drop', e => {
  e.preventDefault();
  uploadInner.classList.remove('dragover');
  const file = e.dataTransfer.files[0];
  if (file) handleFileSelect(file);
});

uploadInner.addEventListener('click', () => {
  fileInput.click();
});

fileInput.addEventListener('change', e => {
  if (e.target.files[0]) handleFileSelect(e.target.files[0]);
});

function handleFileSelect(file) {
  const allowed = ['pdf', 'docx', 'doc', 'txt'];
  const ext = file.name.split('.').pop().toLowerCase();
  if (!allowed.includes(ext)) {
    showToast('Please upload a PDF, DOCX, or TXT file', 'error');
    return;
  }
  if (file.size > 10 * 1024 * 1024) {
    showToast('File size must be under 10MB', 'error');
    return;
  }
  selectedFile = file;
  $('fileName').textContent = file.name;
  $('fileSize').textContent = formatBytes(file.size);
  uploadInner.style.display = 'none';
  uploadPreview.style.display = 'block';
}

function clearFile() {
  selectedFile = null;
  fileInput.value = '';
  uploadInner.style.display = 'flex';
  uploadPreview.style.display = 'none';
}

// ─── JD Analysis ──────────────────────────────────────────────────────────────
async function analyzeJD() {
  if (!selectedFile) { showToast('Please select a file first', 'error'); return; }
  if (state.isLoading) return;

  state.isLoading = true;
  $('analyzeBtn').disabled = true;

  // Show loading overlay with animated steps
  $('analysisOverlay').style.display = 'flex';
  await animateLoadingSteps();

  try {
    const formData = new FormData();
    formData.append('file', selectedFile);

    const res = await fetch('/api/analyze-jd', {
      method: 'POST',
      body: formData,
    });

    const data = await res.json();

    if (!res.ok) {
      throw new Error(data.detail || 'Analysis failed');
    }

    state.sessionId = data.session_id;
    state.page = 0;
    state.candidates = [];
    state.filtered = [];

    // Render JD panel
    renderJDPanel(data.analysis);

    // Show dashboard
    $('heroSection').style.display = 'none';
    $('dashboard').style.display = 'block';
    $('sessionInfo').style.display = 'flex';

    $('analysisOverlay').style.display = 'none';

    showToast(data.message, 'success');

    // Auto-load first batch
    await loadMore();

  } catch (err) {
    console.error(err);
    $('analysisOverlay').style.display = 'none';
    showToast(err.message || 'Something went wrong', 'error');
  } finally {
    state.isLoading = false;
    $('analyzeBtn').disabled = false;
  }
}

async function animateLoadingSteps() {
  const steps = ['step1', 'step2', 'step3', 'step4'];
  const messages = [
    ['Parsing Job Description...', 'Reading your uploaded file'],
    ['Extracting Skills & Requirements...', 'Identifying key skills and experience'],
    ['Matching Candidate Profiles...', 'Searching across talent database'],
    ['Building Results Dashboard...', 'Preparing your candidate list'],
  ];

  for (let i = 0; i < steps.length; i++) {
    if (i > 0) $(steps[i - 1]).classList.replace('active', 'done');
    $(steps[i]).classList.add('active');
    $('loadingTitle').textContent = messages[i][0];
    $('loadingMsg').textContent = messages[i][1];
    await sleep(700);
  }
}

// ─── Load Candidates ──────────────────────────────────────────────────────────
async function loadMore() {
  if (!state.sessionId || state.isLoadingMore) return;

  state.isLoadingMore = true;
  const btn = $('loadMoreBtn');
  btn.disabled = true;
  btn.querySelector('.load-more-text').style.display = 'none';
  btn.querySelector('.load-more-spin').style.display = 'inline';

  try {
    const res = await fetch(
      `/api/search-candidates?session_id=${state.sessionId}&batch_size=500`
    );
    const data = await res.json();

    if (!res.ok) throw new Error(data.detail || 'Search failed');

    state.page = data.page;
    state.candidates = [...state.candidates, ...data.batch];

    applyFilters();
    updateStats();

    showToast(`Loaded ${data.batch_count} new candidates!`, 'success');

  } catch (err) {
    console.error(err);
    showToast('Failed to load candidates: ' + err.message, 'error');
  } finally {
    state.isLoadingMore = false;
    btn.disabled = false;
    btn.querySelector('.load-more-text').style.display = 'inline';
    btn.querySelector('.load-more-spin').style.display = 'none';
  }
}

// ─── Render JD Panel ──────────────────────────────────────────────────────────
function renderJDPanel(analysis) {
  const metaFields = [
    { label: 'Job Title', value: analysis.job_title },
    { label: 'Experience', value: analysis.experience_years || 'Not specified' },
    { label: 'Location', value: analysis.location || 'Not specified' },
    { label: 'Education', value: analysis.education || 'Not specified' },
    { label: 'Industry', value: analysis.industry || 'Technology' },
    { label: 'Type', value: analysis.employment_type || 'Full-Time' },
  ];

  $('jdMeta').innerHTML = metaFields.map(f => `
    <div class="jd-meta-row">
      <span class="jd-meta-label">${f.label}</span>
      <span class="jd-meta-value">${esc(f.value)}</span>
    </div>
  `).join('');

  const allTags = [
    ...(analysis.skills || []).slice(0, 12).map(s => `<span class="skill-tag">${esc(s)}</span>`),
    ...(analysis.keywords || []).slice(0, 8).map(k => `<span class="skill-tag cyan">${esc(k)}</span>`),
  ];

  $('jdSkills').innerHTML = allTags.join('');
}

// ─── Table Rendering ──────────────────────────────────────────────────────────
function applyFilters() {
  const query = $('filterInput').value.toLowerCase();
  const minScore = parseInt($('scoreFilter').value) || 0;

  let results = state.candidates.filter(c => {
    const matchesSearch = !query || [
      c.full_name, c.skills, c.current_company, c.location, c.headline
    ].some(v => v && v.toLowerCase().includes(query));

    const matchesScore = c.match_score >= minScore;
    return matchesSearch && matchesScore;
  });

  // Sort
  results.sort((a, b) => {
    let va = a[state.sortCol], vb = b[state.sortCol];
    if (state.sortCol === 'experience_years') {
      va = parseInt(va) || 0;
      vb = parseInt(vb) || 0;
    }
    if (typeof va === 'string') va = va.toLowerCase();
    if (typeof vb === 'string') vb = vb.toLowerCase();
    const cmp = va < vb ? -1 : va > vb ? 1 : 0;
    return state.sortDir === 'asc' ? cmp : -cmp;
  });

  state.filtered = results;
  renderTable(results);
  $('visibleCount').textContent = results.length.toLocaleString();
}

function renderTable(candidates) {
  const tbody = $('tableBody');

  if (!candidates.length) {
    tbody.innerHTML = '';
    $('tableEmpty').style.display = 'block';
    return;
  }

  $('tableEmpty').style.display = 'none';

  tbody.innerHTML = candidates.map((c, i) => {
    const skillsList = (c.skills || '').split(',').slice(0, 4);
    const matchClass = c.match_score >= 80 ? 'match-high' : c.match_score >= 60 ? 'match-mid' : 'match-low';

    return `<tr class="row-enter" style="animation-delay:${Math.min(i, 20) * 20}ms" onclick="openModal(${i})">
      <td class="td-num">${i + 1}</td>
      <td>
        <div class="candidate-name">${esc(c.full_name)}</div>
      </td>
      <td><span class="match-badge ${matchClass}">${c.match_score}%</span></td>
      <td><div class="headline-cell" title="${esc(c.headline)}">${esc(c.headline)}</div></td>
      <td style="white-space:nowrap;color:var(--text-muted)">${esc(c.experience_years)}</td>
      <td style="color:var(--text-muted);white-space:nowrap">${esc(c.current_company)}</td>
      <td>
        <div class="skills-cell">
          ${skillsList.map(s => `<span class="skill-mini">${esc(s.trim())}</span>`).join('')}
        </div>
      </td>
      <td class="location-cell">${esc(c.location)}</td>
      <td>
        <div class="contact-cell">
          <span class="contact-email" title="${esc(c.email)}">${esc(c.email)}</span>
          <span class="contact-phone">${esc(c.phone)}</span>
        </div>
      </td>
      <td class="edu-cell" title="${esc(c.education)}">${esc(c.education)}</td>
      <td>
        <a class="linkedin-link" href="${esc(c.linkedin_url)}" target="_blank" onclick="event.stopPropagation()">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"><path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 0 1-2.063-2.065 2.064 2.064 0 1 1 2.063 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/></svg>
          View
        </a>
      </td>
    </tr>`;
  }).join('');
}

function filterTable() {
  applyFilters();
}

function sortTable(col) {
  if (state.sortCol === col) {
    state.sortDir = state.sortDir === 'asc' ? 'desc' : 'asc';
  } else {
    state.sortCol = col;
    state.sortDir = 'desc';
  }
  applyFilters();
}

// ─── Stats ────────────────────────────────────────────────────────────────────
function updateStats() {
  const all = state.candidates;
  $('totalCount').textContent = all.length.toLocaleString();
  $('pageCount').textContent = state.page;

  if (all.length > 0) {
    const avg = Math.round(all.reduce((s, c) => s + c.match_score, 0) / all.length);
    const top = Math.max(...all.map(c => c.match_score));
    $('avgScore').textContent = avg + '%';
    $('topScore').textContent = top + '%';
  }
}

// ─── Modal ────────────────────────────────────────────────────────────────────
function openModal(idx) {
  const c = state.filtered[idx];
  if (!c) return;

  const initials = c.full_name.split(' ').map(n => n[0]).join('').slice(0, 2).toUpperCase();
  $('modalAvatar').textContent = initials;
  $('modalName').textContent = c.full_name;
  $('modalHeadline').textContent = c.headline;

  const matchClass = c.match_score >= 80 ? 'var(--green)' : c.match_score >= 60 ? 'var(--accent)' : 'var(--red)';
  $('modalScore').style.color = matchClass;
  $('modalScore').textContent = c.match_score + '%';

  const sections = [
    { label: '📋 Summary', value: c.summary },
    { label: '🏢 Current Company', value: c.current_company },
    { label: '📍 Location', value: c.location },
    { label: '⏱ Experience', value: c.experience_years },
    { label: '🎓 Education', value: c.education },
    { label: '🛠 Skills', value: c.skills },
    { label: '📧 Email', value: `<a href="mailto:${esc(c.email)}" style="color:var(--accent-2)">${esc(c.email)}</a>` },
    { label: '📞 Phone', value: c.phone },
    {
      label: '🔗 LinkedIn',
      value: `<a href="${esc(c.linkedin_url)}" target="_blank" style="color:var(--accent-2)">${esc(c.linkedin_url)}</a>`
    },
  ];

  $('modalBody').innerHTML = sections.map(s => `
    <div class="modal-section">
      <div class="modal-section-label">${s.label}</div>
      <div class="modal-section-value">${s.value}</div>
    </div>
  `).join('');

  $('modalOverlay').style.display = 'flex';
}

function closeModal() {
  $('modalOverlay').style.display = 'none';
}

document.addEventListener('keydown', e => {
  if (e.key === 'Escape') closeModal();
});

// ─── Export ───────────────────────────────────────────────────────────────────
async function exportData(format) {
  if (!state.sessionId) { showToast('No active session', 'error'); return; }
  if (!state.candidates.length) { showToast('No candidates to export', 'error'); return; }

  showToast(`Preparing ${format.toUpperCase()} export...`);

  try {
    const res = await fetch(
      `/api/export?session_id=${state.sessionId}&format=${format}`
    );

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail);
    }

    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `candidates_${Date.now()}.${format}`;
    a.click();
    URL.revokeObjectURL(url);

    showToast(`${state.candidates.length} candidates exported successfully!`, 'success');
  } catch (err) {
    showToast('Export failed: ' + err.message, 'error');
  }
}

// ─── Navigation ───────────────────────────────────────────────────────────────
function startNew() {
  state.sessionId = null;
  state.candidates = [];
  state.filtered = [];
  state.page = 0;
  selectedFile = null;
  fileInput.value = '';

  $('heroSection').style.display = 'flex';
  $('dashboard').style.display = 'none';
  $('sessionInfo').style.display = 'none';
  uploadInner.style.display = 'flex';
  uploadPreview.style.display = 'none';
  $('tableBody').innerHTML = '';
  $('totalCount').textContent = '0';
  $('avgScore').textContent = '—';
  $('topScore').textContent = '—';
  $('pageCount').textContent = '0';
  $('filterInput').value = '';
  $('scoreFilter').value = '';

  window.scrollTo({ top: 0, behavior: 'smooth' });
}

// ─── Utilities ────────────────────────────────────────────────────────────────
function esc(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

function formatBytes(bytes) {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
  return (bytes / 1024 / 1024).toFixed(1) + ' MB';
}

function sleep(ms) {
  return new Promise(r => setTimeout(r, ms));
}

let toastTimer;
function showToast(message, type = '') {
  const toast = $('toast');
  toast.textContent = message;
  toast.className = `toast show ${type}`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => {
    toast.classList.remove('show');
  }, 3500);
}
