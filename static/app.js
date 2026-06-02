/* Token Economy Tracker — dashboard JS */

const PALETTE = [
  '#6c63ff','#00d4aa','#ffd166','#ff6b6b','#a29bfe',
  '#00b4d8','#f9c74f','#f07167','#43aa8b','#577590',
];

let dailyChart = null, modelChart = null, deptChart = null, projChart = null;
let currentPage = 0;
const PAGE_SIZE = 20;

// ── Helpers ──────────────────────────────────────────────────────────────────

const $ = id => document.getElementById(id);
const fmt = n => n == null ? '—' : `$${Number(n).toFixed(4)}`;
const fmtBig = n => n == null ? '—' : `$${Number(n).toFixed(2)}`;
const fmtInt = n => n == null ? '—' : Number(n).toLocaleString();

async function api(path) {
  const r = await fetch(path);
  if (!r.ok) throw new Error(`API error ${r.status}`);
  return r.json();
}

// ── KPI cards ────────────────────────────────────────────────────────────────

async function loadStats() {
  const s = await api('/api/stats');
  $('kpiTotalCost').querySelector('.kpi-value').textContent  = fmtBig(s.total_cost_usd);
  $('kpiTotalTokens').querySelector('.kpi-value').textContent = fmtInt(s.total_tokens);
  $('kpiEvents').querySelector('.kpi-value').textContent      = fmtInt(s.total_events);
  $('kpiAvgCost').querySelector('.kpi-value').textContent     = fmt(s.avg_cost_per_event);
  $('kpiROI').querySelector('.kpi-value').textContent         =
    s.roi_ratio != null ? `${s.roi_ratio}×` : '—';
  $('kpiNetROI').querySelector('.kpi-value').textContent      = fmtBig(s.net_roi_usd);
}

// ── Daily chart ───────────────────────────────────────────────────────────────

async function loadDaily(days = 30) {
  const rows = await api(`/api/stats/daily?days=${days}`);
  const labels = rows.map(r => r.day);
  const costs  = rows.map(r => +(r.cost_usd || 0).toFixed(6));

  const ctx = $('chartDaily').getContext('2d');
  if (dailyChart) dailyChart.destroy();

  dailyChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: 'Spend (USD)',
        data: costs,
        backgroundColor: 'rgba(108,99,255,0.55)',
        borderColor: '#6c63ff',
        borderWidth: 1,
        borderRadius: 4,
      }],
    },
    options: chartDefaults({ yPrefix: '$' }),
  });
}

// ── Donut charts ─────────────────────────────────────────────────────────────

async function loadModelChart() {
  const rows = await api('/api/stats/by-model');
  modelChart = makeDoughnut('chartModel', rows, 'model_display_name', modelChart);
}

async function loadDeptChart() {
  const rows = await api('/api/stats/by-department');
  deptChart = makeDoughnut('chartDept', rows, 'department', deptChart);
}

async function loadProjectChart() {
  const rows = await api('/api/stats/by-project');
  projChart = makeDoughnut('chartProject', rows, 'project', projChart);
}

function makeDoughnut(canvasId, rows, labelKey, existing) {
  const labels = rows.map(r => r[labelKey]);
  const costs  = rows.map(r => +(r.cost_usd || 0).toFixed(6));
  if (existing) existing.destroy();
  const ctx = $(canvasId).getContext('2d');
  return new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels,
      datasets: [{
        data: costs,
        backgroundColor: PALETTE.slice(0, labels.length),
        borderWidth: 2,
        borderColor: '#1a1d27',
      }],
    },
    options: {
      plugins: {
        legend: { position: 'bottom', labels: { color: '#8892a4', boxWidth: 12, font: { size: 11 } } },
        tooltip: {
          callbacks: {
            label: ctx => ` $${ctx.parsed.toFixed(6)}`,
          },
        },
      },
      cutout: '62%',
    },
  });
}

// ── Events table ──────────────────────────────────────────────────────────────

