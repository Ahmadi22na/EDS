const API = '/api';
let scheduleData = [];
let courses = [];
let currentStats = {};

const STEPS = [
  { id: 'courses',  label: '1. Upload Courses', page: 'upload',   check: (s) => s.total_courses > 0 },
  { id: 'labs',     label: '2. Upload Labs',    page: 'upload',   check: (s) => s.total_labs > 0 },
  { id: 'macro',    label: '3. Generate Days',  page: 'macro',    check: (s) => s.total_sessions > 0 },
  { id: 'students', label: '4. Upload Students',page: 'students', check: (s) => s.total_students > 0 },
  { id: 'micro',    label: '5. Micro Schedule', page: 'micro',    check: (s) => s.total_assignments > 0 },
  { id: 'export',   label: '6. Export',         page: 'export',   check: (s) => s.total_assignments > 0 }
];

// Mapping pages to the index in STEPS that must be completed to access the page
const PAGE_PREREQS = {
  'upload': 0,    // Always available
  'macro': 2,     // Needs labs (Step 1) done
  'students': 3,  // Needs macro (Step 2) done
  'micro': 4,     // Needs students (Step 3) done
  'schedule': 5,  // Needs micro (Step 4) done
  'export': 5     // Needs micro (Step 4) done
};

// == Navigation ================================================================
function initNavigation() {
  document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', () => {
      if (item.classList.contains('disabled')) {
        toast('This section is locked. Complete previous steps first.', 'warn');
        return;
      }
      navigateToPage(item.dataset.page);
    });
  });
}

function navigateToPage(pageId) {
  document.querySelectorAll('.nav-item').forEach(n => {
    n.classList.toggle('active', n.dataset.page === pageId);
  });
  document.querySelectorAll('.page').forEach(p => {
    p.classList.toggle('active', p.id === 'page-' + pageId);
  });

  if (pageId === 'schedule') loadSchedule();
  if (pageId === 'students' || pageId === 'micro') loadCourseSelects();
}

function updateNavigation(stats) {
  currentStats = stats;
  let firstIncomplete = -1;
  const stepStates = STEPS.map((step, index) => {
    const done = step.check(stats);
    if (!done && firstIncomplete === -1) firstIncomplete = index;
    return { ...step, done };
  });

  // reachableStepIndex is the index of the first step that is NOT done.
  // Any step with index <= reachableStepIndex is "current" or "past".
  const reachableStepIndex = firstIncomplete === -1 ? STEPS.length : firstIncomplete;

  // Update Stepper
  const stepper = document.getElementById('global-stepper');
  if (stepper) {
    stepper.innerHTML = STEPS.map((step, index) => {
      let cls = 'step';
      const isDone = stepStates[index].done;
      const isReachable = index <= reachableStepIndex;
      const currentPageId = document.querySelector('.page.active')?.id.replace('page-', '');
      
      if (isDone) cls += ' done';
      if (step.page === currentPageId) cls += ' active';
      if (!isReachable && !isDone) cls += ' disabled';

      return `<div class="${cls}" onclick="handleStepClick(${index}, ${isReachable || isDone})">${step.label}</div>`;
    }).join('');
  }

  // Update Sidebar
  document.querySelectorAll('.nav-item').forEach(item => {
    const page = item.dataset.page;
    const prereqIndex = PAGE_PREREQS[page];
    
    // A page is available if all steps BEFORE its required step are done.
    // e.g. macro (prereq 2) needs STEPS[0] and STEPS[1] to be done.
    const isAvailable = prereqIndex === 0 || STEPS.slice(0, prereqIndex).every(s => s.check(stats));
    
    item.classList.toggle('disabled', !isAvailable);
  });
}

function handleStepClick(index, allowed) {
  if (!allowed) {
    toast('Please complete previous steps first.', 'warn');
    return;
  }
  navigateToPage(STEPS[index].page);
}

// == Toast =====================================================================
function toast(msg, type='info') {
  const container = document.getElementById('toast-container');
  if (!container) return;
  const el = document.createElement('div');
  el.className = `toast toast-${type}`;
  const icons = {info:'ℹ️', success:'✅', error:'❌', warn: '⚠️'};
  el.innerHTML = `<span>${icons[type]||'ℹ️'}</span><span>${msg}</span>`;
  container.appendChild(el);
  setTimeout(() => el.remove(), 4500);
}

