"""
Cerberus Live Dashboard — Single Page HTML
==========================================
A beautiful, real-time analytics dashboard served at GET /.
Auto-refreshes every 3 seconds by polling /api/dashboard-data.
"""

DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>🔱 Project Cerberus — Live Dashboard</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet"/>
  <style>
    :root {
      --bg: #09090b;
      --surface: #111113;
      --surface2: #1a1a1f;
      --border: #27272a;
      --primary: #7c3aed;
      --primary-glow: rgba(124, 58, 237, 0.4);
      --accent: #06b6d4;
      --green: #22c55e;
      --yellow: #eab308;
      --red: #ef4444;
      --text: #fafafa;
      --muted: #71717a;
      --card-radius: 16px;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: 'Inter', sans-serif;
      background: var(--bg);
      color: var(--text);
      min-height: 100vh;
      padding: 24px;
    }

    /* ── Header ───────────────────────────────────────── */
    .header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 32px;
    }
    .logo {
      display: flex;
      align-items: center;
      gap: 12px;
    }
    .logo-icon {
      font-size: 36px;
      filter: drop-shadow(0 0 12px var(--primary-glow));
    }
    .logo-text h1 {
      font-size: 22px;
      font-weight: 800;
      background: linear-gradient(135deg, #a78bfa, #06b6d4);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      background-clip: text;
    }
    .logo-text p {
      font-size: 12px;
      color: var(--muted);
      font-weight: 400;
    }
    .status-pill {
      display: flex;
      align-items: center;
      gap: 8px;
      background: var(--surface2);
      border: 1px solid var(--border);
      border-radius: 100px;
      padding: 8px 16px;
      font-size: 13px;
      font-weight: 500;
    }
    .status-dot {
      width: 8px; height: 8px;
      border-radius: 50%;
      background: var(--green);
      animation: pulse 2s ease-in-out infinite;
    }
    @keyframes pulse {
      0%, 100% { opacity: 1; box-shadow: 0 0 0 0 rgba(34, 197, 94, 0.4); }
      50% { opacity: 0.8; box-shadow: 0 0 0 6px rgba(34, 197, 94, 0); }
    }

    /* ── Stat Cards ──────────────────────────────────── */
    .stats-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 16px;
      margin-bottom: 24px;
    }
    .stat-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--card-radius);
      padding: 24px;
      position: relative;
      overflow: hidden;
      transition: border-color 0.3s, transform 0.2s;
    }
    .stat-card:hover { border-color: var(--primary); transform: translateY(-2px); }
    .stat-card::before {
      content: '';
      position: absolute;
      top: 0; left: 0; right: 0;
      height: 2px;
    }
    .stat-card.green::before { background: linear-gradient(90deg, var(--green), transparent); }
    .stat-card.purple::before { background: linear-gradient(90deg, var(--primary), transparent); }
    .stat-card.cyan::before { background: linear-gradient(90deg, var(--accent), transparent); }
    .stat-card.yellow::before { background: linear-gradient(90deg, var(--yellow), transparent); }
    .stat-label {
      font-size: 12px;
      color: var(--muted);
      font-weight: 500;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      margin-bottom: 12px;
    }
    .stat-value {
      font-size: 36px;
      font-weight: 800;
      line-height: 1;
      margin-bottom: 8px;
    }
    .stat-card.green .stat-value { color: var(--green); }
    .stat-card.purple .stat-value { color: #a78bfa; }
    .stat-card.cyan .stat-value { color: var(--accent); }
    .stat-card.yellow .stat-value { color: var(--yellow); }
    .stat-sub { font-size: 12px; color: var(--muted); }

    /* ── Source Breakdown ────────────────────────────── */
    .breakdown-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--card-radius);
      padding: 24px;
      margin-bottom: 24px;
    }
    .section-title {
      font-size: 14px;
      font-weight: 600;
      color: var(--muted);
      text-transform: uppercase;
      letter-spacing: 0.08em;
      margin-bottom: 16px;
    }
    .breakdown-bars { display: flex; flex-direction: column; gap: 10px; }
    .breakdown-row {
      display: flex;
      align-items: center;
      gap: 12px;
    }
    .breakdown-label {
      font-size: 13px;
      font-weight: 500;
      width: 80px;
      text-transform: capitalize;
    }
    .bar-track {
      flex: 1;
      height: 8px;
      background: var(--surface2);
      border-radius: 100px;
      overflow: hidden;
    }
    .bar-fill {
      height: 100%;
      border-radius: 100px;
      transition: width 0.6s cubic-bezier(.25,.8,.25,1);
    }
    .bar-fill.exact   { background: linear-gradient(90deg, #22c55e, #16a34a); }
    .bar-fill.semantic { background: linear-gradient(90deg, #06b6d4, #0891b2); }
    .bar-fill.tweak   { background: linear-gradient(90deg, #eab308, #ca8a04); }
    .bar-fill.llm     { background: linear-gradient(90deg, #ef4444, #dc2626); }
    .bar-count {
      font-size: 13px;
      color: var(--muted);
      width: 40px;
      text-align: right;
    }

    /* ── Request Table ───────────────────────────────── */
    .table-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--card-radius);
      overflow: hidden;
    }
    .table-header {
      padding: 20px 24px;
      border-bottom: 1px solid var(--border);
    }
    table { width: 100%; border-collapse: collapse; }
    thead th {
      text-align: left;
      padding: 12px 16px;
      font-size: 11px;
      font-weight: 600;
      color: var(--muted);
      text-transform: uppercase;
      letter-spacing: 0.08em;
      background: var(--surface2);
      border-bottom: 1px solid var(--border);
    }
    tbody tr {
      border-bottom: 1px solid var(--border);
      transition: background 0.15s;
    }
    tbody tr:last-child { border-bottom: none; }
    tbody tr:hover { background: var(--surface2); }
    tbody td {
      padding: 14px 16px;
      font-size: 13px;
      vertical-align: middle;
    }
    .source-badge {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 3px 10px;
      border-radius: 100px;
      font-size: 11px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.06em;
    }
    .source-badge.exact   { background: rgba(34,197,94,0.15); color: #4ade80; }
    .source-badge.semantic { background: rgba(6,182,212,0.15); color: #22d3ee; }
    .source-badge.tweak   { background: rgba(234,179,8,0.15);  color: #facc15; }
    .source-badge.llm     { background: rgba(239,68,68,0.15);  color: #f87171; }
    .prompt-text {
      max-width: 320px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      color: var(--muted);
      font-size: 12px;
    }
    .latency-chip {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 6px;
      font-size: 12px;
      font-weight: 500;
    }
    .latency-fast  { background: rgba(34,197,94,0.1);  color: #4ade80; }
    .latency-mid   { background: rgba(234,179,8,0.1);  color: #facc15; }
    .latency-slow  { background: rgba(239,68,68,0.1);  color: #f87171; }

    /* ── Demo box ────────────────────────────────────── */
    .demo-card {
      background: linear-gradient(135deg, rgba(124,58,237,0.1), rgba(6,182,212,0.05));
      border: 1px solid rgba(124,58,237,0.3);
      border-radius: var(--card-radius);
      padding: 24px;
      margin-bottom: 24px;
    }
    .demo-card h3 { font-size: 15px; font-weight: 600; margin-bottom: 8px; }
    .demo-card p  { font-size: 13px; color: var(--muted); margin-bottom: 16px; }
    .code-block {
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px 16px;
      font-family: 'Courier New', monospace;
      font-size: 12px;
      color: #a78bfa;
      overflow-x: auto;
      white-space: pre;
    }

    /* ── Empty state ─────────────────────────────────── */
    .empty-state {
      text-align: center;
      padding: 48px 24px;
      color: var(--muted);
    }
    .empty-state .emoji { font-size: 48px; margin-bottom: 16px; }
    .empty-state p { font-size: 14px; }
  </style>
</head>
<body>

  <!-- Header -->
  <div class="header">
    <div class="logo">
      <div class="logo-icon">🔱</div>
      <div class="logo-text">
        <h1>Project Cerberus</h1>
        <p>AI Inference Optimization Gateway — Cache · Route · Learn</p>
      </div>
    </div>
    <div class="status-pill">
      <div class="status-dot"></div>
      <span id="status-text">Live</span>
    </div>
  </div>

  <!-- Quick Start -->
  <div class="demo-card">
    <h3>⚡ Quick Start — Use Cerberus in your app</h3>
    <p>Change one URL. Zero other code changes. All OpenAI SDKs work out of the box.</p>
    <div class="code-block" id="demo-code">Loading API key...</div>
  </div>

  <!-- Stat Cards -->
  <div class="stats-grid">
    <div class="stat-card green">
      <div class="stat-label">Cache Hit Rate</div>
      <div class="stat-value" id="hit-rate">—</div>
      <div class="stat-sub">of requests served from cache</div>
    </div>
    <div class="stat-card purple">
      <div class="stat-label">Total Requests</div>
      <div class="stat-value" id="total-requests">—</div>
      <div class="stat-sub">processed by gateway</div>
    </div>
    <div class="stat-card yellow">
      <div class="stat-label">Estimated Savings</div>
      <div class="stat-value" id="savings">—</div>
      <div class="stat-sub">USD saved vs full LLM calls</div>
    </div>
    <div class="stat-card cyan">
      <div class="stat-label">Avg Latency</div>
      <div class="stat-value" id="latency">—</div>
      <div class="stat-sub">end-to-end response time</div>
    </div>
  </div>

  <!-- Source Breakdown -->
  <div class="breakdown-card">
    <div class="section-title">Traffic Source Breakdown</div>
    <div class="breakdown-bars" id="breakdown-bars">
      <div class="empty-state"><div class="emoji">📊</div><p>Waiting for traffic…</p></div>
    </div>
  </div>

  <!-- Recent Requests Table -->
  <div class="table-card" style="margin-bottom: 24px;">
    <div class="table-header">
      <div class="section-title">Recent Requests</div>
    </div>
    <div id="requests-container">
      <div class="empty-state">
        <div class="emoji">🚀</div>
        <p>No requests yet. Send your first request to get started!</p>
      </div>
    </div>
  </div>

  <!-- Multi-Tenant Analytics Table -->
  <div class="table-card">
    <div class="table-header">
      <div class="section-title">Client Analytics (Multi-Tenant)</div>
    </div>
    <div id="tenants-container">
      <div class="empty-state">
        <div class="emoji">🏢</div>
        <p>Waiting for tenant traffic…</p>
      </div>
    </div>
  </div>

<script>
const COLORS = { exact: '#4ade80', semantic: '#22d3ee', tweak: '#facc15', llm: '#f87171' };
const LABELS = { exact: '✅ Exact', semantic: '🔵 Semantic', tweak: '🟡 Tweak', llm: '🔴 LLM' };
const DEMO_KEY = 'cerberus-demo-key';

// Set demo code block
document.getElementById('demo-code').textContent =
`import openai
client = openai.OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="${DEMO_KEY}"
)
response = client.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "Your question here"}]
)`;

function latencyClass(ms) {
  if (ms < 100)   return 'latency-fast';
  if (ms < 1500)  return 'latency-mid';
  return 'latency-slow';
}

function render(data) {
  const s = data.stats;

  // Stat cards
  document.getElementById('hit-rate').textContent =
    s.total_requests > 0 ? s.cache_hit_rate + '%' : '0%';
  document.getElementById('total-requests').textContent = s.total_requests;
  document.getElementById('savings').textContent = '$' + s.total_savings_usd.toFixed(4);
  document.getElementById('latency').textContent =
    s.avg_latency_ms > 0 ? Math.round(s.avg_latency_ms) + 'ms' : '—';

  // Breakdown bars
  const bd = s.source_breakdown;
  const total = Object.values(bd).reduce((a, b) => a + b, 0);
  const container = document.getElementById('breakdown-bars');
  if (total === 0) {
    container.innerHTML = '<div class="empty-state"><div class="emoji">📊</div><p>Waiting for traffic…</p></div>';
  } else {
    const order = ['exact', 'semantic', 'tweak', 'llm'];
    container.innerHTML = order
      .filter(k => bd[k] > 0)
      .map(k => {
        const pct = Math.round((bd[k] / total) * 100);
        return `<div class="breakdown-row">
          <span class="breakdown-label">${LABELS[k] || k}</span>
          <div class="bar-track"><div class="bar-fill ${k}" style="width:${pct}%"></div></div>
          <span class="bar-count">${bd[k]}</span>
        </div>`;
      }).join('');
  }

  // Request table
  const reqs = data.recent_requests;
  const rc = document.getElementById('requests-container');
  if (!reqs || reqs.length === 0) {
    rc.innerHTML = '<div class="empty-state"><div class="emoji">🚀</div><p>No requests yet.</p></div>';
  } else {
    rc.innerHTML = `<table>
      <thead>
        <tr>
          <th>Request ID</th>
          <th>Source</th>
          <th>Similarity</th>
          <th>Latency</th>
          <th>Cost</th>
          <th>Prompt Preview</th>
        </tr>
      </thead>
      <tbody>${reqs.map(r => `
        <tr>
          <td style="font-family:monospace;font-size:12px;color:#a78bfa">${r.request_id}</td>
          <td><span class="source-badge ${r.cache_source}">${r.cache_source.toUpperCase()}</span></td>
          <td style="color:var(--muted)">${r.similarity > 0 ? (r.similarity * 100).toFixed(1) + '%' : '—'}</td>
          <td><span class="latency-chip ${latencyClass(r.latency_ms)}">${Math.round(r.latency_ms)}ms</span></td>
          <td style="color:var(--muted);font-size:12px">${r.cost_usd > 0 ? '$' + r.cost_usd.toFixed(5) : 'FREE'}</td>
          <td class="prompt-text" title="${r.prompt_preview}">${r.prompt_preview}</td>
        </tr>`).join('')}
      </tbody>
    </table>`;
  }

  // Tenant analytics table
  const tenants = data.tenant_analytics;
  const tc = document.getElementById('tenants-container');
  if (!tenants || tenants.length === 0) {
    tc.innerHTML = '<div class="empty-state"><div class="emoji">🏢</div><p>Waiting for tenant traffic…</p></div>';
  } else {
    tc.innerHTML = `<table>
      <thead>
        <tr>
          <th>Tenant ID</th>
          <th>Total Requests</th>
          <th>Cache Hit Rate</th>
          <th>Est. Savings</th>
        </tr>
      </thead>
      <tbody>${tenants.map(t => `
        <tr>
          <td style="font-family:monospace;font-size:13px;color:#a78bfa">${t.tenant_id}</td>
          <td>${t.total_requests}</td>
          <td><span class="latency-chip ${t.cache_hit_rate > 50 ? 'latency-fast' : 'latency-mid'}">${t.cache_hit_rate}%</span></td>
          <td style="color:#4ade80">$${t.total_savings_usd.toFixed(4)}</td>
        </tr>`).join('')}
      </tbody>
    </table>`;
  }
}

async function fetchAndRender() {
  try {
    const res = await fetch('/api/dashboard-data');
    if (!res.ok) return;
    const data = await res.json();
    render(data);
    document.getElementById('status-text').textContent = 'Live · ' + new Date().toLocaleTimeString();
  } catch(e) {
    document.getElementById('status-text').textContent = 'Connecting…';
  }
}

// Initial load + poll every 3 seconds
fetchAndRender();
setInterval(fetchAndRender, 3000);
</script>
</body>
</html>
"""
