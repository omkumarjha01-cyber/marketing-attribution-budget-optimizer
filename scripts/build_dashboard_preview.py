"""
Generate a sleek, zero-dependency, offline-ready Interactive Executive Dashboard
Preview (dashboard_preview/index.html) mirroring the 3-page Power BI report,
populated directly from data/clean/verified_summary.json.
"""

from pathlib import Path
import json

ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT / "data" / "clean"
PREVIEW_DIR = ROOT / "dashboard_preview"
PREVIEW_DIR.mkdir(parents=True, exist_ok=True)


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>NovaPulse Digital | Multi-Channel Marketing Attribution &amp; Budget Optimizer</title>
<style>
  :root {
    --bg: #f1f5f9;
    --card: #ffffff;
    --navy: #0f172a;
    --slate: #1e3a5f;
    --text: #1e293b;
    --muted: #64748b;
    --border: #e2e8f0;
    --blue: #2563eb;
    --teal: #0d9488;
    --purple: #7c3aed;
    --amber: #d97706;
    --red: #dc2626;
    --green: #16a34a;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.45;
  }
  header {
    background: linear-gradient(135deg, var(--navy) 0%, var(--slate) 100%);
    color: #fff;
    padding: 20px 28px;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.2);
  }
  .brand h1 { font-size: 20px; font-weight: 700; letter-spacing: -0.2px; }
  .brand p { font-size: 12.5px; color: #cbd5e1; margin-top: 2px; }
  .tabs { display: flex; gap: 8px; flex-wrap: wrap; }
  .tab-btn {
    border: 1px solid rgba(255,255,255,0.22);
    background: rgba(255,255,255,0.08);
    color: #e2e8f0;
    padding: 8px 15px;
    border-radius: 8px;
    cursor: pointer;
    font-size: 13px;
    font-weight: 600;
    transition: all 0.18s;
  }
  .tab-btn:hover { background: rgba(255,255,255,0.18); }
  .tab-btn.active { background: #fff; color: var(--navy); border-color: #fff; }
  .container { max-width: 1360px; margin: 22px auto; padding: 0 20px 40px; }
  .page { display: none; }
  .page.active { display: block; }
  .controls-bar {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px 18px;
    margin-bottom: 18px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
  }
  .controls-bar label { font-size: 12.5px; font-weight: 600; color: var(--muted); margin-right: 8px; }
  .pill-group { display: inline-flex; gap: 6px; flex-wrap: wrap; }
  .pill {
    border: 1px solid var(--border);
    background: #f8fafc;
    color: var(--text);
    padding: 6px 12px;
    border-radius: 999px;
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
  }
  .pill.active { background: var(--blue); color: #fff; border-color: var(--blue); }
  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 14px;
    margin-bottom: 18px;
  }
  .kpi-card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 16px 18px;
    box-shadow: 0 1px 3px rgba(15,23,42,0.04);
    border-top: 3px solid var(--blue);
  }
  .kpi-card.teal { border-top-color: var(--teal); }
  .kpi-card.purple { border-top-color: var(--purple); }
  .kpi-card.red { border-top-color: var(--red); }
  .kpi-card.green { border-top-color: var(--green); }
  .kpi-label { font-size: 12px; font-weight: 600; color: var(--muted); text-transform: uppercase; letter-spacing: 0.4px; }
  .kpi-val { font-size: 26px; font-weight: 700; color: var(--navy); margin-top: 6px; }
  .kpi-sub { font-size: 12px; color: var(--muted); margin-top: 4px; }
  .grid-2 { display: grid; grid-template-columns: 1.35fr 1fr; gap: 16px; margin-bottom: 18px; }
  .grid-2-eq { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 18px; }
  @media (max-width: 960px) { .grid-2, .grid-2-eq { grid-template-columns: 1fr; } }
  .panel {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 18px 20px;
    box-shadow: 0 1px 3px rgba(15,23,42,0.04);
    margin-bottom: 18px;
  }
  .grid-2 .panel, .grid-2-eq .panel { margin-bottom: 0; }
  .panel h2 { font-size: 14.5px; font-weight: 700; color: var(--navy); margin-bottom: 4px; }
  .panel .subtitle { font-size: 12px; color: var(--muted); margin-bottom: 14px; }
  table { width: 100%; border-collapse: collapse; font-size: 12.8px; }
  th {
    text-align: left;
    padding: 9px 10px;
    background: #f8fafc;
    color: var(--muted);
    font-weight: 700;
    border-bottom: 2px solid var(--border);
    font-size: 11.5px;
    text-transform: uppercase;
  }
  td { padding: 9px 10px; border-bottom: 1px solid #f1f5f9; }
  tr:hover td { background: #f8fafc; }
  .num { text-align: right; font-variant-numeric: tabular-nums; }
  .badge {
    display: inline-block;
    padding: 3px 8px;
    border-radius: 999px;
    font-size: 11.5px;
    font-weight: 700;
  }
  .badge.good { background: #dcfce7; color: #166534; }
  .badge.bad { background: #fee2e2; color: #991b1b; }
  .badge.warn { background: #fef3c7; color: #92400e; }
  .bar-row { margin-bottom: 11px; }
  .bar-meta { display: flex; justify-content: space-between; font-size: 12.5px; margin-bottom: 4px; font-weight: 600; }
  .bar-track { height: 12px; background: #e2e8f0; border-radius: 6px; overflow: hidden; }
  .bar-fill { height: 100%; border-radius: 6px; transition: width 0.3s ease; }
  .funnel-step {
    display: flex; align-items: center; gap: 12px; margin-bottom: 12px;
  }
  .funnel-label { width: 105px; font-size: 12.5px; font-weight: 700; color: var(--navy); }
  .funnel-bar-wrap { flex: 1; background: #f1f5f9; border-radius: 8px; height: 32px; overflow: hidden; }
  .funnel-bar {
    height: 100%; display: flex; align-items: center; padding-left: 12px;
    color: #fff; font-weight: 700; font-size: 12.5px; border-radius: 8px;
  }
  .funnel-rate { width: 78px; text-align: right; font-size: 12px; font-weight: 700; color: var(--muted); }
  .slider-box {
    background: #fefce8;
    border: 1px solid #fde047;
    border-radius: 10px;
    padding: 16px 20px;
    margin-bottom: 18px;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
  }
  @media (max-width: 760px) { .slider-box { grid-template-columns: 1fr; } }
  .slider-group label { display: flex; justify-content: space-between; font-size: 13px; font-weight: 700; color: var(--navy); margin-bottom: 6px; }
  .slider-group input[type=range] { width: 100%; accent-color: var(--blue); cursor: pointer; }
  .slider-hint { font-size: 11.5px; color: #713f12; margin-top: 4px; }
  .callout {
    background: #eff6ff;
    border-left: 4px solid var(--blue);
    padding: 12px 16px;
    border-radius: 0 8px 8px 0;
    font-size: 13px;
    color: #1e3a8a;
    margin-top: 12px;
  }
  .filter-row { display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 12px; }
  select {
    padding: 6px 10px; border: 1px solid var(--border); border-radius: 6px;
    font-size: 12.5px; background: #fff; color: var(--text);
  }
  svg.chart { width: 100%; height: auto; display: block; }
  .legend { display: flex; gap: 16px; flex-wrap: wrap; font-size: 12px; margin-bottom: 10px; color: var(--muted); }
  .legend span { display: inline-flex; align-items: center; gap: 6px; font-weight: 600; }
  .dot { width: 10px; height: 10px; border-radius: 3px; display: inline-block; }
  footer { text-align: center; font-size: 12px; color: var(--muted); padding: 16px; }
</style>
</head>
<body>

<header>
  <div class="brand">
    <h1>NovaPulse Digital &mdash; Marketing Attribution &amp; Budget Optimizer</h1>
    <p>FY 2025 Interactive Power BI Preview &bull; MySQL 8.0 Star Schema + Excel Model + DAX</p>
  </div>
  <div class="tabs">
    <button class="tab-btn active" onclick="showPage('p1', this)">1. Executive Overview</button>
    <button class="tab-btn" onclick="showPage('p2', this)">2. Attribution &amp; Fatigue</button>
    <button class="tab-btn" onclick="showPage('p3', this)">3. Budget Simulator &amp; Data Quality</button>
  </div>
</header>

<div class="container">

  <!-- ===================== PAGE 1: EXECUTIVE OVERVIEW ===================== -->
  <section id="p1" class="page active">
    <div class="controls-bar">
      <div>
        <label>Attribution Model:</label>
        <div class="pill-group" id="modelPills">
          <button class="pill active" onclick="setModel('time_decay', this)">Time-Decay (Recommended)</button>
          <button class="pill" onclick="setModel('last_touch', this)">Last-Touch</button>
          <button class="pill" onclick="setModel('first_touch', this)">First-Touch</button>
          <button class="pill" onclick="setModel('linear', this)">Linear</button>
        </div>
      </div>
      <div style="font-size:12.5px; color:var(--muted);">
        Dataset: <strong>36,178 Clean Rows</strong> (FY 2025 &bull; 5 Channels &bull; 45 Campaigns)
      </div>
    </div>

    <div class="kpi-grid" id="p1Kpis"></div>

    <div class="grid-2">
      <div class="panel">
        <h2>Monthly Ad Spend vs. Revenue &amp; Blended MER</h2>
        <div class="subtitle">FY 2025 seasonality showing Q4 demand surge and consistent 4.0x+ marketing efficiency</div>
        <div class="legend">
          <span><i class="dot" style="background:#2563eb"></i> Revenue ($)</span>
          <span><i class="dot" style="background:#94a3b8"></i> Ad Spend ($)</span>
          <span><i class="dot" style="background:#0d9488"></i> MER / ROAS (Line)</span>
        </div>
        <div id="monthlyChart"></div>
      </div>

      <div class="panel">
        <h2>Full-Funnel CRM Conversion Pipeline</h2>
        <div class="subtitle">Clean deduplicated leads (300 duplicates &amp; 75 QA test leads removed)</div>
        <div id="funnelBox" style="margin-top:16px;"></div>
        <div class="callout" id="funnelCallout"></div>
      </div>
    </div>

    <div class="panel">
      <h2>Channel Performance &amp; Unit Economics (<span id="activeModelLabel">Time-Decay</span>)</h2>
      <div class="subtitle">Switch attribution model above to compare how channel ROAS &amp; revenue shift across models</div>
      <div style="overflow-x:auto;">
        <table id="channelTable"></table>
      </div>
    </div>
  </section>

  <!-- ===================== PAGE 2: ATTRIBUTION & FATIGUE ===================== -->
  <section id="p2" class="page">
    <div class="grid-2-eq">
      <div class="panel">
        <h2>Last-Touch vs. Time-Decay ROAS by Channel</h2>
        <div class="subtitle">Last-Touch severely undervalues YouTube (0.49x vs 2.63x) &amp; Meta (1.37x vs 3.28x)</div>
        <div class="legend">
          <span><i class="dot" style="background:#94a3b8"></i> Last-Touch ROAS</span>
          <span><i class="dot" style="background:#2563eb"></i> Time-Decay ROAS</span>
        </div>
        <div id="attrCompareBars"></div>
      </div>

      <div class="panel">
        <h2>Attribution Credit Shift % (Time-Decay vs. Last-Touch)</h2>
        <div class="subtitle">Positive shift = Upper-funnel discovery channels; Negative = Bottom-funnel closers</div>
        <div id="creditShiftBars"></div>
        <div class="callout">
          <strong>Senior Insight:</strong> Cutting YouTube or Meta based on Last-Touch ROAS would collapse top-of-funnel awareness and shrink Google Search branded conversions downstream.
        </div>
      </div>
    </div>

    <div class="grid-2-eq">
      <div class="panel">
        <h2>Journey Role: Assisted Wins vs. Last-Touch Closes</h2>
        <div class="subtitle">Assist-to-Close Ratio proves which channels introduce vs. harvest demand</div>
        <div style="overflow-x:auto;">
          <table id="assistTable"></table>
        </div>
      </div>

      <div class="panel">
        <h2>Creative Fatigue Analysis (CTR % by Creative Age Band)</h2>
        <div class="subtitle">CTR degrades sharply after Day 45 on Meta &amp; YouTube &mdash; enforce a 45-day refresh SLA</div>
        <div class="legend">
          <span><i class="dot" style="background:#2563eb"></i> Meta Ads</span>
          <span><i class="dot" style="background:#dc2626"></i> YouTube Ads</span>
          <span><i class="dot" style="background:#7c3aed"></i> LinkedIn Ads</span>
        </div>
        <div id="fatigueChart"></div>
      </div>
    </div>
  </section>

  <!-- ===================== PAGE 3: SIMULATOR & DATA QUALITY ===================== -->
  <section id="p3" class="page">
    <div class="slider-box">
      <div class="slider-group">
        <label>
          <span>Wasted Campaign Budget Reallocation % (ROAS &lt; 1.0x)</span>
          <span id="cutPctVal" style="color:var(--blue)">70%</span>
        </label>
        <input type="range" id="cutSlider" min="0" max="100" step="5" value="70" oninput="updateSimulator()" />
        <div class="slider-hint">Moves selected % of spend from the 7 sub-1.0x campaigns ($314.6K pool) into Star campaigns (&ge;3.5x ROAS).</div>
      </div>
      <div class="slider-group">
        <label>
          <span>Diminishing Returns Efficiency Factor</span>
          <span id="effVal" style="color:var(--blue)">0.85x</span>
        </label>
        <input type="range" id="effSlider" min="60" max="100" step="5" value="85" oninput="updateSimulator()" />
        <div class="slider-hint">Conservative marginal return haircut when scaling Star campaigns (0.85x = 15% efficiency discount).</div>
      </div>
    </div>

    <div class="kpi-grid" id="simKpis"></div>

    <div class="panel">
      <h2>All 45 Campaigns &mdash; Wasted Spend &amp; Scaling Matrix</h2>
      <div class="subtitle">Filter by channel or action tier to inspect exact sub-1.0x wasted spend leakage</div>
      <div class="filter-row">
        <select id="campChFilter" onchange="renderCampaignTable()">
          <option value="ALL">All Channels</option>
        </select>
        <select id="campTierFilter" onchange="renderCampaignTable()">
          <option value="ALL">All Action Tiers</option>
          <option value="Cut / Pause (Wasted)" selected>Cut / Pause (Wasted &lt; 1.0x)</option>
          <option value="Scale (High Efficiency)">Scale (High Efficiency &ge; 3.5x)</option>
          <option value="Maintain / Optimize">Maintain / Optimize</option>
        </select>
      </div>
      <div style="overflow-x:auto; max-height:360px; overflow-y:auto;">
        <table id="campaignTable"></table>
      </div>
    </div>

    <div class="panel">
      <h2>ELT Data Cleaning &amp; Quality Audit Summary</h2>
      <div class="subtitle">Reconciliation of 37,314 messy raw rows across 4 platforms into 36,178 verified Star Schema rows</div>
      <div style="overflow-x:auto;">
        <table id="dqTable"></table>
      </div>
    </div>
  </section>

</div>

<footer>
  NovaPulse Digital Portfolio Project &bull; Built with MySQL 8.0 + Excel + Power BI Star Schema
</footer>

<script>
const DATA = __EMBEDDED_JSON__;

let currentModel = 'time_decay';
const fmtCurr = v => '$' + Number(v).toLocaleString('en-US', {maximumFractionDigits: 0});
const fmtCurrM = v => '$' + (v / 1e6).toFixed(2) + 'M';
const fmtCurrK = v => '$' + (v / 1e3).toFixed(1) + 'K';
const fmtInt = v => Number(v).toLocaleString('en-US', {maximumFractionDigits: 0});
const fmtRoas = v => Number(v).toFixed(2) + 'x';

function showPage(id, btn) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.getElementById(id).classList.add('active');
  btn.classList.add('active');
}

function setModel(m, btn) {
  currentModel = m;
  document.querySelectorAll('#modelPills .pill').forEach(p => p.classList.remove('active'));
  btn.classList.add('active');
  const labels = {
    time_decay: 'Time-Decay', last_touch: 'Last-Touch', first_touch: 'First-Touch', linear: 'Linear'
  };
  document.getElementById('activeModelLabel').textContent = labels[m];
  renderChannelTable();
}

function renderP1() {
  const k = DATA.kpis;
  document.getElementById('p1Kpis').innerHTML = `
    <div class="kpi-card"><div class="kpi-label">Total Ad Spend</div><div class="kpi-val">${fmtCurrM(k.total_spend)}</div><div class="kpi-sub">45 Active Campaigns &bull; 5 Channels</div></div>
    <div class="kpi-card teal"><div class="kpi-label">Total CRM Revenue</div><div class="kpi-val">${fmtCurrM(k.total_revenue)}</div><div class="kpi-sub">${fmtInt(k.total_won)} Won Deals (Avg ${fmtCurr(k.avg_deal_size)})</div></div>
    <div class="kpi-card purple"><div class="kpi-label">Blended MER (ROAS)</div><div class="kpi-val">${fmtRoas(k.blended_roas_mer)}</div><div class="kpi-sub">12m LTV:CAC = <strong>${fmtRoas(k.blended_ltv_cac)}</strong></div></div>
    <div class="kpi-card"><div class="kpi-label">Blended CAC</div><div class="kpi-val">${fmtCurr(k.blended_cac)}</div><div class="kpi-sub">Overall Win Rate: ${k.overall_win_rate_pct}%</div></div>
    <div class="kpi-card red"><div class="kpi-label">Wasted Spend (&lt;1.0x)</div><div class="kpi-val">${fmtCurrK(k.wasted_spend)}</div><div class="kpi-sub">${k.wasted_spend_pct}% of budget (${k.wasted_campaign_count} campaigns)</div></div>
  `;

  // Monthly SVG chart
  const mo = DATA.monthly;
  const W = 680, H = 260, padL = 52, padR = 44, padT = 18, padB = 34;
  const maxRev = Math.max(...mo.map(d => d.revenue)) * 1.12;
  const maxMer = Math.max(...mo.map(d => d.mer_roas)) * 1.15;
  const bw = (W - padL - padR) / mo.length;

  let svg = `<svg class="chart" viewBox="0 0 ${W} ${H}">`;
  for (let i = 0; i <= 4; i++) {
    const y = padT + (H - padT - padB) * (i / 4);
    const val = maxRev * (1 - i / 4);
    svg += `<line x1="${padL}" y1="${y}" x2="${W-padR}" y2="${y}" stroke="#e2e8f0" stroke-dasharray="3,3"/>`;
    svg += `<text x="${padL-6}" y="${y+4}" text-anchor="end" font-size="10" fill="#64748b">${fmtCurrK(val)}</text>`;
  }
  let linePts = [];
  mo.forEach((d, i) => {
    const cx = padL + i * bw + bw / 2;
    const revH = (d.revenue / maxRev) * (H - padT - padB);
    const spH = (d.spend / maxRev) * (H - padT - padB);
    const yBase = H - padB;
    svg += `<rect x="${cx - bw*0.32}" y="${yBase - revH}" width="${bw*0.36}" height="${revH}" rx="3" fill="#2563eb" opacity="0.9"><title>${d.month_name}: Revenue ${fmtCurr(d.revenue)}</title></rect>`;
    svg += `<rect x="${cx + bw*0.06}" y="${yBase - spH}" width="${bw*0.26}" height="${spH}" rx="3" fill="#94a3b8"><title>${d.month_name}: Spend ${fmtCurr(d.spend)}</title></rect>`;
    svg += `<text x="${cx}" y="${H - 12}" text-anchor="middle" font-size="10.5" fill="#475569">${d.month_name}</text>`;
    const ly = padT + (1 - d.mer_roas / maxMer) * (H - padT - padB);
    linePts.push(`${cx},${ly}`);
  });
  svg += `<polyline fill="none" stroke="#0d9488" stroke-width="2.6" points="${linePts.join(' ')}"/>`;
  mo.forEach((d, i) => {
    const [cx, cy] = linePts[i].split(',');
    svg += `<circle cx="${cx}" cy="${cy}" r="3.6" fill="#0d9488"><title>${d.month_name}: MER ${d.mer_roas}x</title></circle>`;
  });
  svg += `</svg>`;
  document.getElementById('monthlyChart').innerHTML = svg;

  // Funnel
  const steps = [
    { label: 'Total Leads', val: k.total_leads, color: '#2563eb', rate: '100%' },
    { label: 'MQLs', val: k.total_mqls, color: '#0284c7', rate: (100*k.total_mqls/k.total_leads).toFixed(1)+'%' },
    { label: 'SQLs', val: k.total_sqls, color: '#0d9488', rate: (100*k.total_sqls/k.total_mqls).toFixed(1)+'% MQL' },
    { label: 'Closed Won', val: k.total_won, color: '#16a34a', rate: (100*k.total_won/k.total_sqls).toFixed(1)+'% SQL' },
  ];
  document.getElementById('funnelBox').innerHTML = steps.map(s => {
    const pct = Math.max(18, (s.val / k.total_leads) * 100);
    return `<div class="funnel-step">
      <div class="funnel-label">${s.label}</div>
      <div class="funnel-bar-wrap"><div class="funnel-bar" style="width:${pct}%;background:${s.color}">${fmtInt(s.val)}</div></div>
      <div class="funnel-rate">${s.rate}</div>
    </div>`;
  }).join('');
  document.getElementById('funnelCallout').innerHTML = `<strong>Funnel Velocity:</strong> ${k.overall_win_rate_pct}% Lead-to-Win conversion generating <strong>${fmtCurrM(k.total_12m_ltv)}</strong> in 12-month LTV.`;

  renderChannelTable();
}

function renderChannelTable() {
  const revKey = 'rev_' + currentModel;
  const roasKey = 'roas_' + currentModel;
  const rows = [...DATA.channels].sort((a, b) => b[roasKey] - a[roasKey]);
  let html = `<thead><tr>
    <th>Channel</th><th class="num">Ad Spend</th><th class="num">CTR %</th><th class="num">CPC</th>
    <th class="num">Attr. Wins</th><th class="num">CAC</th><th class="num">Attributed Revenue</th>
    <th class="num">ROAS</th><th class="num">12m LTV:CAC</th>
  </tr></thead><tbody>`;
  rows.forEach(c => {
    const roasBadge = c[roasKey] >= 3.5 ? 'good' : (c[roasKey] < 1.5 ? 'bad' : 'warn');
    html += `<tr>
      <td><strong>${c.channel_name}</strong></td>
      <td class="num">${fmtCurr(c.total_spend)}</td>
      <td class="num">${c.ctr_pct.toFixed(2)}%</td>
      <td class="num">$${c.cpc.toFixed(2)}</td>
      <td class="num">${c.attr_wins.toFixed(1)}</td>
      <td class="num">${fmtCurr(c.cac)}</td>
      <td class="num"><strong>${fmtCurr(c[revKey])}</strong></td>
      <td class="num"><span class="badge ${roasBadge}">${fmtRoas(c[roasKey])}</span></td>
      <td class="num"><strong>${fmtRoas(c.ltv_cac_ratio)}</strong></td>
    </tr>`;
  });
  html += '</tbody>';
  document.getElementById('channelTable').innerHTML = html;
}

function renderP2() {
  // Compare Last-Touch vs Time-Decay ROAS (exclude Email outlier scale or cap nicely)
  const chs = [...DATA.channels].sort((a, b) => b.total_spend - a.total_spend);
  const maxR = Math.max(...chs.filter(c => c.channel_name !== 'Email Marketing').map(c => Math.max(c.roas_last_touch, c.roas_time_decay))) * 1.15;

  document.getElementById('attrCompareBars').innerHTML = chs.map(c => {
    const scale = c.channel_name === 'Email Marketing' ? 26 : maxR;
    const wLT = Math.min(100, (c.roas_last_touch / scale) * 100);
    const wTD = Math.min(100, (c.roas_time_decay / scale) * 100);
    const note = c.channel_name === 'Email Marketing' ? ' (Lifecycle scale)' : '';
    return `<div class="bar-row">
      <div class="bar-meta"><span>${c.channel_name}${note}</span><span>LT: ${fmtRoas(c.roas_last_touch)} &rarr; TD: <strong style="color:#2563eb">${fmtRoas(c.roas_time_decay)}</strong></span></div>
      <div class="bar-track" style="height:8px;margin-bottom:4px;"><div class="bar-fill" style="width:${wLT}%;background:#94a3b8"></div></div>
      <div class="bar-track" style="height:10px;"><div class="bar-fill" style="width:${wTD}%;background:#2563eb"></div></div>
    </div>`;
  }).join('');

  // Credit shift bars
  const shifted = [...DATA.channels].sort((a, b) => b.credit_shift_pct - a.credit_shift_pct);
  document.getElementById('creditShiftBars').innerHTML = shifted.map(c => {
    const pos = c.credit_shift_pct >= 0;
    const w = Math.min(100, Math.abs(c.credit_shift_pct) / 4.6);
    const col = pos ? '#16a34a' : '#dc2626';
    const sign = pos ? '+' : '';
    return `<div class="bar-row">
      <div class="bar-meta"><span>${c.channel_name}</span><span style="color:${col}">${sign}${c.credit_shift_pct}%</span></div>
      <div class="bar-track"><div class="bar-fill" style="width:${Math.max(6, w)}%;background:${col}"></div></div>
    </div>`;
  }).join('');

  // Assist table
  const assists = [...DATA.assists].sort((a, b) => b.assist_to_close_ratio - a.assist_to_close_ratio);
  let aHtml = `<thead><tr><th>Channel</th><th class="num">1st-Touch Assists</th><th class="num">Mid Assists</th><th class="num">Last Closes</th><th class="num">Assist:Close</th></tr></thead><tbody>`;
  assists.forEach(a => {
    const cls = a.assist_to_close_ratio >= 2.0 ? 'good' : (a.assist_to_close_ratio >= 1.0 ? 'warn' : 'bad');
    aHtml += `<tr>
      <td><strong>${a.channel_name}</strong></td>
      <td class="num">${a.first_touch_assists}</td>
      <td class="num">${a.mid_funnel_assists}</td>
      <td class="num">${a.last_touch_closes}</td>
      <td class="num"><span class="badge ${cls}">${a.assist_to_close_ratio.toFixed(2)}x</span></td>
    </tr>`;
  });
  aHtml += '</tbody>';
  document.getElementById('assistTable').innerHTML = aHtml;

  // Creative fatigue SVG line chart
  const bands = ['01-15 Days', '16-30 Days', '31-45 Days', '46-60 Days', '61+ Days (Fatigued)'];
  const colors = {'Meta Ads': '#2563eb', 'YouTube Ads': '#dc2626', 'LinkedIn Ads': '#7c3aed'};
  const W = 540, H = 230, padL = 44, padR = 20, padT = 16, padB = 34;
  const maxCtr = Math.max(...DATA.creative_fatigue.map(d => d.ctr_pct)) * 1.15;
  let fsvg = `<svg class="chart" viewBox="0 0 ${W} ${H}">`;
  for (let i = 0; i <= 4; i++) {
    const y = padT + (H - padT - padB) * (i / 4);
    const v = maxCtr * (1 - i / 4);
    fsvg += `<line x1="${padL}" y1="${y}" x2="${W-padR}" y2="${y}" stroke="#e2e8f0" stroke-dasharray="3,3"/>`;
    fsvg += `<text x="${padL-6}" y="${y+4}" text-anchor="end" font-size="10" fill="#64748b">${v.toFixed(1)}%</text>`;
  }
  const stepX = (W - padL - padR) / (bands.length - 1);
  bands.forEach((b, i) => {
    const x = padL + i * stepX;
    fsvg += `<text x="${x}" y="${H-10}" text-anchor="middle" font-size="10" fill="#475569">${b.replace(' (Fatigued)','*')}</text>`;
  });
  Object.keys(colors).forEach(ch => {
    const pts = bands.map((b, i) => {
      const rec = DATA.creative_fatigue.find(d => d.channel_name === ch && d.creative_age_band === b);
      const x = padL + i * stepX;
      const y = padT + (1 - (rec ? rec.ctr_pct : 0) / maxCtr) * (H - padT - padB);
      return {x, y, rec};
    });
    fsvg += `<polyline fill="none" stroke="${colors[ch]}" stroke-width="2.6" points="${pts.map(p => `${p.x},${p.y}`).join(' ')}"/>`;
    pts.forEach(p => {
      if (p.rec) fsvg += `<circle cx="${p.x}" cy="${p.y}" r="4" fill="${colors[ch]}"><title>${ch} (${p.rec.creative_age_band}): CTR ${p.rec.ctr_pct}%, CPC $${p.rec.cpc}</title></circle>`;
    });
  });
  fsvg += `</svg>`;
  document.getElementById('fatigueChart').innerHTML = fsvg;
}

function updateSimulator() {
  const cutPct = Number(document.getElementById('cutSlider').value) / 100;
  const eff = Number(document.getElementById('effSlider').value) / 100;
  document.getElementById('cutPctVal').textContent = Math.round(cutPct * 100) + '%';
  document.getElementById('effVal').textContent = eff.toFixed(2) + 'x';

  const k = DATA.kpis;
  const wastedRev = DATA.campaigns.filter(c => c.roas_time_decay < 1.0).reduce((s, c) => s + c.rev_time_decay, 0);
  const realloc = k.wasted_spend * cutPct;
  const netLift = realloc * (k.star_avg_roas * eff) - (wastedRev * cutPct);
  const projRev = k.total_revenue + netLift;
  const projRoas = projRev / k.total_spend;
  const liftPct = (netLift / k.total_revenue) * 100;

  document.getElementById('simKpis').innerHTML = `
    <div class="kpi-card red"><div class="kpi-label">Wasted Spend Reallocated</div><div class="kpi-val">${fmtCurrK(realloc)}</div><div class="kpi-sub">Out of ${fmtCurrK(k.wasted_spend)} sub-1.0x pool ($0 extra spend)</div></div>
    <div class="kpi-card green"><div class="kpi-label">Projected Net Revenue Lift</div><div class="kpi-val">+${fmtCurrM(netLift)}</div><div class="kpi-sub">+${liftPct.toFixed(1)}% incremental revenue lift</div></div>
    <div class="kpi-card teal"><div class="kpi-label">Projected Total Revenue</div><div class="kpi-val">${fmtCurrM(projRev)}</div><div class="kpi-sub">Baseline: ${fmtCurrM(k.total_revenue)}</div></div>
    <div class="kpi-card purple"><div class="kpi-label">Projected Blended ROAS</div><div class="kpi-val">${fmtRoas(projRoas)}</div><div class="kpi-sub">Up from ${fmtRoas(k.blended_roas_mer)} baseline</div></div>
  `;
}

function populateFilters() {
  const sel = document.getElementById('campChFilter');
  [...new Set(DATA.campaigns.map(c => c.channel_name))].sort().forEach(ch => {
    const opt = document.createElement('option');
    opt.value = ch; opt.textContent = ch;
    sel.appendChild(opt);
  });
}

function renderCampaignTable() {
  const chF = document.getElementById('campChFilter').value;
  const tierF = document.getElementById('campTierFilter').value;
  const rows = DATA.campaigns.filter(c =>
    (chF === 'ALL' || c.channel_name === chF) &&
    (tierF === 'ALL' || c.action_tier === tierF)
  );
  let html = `<thead><tr>
    <th>ID</th><th>Campaign Name</th><th>Channel</th><th>Stage</th>
    <th class="num">Spend</th><th class="num">Time-Decay Rev</th><th class="num">TD ROAS</th><th>Action</th>
  </tr></thead><tbody>`;
  rows.forEach(c => {
    const bCls = c.action_tier.includes('Cut') ? 'bad' : (c.action_tier.includes('Scale') ? 'good' : 'warn');
    html += `<tr>
      <td>${c.campaign_id}</td>
      <td><strong>${c.campaign_name}</strong></td>
      <td>${c.channel_name}</td>
      <td>${c.funnel_stage}</td>
      <td class="num">${fmtCurr(c.total_spend)}</td>
      <td class="num">${fmtCurr(c.rev_time_decay)}</td>
      <td class="num"><strong>${fmtRoas(c.roas_time_decay)}</strong></td>
      <td><span class="badge ${bCls}">${c.action_tier}</span></td>
    </tr>`;
  });
  html += '</tbody>';
  document.getElementById('campaignTable').innerHTML = html;
}

function renderDQTable() {
  let html = `<thead><tr>
    <th>Clean Table</th><th class="num">Raw Rows</th><th class="num">Clean Rows</th>
    <th class="num">Removed / Quarantined</th><th>Data Quality Issues Fixed</th>
  </tr></thead><tbody>`;
  DATA.dq_audit.forEach(d => {
    html += `<tr>
      <td><strong>${d.table}</strong></td>
      <td class="num">${fmtInt(d.raw_rows)}</td>
      <td class="num">${fmtInt(d.clean_rows)}</td>
      <td class="num"><span class="badge warn">${fmtInt(d.removed_rows)}</span></td>
      <td>${d.issues_fixed}</td>
    </tr>`;
  });
  html += '</tbody>';
  document.getElementById('dqTable').innerHTML = html;
}

renderP1();
renderP2();
populateFilters();
updateSimulator();
renderCampaignTable();
renderDQTable();
</script>
</body>
</html>
"""


def main():
    with open(CLEAN_DIR / "verified_summary.json", "r", encoding="utf-8") as f:
        summary_json = f.read()

    out_html = HTML_TEMPLATE.replace("__EMBEDDED_JSON__", summary_json)
    out_path = PREVIEW_DIR / "index.html"
    out_path.write_text(out_html, encoding="utf-8")
    print(f"Created interactive dashboard preview: {out_path} ({out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