// == Stats header ==============================================================
async function refreshStats() {
  try {
    const r = await fetch(`${API}/stats`);
    const d = await r.json();
    document.getElementById('h-courses').textContent   = d.total_courses    ?? '–';
    document.getElementById('h-sessions').textContent  = d.total_sessions   ?? '–';
    document.getElementById('h-students').textContent  = d.total_students   ?? '–';
    document.getElementById('h-assigned').textContent  = d.total_assignments ?? '–';

    const statsGrid = document.getElementById('stats-grid');
    if (statsGrid) {
        statsGrid.innerHTML = `
        <div class="stat-card"><div class="num">${d.total_courses}</div><div class="lbl">Courses</div></div>
        <div class="stat-card"><div class="num">${d.scheduled_courses}</div><div class="lbl">Scheduled</div></div>
        <div class="stat-card"><div class="num">${d.total_sessions}</div><div class="lbl">Sessions</div></div>
        <div class="stat-card"><div class="num">${d.micro_done_sessions}</div><div class="lbl">Micro Done</div></div>
        <div class="stat-card"><div class="num">${d.total_students}</div><div class="lbl">Students</div></div>
        <div class="stat-card"><div class="num">${d.total_assignments}</div><div class="lbl">Assigned</div></div>
        `;
    }
    updateNavigation(d);
  } catch(e) {
      console.error('Stats refresh failed', e);
  }
}

// == File upload helpers =======================================================
function handleUpload(type, input) {
  const name = input.files[0]?.name || '';
  const infoEl = document.getElementById(`file-name-${type}`);
  if (infoEl) {
    if (name) {
      infoEl.textContent = `📄 Selected: ${name}`;
      infoEl.style.display = 'block';
    } else {
      infoEl.style.display = 'none';
    }
  }
}

async function triggerUpload(type, btn) {
  const input = document.getElementById(`file-${type}`);
  if (!input.files.length) { toast('Please select a file first.', 'error'); return; }
  
  const originalHtml = btn.innerHTML;
  btn.disabled = true;
  btn.innerHTML = '<span class="loader"></span> Uploading…';

  const fd = new FormData();
  fd.append('file', input.files[0]);
  const endpoint = type === 'courses' ? '/upload-courses' : '/upload-labs';
  try {
    const r = await fetch(`${API}${endpoint}`, { method: 'POST', body: fd });
    const d = await r.json();
    if (!r.ok) { toast(d.error || 'Upload failed', 'error'); return; }
    toast(d.message, 'success');
    const statusEl = document.getElementById(`${type}-status`);
    if (statusEl) statusEl.innerHTML = `<span class="badge-ok">✓ Loaded</span>`;
    
    const resultEl = document.getElementById(`${type}-result`);
    if (resultEl) {
        const items = d.courses || d.labs || [];
        resultEl.innerHTML = items.length
        ? `<div style="font-size:.8rem;color:var(--muted);">${items.length} records stored.</div>` : '';
    }
    refreshStats();
  } catch(e) { toast('Network error: ' + e.message, 'error'); }
  finally {
    btn.disabled = false;
    btn.innerHTML = originalHtml;
  }
}

// == Macro scheduling ==========================================================
async function runMacro() {
  const btn = document.getElementById('btn-macro');
  btn.disabled = true;
  btn.innerHTML = '<span class="loader"></span> Scheduling…';
  try {
    const r = await fetch(`${API}/generate-days`, {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({})
    });
    const d = await r.json();
    if (!r.ok) { 
      toast(d.error || 'Failed', 'error');
      document.getElementById('macro-result').innerHTML = `<div class="card" style="border-color:var(--danger);"><div style="color:var(--danger);font-weight:700;">❌ Error</div><p>${d.error}</p></div>`;
      return;
    }
    toast(d.message, 'success');
    const rows = d.sessions.map(s => `
      <tr>
        <td><code>${s.course_code}</code></td>
        <td>${s.course_name}</td>
        <td>${s.lab_name} (${s.lab_number})</td>
        <td>${s.date}</td>
        <td>${s.day_name}</td>
        <td>${s.slot_start} – ${s.slot_end}</td>
        <td><span class="badge-ok">${s.students_assigned} students</span></td>
      </tr>`).join('');
    document.getElementById('macro-result').innerHTML = `
      <div class="card">
        <div class="card-title">📅 Generated Sessions (${d.sessions.length})</div>
        <div class="table-wrap">
          <table><thead><tr><th>Code</th><th>Course</th><th>Lab</th><th>Date</th><th>Day</th><th>Time</th><th>Students</th></tr></thead>
          <tbody>${rows}</tbody></table>
        </div>
      </div>`;
    refreshStats();
  } catch(e) { toast('Network error: ' + e.message, 'error'); }
  finally { btn.disabled = false; btn.innerHTML = '▶ Generate Exam Days'; }
}