async function loadEvents() {
  const dept  = $('filterDept').value.trim();
  const proj  = $('filterProject').value.trim();
  const etype = $('filterEventType').value;

  const params = new URLSearchParams({
    limit: PAGE_SIZE,
    offset: currentPage * PAGE_SIZE,
    ...(dept  && { department: dept }),
    ...(proj  && { project: proj }),
    ...(etype && { event_type: etype }),
  });

  const events = await api(`/api/usage?${params}`);
  const tbody = $('eventsBody');
  tbody.innerHTML = '';

  events.forEach(e => {
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td>${e.timestamp ? e.timestamp.slice(0, 19).replace('T', ' ') : '—'}</td>
      <td><span class="tag-model">${e.model_display_name || e.model}</span></td>
      <td><span class="tag-type">${e.event_type || 'prompt'}</span></td>
      <td>${e.department || '—'}</td>
      <td>${e.project || '—'}</td>
      <td title="${e.description || ''}">${truncate(e.description, 35)}</td>
      <td>${fmtInt(e.total_tokens)}</td>
      <td class="cost-cell">${fmt(e.total_cost_usd)}</td>
      <td class="roi-cell">${e.roi_value_usd != null ? fmt(e.roi_value_usd) : '—'}</td>
    `;
    tbody.appendChild(tr);
  });

  $('btnPrev').disabled = currentPage === 0;
  $('btnNext').disabled = events.length < PAGE_SIZE;
  $('pageInfo').textContent = `Page ${currentPage + 1}`;
}

function truncate(str, n) {
  if (!str) return '—';
  return str.length > n ? str.slice(0, n) + '…' : str;
}

// ── Chart defaults ────────────────────────────────────────────────────────────

function chartDefaults({ yPrefix = '' } = {}) {
  return {
    responsive: true,
    plugins: {
      legend: { display: false },
      tooltip: {
        callbacks: {
          label: ctx => ` ${yPrefix}${ctx.parsed.y?.toFixed(6) ?? ctx.parsed}`,
        },
      },
    },
    scales: {
      x: { ticks: { color: '#8892a4', maxTicksLimit: 10, font: { size: 11 } }, grid: { color: '#2a2e3e' } },
      y: { ticks: { color: '#8892a4', font: { size: 11 }, callback: v => `${yPrefix}${v}` }, grid: { color: '#2a2e3e' } },
    },
  };
}

// ── Log event modal ───────────────────────────────────────────────────────────

$('btnLogEvent').addEventListener('click', () => $('modal').classList.remove('hidden'));
$('btnCancel').addEventListener('click', () => $('modal').classList.add('hidden'));
$('modal').addEventListener('click', e => { if (e.target === $('modal')) $('modal').classList.add('hidden'); });

// Live cost preview
const previewFields = ['model','input_tokens','output_tokens','cache_read_tokens','cache_write_tokens'];
previewFields.forEach(name => {
  const el = document.querySelector(`[name="${name}"]`);
  if (el) el.addEventListener('input', updateCostPreview);
});

async function updateCostPreview() {
  const form = document.getElementById('logForm');
  const fd = new FormData(form);
  const params = new URLSearchParams({
    model: fd.get('model') || 'claude-sonnet-4-6',
    input_tokens: fd.get('input_tokens') || 0,
    output_tokens: fd.get('output_tokens') || 0,
    cache_read_tokens: fd.get('cache_read_tokens') || 0,
    cache_write_tokens: fd.get('cache_write_tokens') || 0,
  });
  try {
    const c = await api(`/api/pricing/estimate?${params}`);
    $('costPreview').textContent =
      `Estimated cost: $${c.total_cost_usd.toFixed(8)} USD  `
      + `(in: $${c.input_cost_usd.toFixed(8)}  out: $${c.output_cost_usd.toFixed(8)}  cache: $${(c.cache_read_cost_usd + c.cache_write_cost_usd).toFixed(8)})`;
  } catch {
    $('costPreview').textContent = '';
  }
}

$('logForm').addEventListener('submit', async e => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const body = Object.fromEntries(fd.entries());
  ['input_tokens','output_tokens','cache_read_tokens','cache_write_tokens'].forEach(k => {
    body[k] = parseInt(body[k] || '0', 10);
  });
  if (body.roi_value_usd) body.roi_value_usd = parseFloat(body.roi_value_usd);
  else delete body.roi_value_usd;

  await fetch('/api/track', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  $('modal').classList.add('hidden');
  e.target.reset();
  $('costPreview').textContent = '';
  await Promise.all([loadStats(), loadDaily(+$('daysSelect').value), loadModelChart(), loadDeptChart(), loadProjectChart(), loadEvents()]);
});

// ── Pagination ────────────────────────────────────────────────────────────────

$('btnPrev').addEventListener('click', () => { currentPage--; loadEvents(); });
$('btnNext').addEventListener('click', () => { currentPage++; loadEvents(); });
$('btnFilter').addEventListener('click', () => { currentPage = 0; loadEvents(); });

// ── Daily range selector ──────────────────────────────────────────────────────

$('daysSelect').addEventListener('change', e => loadDaily(+e.target.value));

// ── Export ────────────────────────────────────────────────────────────────────

$('btnExport').addEventListener('click', () => { window.location = '/api/export/csv'; });

// ── Boot ──────────────────────────────────────────────────────────────────────

(async function init() {
  await Promise.all([
    loadStats(),
    loadDaily(30),
    loadModelChart(),
    loadDeptChart(),
    loadProjectChart(),
    loadEvents(),
  ]);
})();