// == Course selects ============================================================
async function loadCourseSelects() {
  try {
    const r = await fetch(`${API}/courses`);
    courses = await r.json();
    ['student-course-select','micro-course-select'].forEach(id => {
      const sel = document.getElementById(id);
      if (sel) {
        sel.innerHTML = '<option value="">— select a course —</option>' +
          courses.map(c => `<option value="${c.id}">${c.course_code} — ${c.course_name}</option>`).join('');
      }
    });
  } catch(e) {}
}

const studentCourseSelect = document.getElementById('student-course-select');
if (studentCourseSelect) {
    studentCourseSelect.addEventListener('change', function() {
        const card = document.getElementById('student-upload-card');
        if (this.value) {
          card.style.display = 'block';
          const c = courses.find(x => x.id == this.value);
          document.getElementById('selected-course-name').textContent = c ? `${c.course_name} (${c.course_code})` : '';
        } else { card.style.display = 'none'; }
      });
}

// == Upload students ===========================================================
async function uploadStudents(btn) {
  const courseId = document.getElementById('student-course-select').value;
  const input = document.getElementById('file-students');
  if (!courseId) { toast('Select a course first.', 'error'); return; }
  if (!input.files.length) { toast('Select a student file first.', 'error'); return; }

  const originalHtml = btn.innerHTML;
  btn.disabled = true;
  btn.innerHTML = '<span class="loader"></span> Uploading…';

  const fd = new FormData();
  fd.append('file', input.files[0]);
  try {
    const r = await fetch(`${API}/upload-students/${courseId}`, { method: 'POST', body: fd });
    const d = await r.json();
    if (!r.ok) { toast(d.error, 'error'); return; }
    toast(d.message, 'success');
    document.getElementById('students-result').innerHTML =
      `<span class="badge-ok">✓ ${d.count} students stored</span>`;
    refreshStats();
  } catch(e) { toast('Network error: ' + e.message, 'error'); }
  finally {
    btn.disabled = false;
    btn.innerHTML = originalHtml;
  }
}

// == Micro scheduling ==========================================================
async function runFullMicro(btn) {
  const originalHtml = btn.innerHTML;
  btn.disabled = true;
  btn.innerHTML = '<span class="loader"></span> Running…';
  const randomize = document.getElementById('randomize-cb').checked;
  const el = document.getElementById('micro-result');
  el.innerHTML = '<div class="card"><span class="loader" style="border-color:rgba(0,0,0,.2);border-top-color:var(--accent);"></span> Running micro scheduler…</div>';
  try {
    const r = await fetch(`${API}/schedule/full`, {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({ randomize })
    });
    const d = await r.json();
    if (!r.ok) { toast(d.error, 'error'); el.innerHTML = `<div class="card" style="border-color:var(--danger);">${d.error}</div>`; return; }
    const ok = d.result.success.map(s => `<tr><td><code>${s.course_code}</code></td><td><span class="badge-ok">${s.assigned} assigned</span></td></tr>`).join('');
    const fail = d.result.failed.map(s => `<tr><td><code>${s.course_code}</code></td><td><span class="badge-err">${s.reason}</span></td></tr>`).join('');
    el.innerHTML = `<div class="card"><div class="card-title">Micro Scheduling Results</div>
      <div class="table-wrap"><table><thead><tr><th>Course</th><th>Status</th></tr></thead>
      <tbody>${ok}${fail}</tbody></table></div></div>`;
    toast(d.message, 'success');
    refreshStats();
  } catch(e) { toast('Network error', 'error'); }
  finally {
    btn.disabled = false;
    btn.innerHTML = originalHtml;
  }
}

async function runMicroCourse(btn) {
  const courseId = document.getElementById('micro-course-select').value;
  if (!courseId) { toast('Select a course.', 'error'); return; }

  const originalHtml = btn.innerHTML;
  btn.disabled = true;
  btn.innerHTML = '<span class="loader"></span> Running…';

  const randomize = document.getElementById('randomize-cb').checked;
  try {
    const r = await fetch(`${API}/schedule/micro/${courseId}`, {
      method: 'POST', headers: {'Content-Type':'application/json'},
      body: JSON.stringify({ randomize })
    });
    const d = await r.json();
    if (!r.ok) { toast(d.error, 'error'); return; }
    toast(d.message, 'success');
    document.getElementById('micro-result').innerHTML =
      `<div class="card"><span class="badge-ok">✓ ${d.assigned_count} students assigned</span></div>`;
    refreshStats();
  } catch(e) { toast('Network error', 'error'); }
  finally {
    btn.disabled = false;
    btn.innerHTML = originalHtml;
  }
}

// == Schedule view =============================================================
async function loadSchedule() {
  try {
    const r = await fetch(`${API}/schedule`);
    const d = await r.json();
    scheduleData = d.schedule || [];
    renderSchedule(scheduleData);
    refreshStats();
  } catch(e) { toast('Failed to load schedule.', 'error'); }
}

function renderSchedule(rows) {
  const wrap = document.getElementById('schedule-table-wrap');
  if (!wrap) return;
  const countEl = document.getElementById('schedule-count');
  if (countEl) countEl.textContent = `Showing ${rows.length} records`;
  
  if (!rows.length) {
    wrap.innerHTML = '<div class="empty-state"><div class="empty-icon">📋</div><p>No schedule data. Run micro scheduling first.</p></div>';
    return;
  }
  const trs = rows.map((r, i) => `
    <tr>
      <td>${r.student_name}</td>
      <td><code>${r.student_id}</code></td>
      <td><code>${r.course_code}</code></td>
      <td>${r.section_number}</td>
      <td>${r.lab_name}</td>
      <td><code>${r.lab_number}</code></td>
      <td>${r.device_number}</td>
      <td>${r.date}</td>
      <td>${r.day_name}</td>
      <td>${r.start_time} – ${r.end_time}</td>
    </tr>`).join('');
  wrap.innerHTML = `<table>
    <thead><tr>
      <th>Student Name</th><th>Student ID</th><th>Course</th><th>Section</th>
      <th>Lab Name</th><th>Lab No.</th><th>Device #</th><th>Date</th><th>Day</th><th>Time</th>
    </tr></thead>
    <tbody>${trs}</tbody>
  </table>`;
}

function filterSchedule() {
  const cc = document.getElementById('filter-course').value.trim().toUpperCase();
  const ln = document.getElementById('filter-lab').value.trim();
  const dt = document.getElementById('filter-date').value.trim();
  const filtered = scheduleData.filter(r =>
    (!cc || r.course_code.includes(cc)) &&
    (!ln || r.lab_number.includes(ln)) &&
    (!dt || r.date.includes(dt))
  );
  renderSchedule(filtered);
}

// == Export ====================================================================
async function exportFile(url, filename, btn) {
  const originalHtml = btn.innerHTML;
  btn.disabled = true;
  btn.innerHTML = '<span class="loader"></span> Exporting…';
  try {
    const r = await fetch(API.replace('/api','') + url);
    if (!r.ok) { const d = await r.json(); toast(d.error, 'error'); return; }
    const blob = await r.blob();
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    a.click();
    toast(`Downloading ${filename}…`, 'success');
  } catch(e) { toast('Export failed: ' + e.message, 'error'); }
  finally {
    btn.disabled = false;
    btn.innerHTML = originalHtml;
  }
}

// == Reset ====================================================================
async function confirmReset() {
  const result = await Swal.fire({
    title: 'Are you sure?',
    text: "This will delete all the current progress.",
    icon: 'warning',
    showCancelButton: true,
    confirmButtonColor: '#e05c5c',
    cancelButtonColor: '#6b7c93',
    confirmButtonText: 'Yes, reset it!',
    cancelButtonText: 'No, keep it'
  });

  if (!result.isConfirmed) return;
  
  try {
    const r = await fetch(`${API}/reset`, { method: 'POST' });
    const d = await r.json();
    if (!r.ok) { 
      Swal.fire('Error!', d.error || 'Reset failed', 'error');
      return; 
    }
    
    Swal.fire(
      'Reset!',
      'All progress has been deleted.',
      'success'
    );
    
    // Reset UI state
    document.querySelectorAll('.badge-ok, .badge-warn, .badge-err').forEach(el => el.remove());
    ['courses-result', 'labs-result', 'macro-result', 'students-result', 'micro-result'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.innerHTML = '';
    });
    
    const tableWrap = document.getElementById('schedule-table-wrap');
    if (tableWrap) {
        tableWrap.innerHTML = '<div class="empty-state"><div class="empty-icon">📋</div><p>No schedule data yet.</p></div>';
    }
    
    // Navigate to first step
    navigateToPage('upload');
    
    // Refresh stats (will update navigation locks)
    await refreshStats();
    
  } catch(e) {
    Swal.fire('Error!', 'Network error: ' + e.message, 'error');
  }
}

// == Init ======================================================================
document.addEventListener('DOMContentLoaded', () => {
  initNavigation();
  refreshStats();
  setInterval(refreshStats, 10000);
});
