#!/usr/bin/env python3
"""Generate self-contained theme-aware thread_view.html for inline html_render preview."""

import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = json.loads((BASE / "data" / "ost_films.json").read_text(encoding="utf-8"))

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: var(--font-sans, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif);
      font-size: 13px;
      line-height: 1.45;
      color: var(--foreground);
    }
    a { color: inherit; text-decoration: none; }

    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 8px;
      margin-bottom: 12px;
    }
    @media (max-width: 520px) {
      .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    .kpi {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: var(--radius, 10px);
      padding: 10px 12px;
    }
    .kpi-v {
      font-family: var(--font-mono, ui-monospace, monospace);
      font-size: 20px;
      font-weight: 600;
      line-height: 1.15;
    }
    .kpi-v.accent { color: var(--chart-1, var(--primary)); }
    .kpi-l {
      font-size: 11px;
      color: var(--muted-foreground, var(--muted));
      margin-top: 2px;
    }

    .viz-row {
      display: grid;
      grid-template-columns: 248px minmax(0, 1fr);
      gap: 10px;
      margin-bottom: 12px;
    }
    @media (max-width: 640px) {
      .viz-row { grid-template-columns: 1fr; }
    }

    .box {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: var(--radius, 10px);
      padding: 14px 16px;
    }
    .box-hdr {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 8px;
      margin-bottom: 10px;
    }
    .box-title {
      font-size: 11px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--muted-foreground, var(--muted));
    }
    .box-sub {
      font-family: var(--font-mono, ui-monospace, monospace);
      font-size: 10.5px;
      color: var(--muted-foreground, var(--muted));
    }

    #radar-svg {
      width: 100%;
      height: 196px;
      display: block;
    }
    .legend {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      justify-content: center;
      margin-top: 6px;
      font-size: 10.5px;
      color: var(--muted-foreground, var(--muted));
    }
    .legend span { display: inline-flex; align-items: center; gap: 4px; }
    .legend i { width: 7px; height: 7px; border-radius: 50%; display: inline-block; }

    .range-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 5px;
      margin-bottom: 8px;
    }
    .chip {
      background: var(--secondary);
      border: 1px solid var(--border);
      color: var(--secondary-foreground, var(--foreground));
      font-size: 11px;
      padding: 3px 9px;
      border-radius: 999px;
      cursor: pointer;
      font-family: inherit;
    }
    .chip.active {
      background: var(--primary);
      color: var(--primary-foreground, #fff);
      border-color: var(--primary);
      font-weight: 500;
    }

    .strip {
      display: grid;
      grid-template-columns: repeat(31, minmax(0, 1fr));
      gap: 2px;
      align-items: end;
      height: 126px;
      padding-top: 12px;
    }
    .dcol {
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: flex-end;
      height: 100%;
      gap: 3px;
      cursor: pointer;
    }
    .dcnt {
      font-family: var(--font-mono, ui-monospace, monospace);
      font-size: 8.5px;
      color: var(--muted-foreground, var(--muted));
      height: 10px;
    }
    .dbwrap {
      width: 100%;
      flex: 1;
      display: flex;
      align-items: flex-end;
      justify-content: center;
    }
    .dbar {
      width: 100%;
      max-width: 11px;
      border-radius: 3px 3px 1px 1px;
      background: var(--border);
      min-height: 2px;
      transition: opacity 0.15s;
    }
    .dcol.has .dbar { background: var(--chart-1, var(--primary)); opacity: 0.72; }
    .dcol.has:hover .dbar { opacity: 1; }
    .dcol.sel .dbar { background: var(--chart-2, var(--primary)); opacity: 1; }
    .dcol.sel .dlbl { color: var(--foreground); font-weight: 600; }
    .dlbl {
      font-family: var(--font-mono, ui-monospace, monospace);
      font-size: 8.5px;
      color: var(--muted-foreground, var(--muted));
      line-height: 1;
    }

    .controls {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: var(--radius, 10px);
      padding: 10px 14px;
      margin-bottom: 12px;
    }
    .ctrl-left, .ctrl-right {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }
    select, input[type="search"] {
      background: var(--secondary);
      border: 1px solid var(--border);
      color: var(--foreground);
      font-size: 12px;
      padding: 5px 8px;
      border-radius: 6px;
      font-family: inherit;
    }
    input[type="range"] {
      width: 100px;
      accent-color: var(--primary);
      cursor: pointer;
    }
    .km-txt {
      font-family: var(--font-mono, ui-monospace, monospace);
      font-size: 11.5px;
      min-width: 48px;
    }

    .tabs {
      display: inline-flex;
      background: var(--secondary);
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 2px;
      gap: 2px;
    }
    .tbtn {
      background: transparent;
      border: none;
      color: var(--muted-foreground, var(--muted));
      font-size: 11.5px;
      font-weight: 500;
      padding: 4px 10px;
      border-radius: 5px;
      cursor: pointer;
      font-family: inherit;
    }
    .tbtn.active {
      background: var(--card);
      color: var(--foreground);
      box-shadow: 0 1px 2px rgba(0,0,0,0.12);
    }

    .film-list {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
    }
    @media (max-width: 600px) {
      .film-list { grid-template-columns: 1fr; }
    }
    .fcard {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: var(--radius, 10px);
      padding: 12px 14px;
      display: flex;
      flex-direction: column;
      gap: 7px;
    }
    .fhead {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 8px;
    }
    .ftitle {
      font-size: 14px;
      font-weight: 600;
      line-height: 1.25;
    }
    .ftitle a:hover { text-decoration: underline; }
    .fmeta {
      font-size: 11.5px;
      color: var(--muted-foreground, var(--muted));
    }
    .badges {
      display: flex;
      flex-wrap: wrap;
      gap: 4px;
    }
    .b {
      font-family: var(--font-mono, ui-monospace, monospace);
      font-size: 10px;
      padding: 1px 6px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--secondary);
      color: var(--secondary-foreground, var(--foreground));
      white-space: nowrap;
    }
    .b.dist { color: var(--chart-2, var(--primary)); border-color: var(--chart-2, var(--border)); }
    .b.lang { color: var(--chart-1, var(--primary)); border-color: var(--chart-1, var(--border)); }

    .vlist {
      display: flex;
      flex-direction: column;
      gap: 5px;
      padding-top: 6px;
      border-top: 1px solid var(--border);
    }
    .vrow {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 8px;
      font-size: 11.5px;
    }
    .vrow .vn { font-weight: 500; }
    .vrow .vc { color: var(--muted-foreground, var(--muted)); }
    .vrow .vd {
      font-family: var(--font-mono, ui-monospace, monospace);
      font-size: 10.5px;
      color: var(--chart-2, var(--muted-foreground));
      white-space: nowrap;
    }
    .pills {
      display: flex;
      flex-direction: column;
      gap: 3px;
      margin-top: 3px;
    }
    .drow {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 3px;
    }
    .dtag {
      font-family: var(--font-mono, ui-monospace, monospace);
      font-size: 9.5px;
      color: var(--muted-foreground, var(--muted));
      min-width: 68px;
    }
    .pill {
      font-family: var(--font-mono, ui-monospace, monospace);
      font-size: 10px;
      padding: 1px 6px;
      border-radius: 5px;
      background: var(--secondary);
      border: 1px solid var(--border);
    }
    .pill:hover { border-color: var(--primary); }
    .exp-btn {
      align-self: flex-start;
      background: none;
      border: none;
      color: var(--primary);
      font-family: inherit;
      font-size: 11px;
      font-weight: 500;
      padding: 2px 0;
      cursor: pointer;
    }
    .exp-btn:hover { text-decoration: underline; }

    .table-wrap { overflow-x: auto; }
    table {
      width: 100%;
      border-collapse: collapse;
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: var(--radius, 10px);
      overflow: hidden;
      font-size: 12px;
    }
    th, td {
      padding: 8px 10px;
      text-align: left;
      border-bottom: 1px solid var(--border);
    }
    th {
      font-size: 10.5px;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--muted-foreground, var(--muted));
      background: var(--secondary);
    }
    tr:last-child td { border-bottom: none; }
    .mono { font-family: var(--font-mono, ui-monospace, monospace); font-size: 11px; white-space: nowrap; }

    .show-more-wrap {
      margin-top: 10px;
      text-align: center;
    }
    .show-more-btn {
      background: var(--secondary);
      border: 1px solid var(--border);
      color: var(--foreground);
      font-family: inherit;
      font-size: 12px;
      font-weight: 500;
      padding: 6px 14px;
      border-radius: 999px;
      cursor: pointer;
    }
    .show-more-btn:hover { border-color: var(--primary); }

    .note {
      margin-top: 10px;
      font-size: 11px;
      color: var(--muted-foreground, var(--muted));
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 6px;
    }
  </style>
</head>
<body>
  <div class="kpi-grid">
    <div class="kpi"><div class="kpi-v accent" id="k-films">0</div><div class="kpi-l">OST / VOSE Films</div></div>
    <div class="kpi"><div class="kpi-v" id="k-sess">0</div><div class="kpi-l">Screenings</div></div>
    <div class="kpi"><div class="kpi-v" id="k-ven">0</div><div class="kpi-l">Venues (≤80 km)</div></div>
    <div class="kpi"><div class="kpi-v" id="k-km">—</div><div class="kpi-l">Closest to Oñati</div></div>
  </div>

  <div class="viz-row">
    <div class="box">
      <div class="box-hdr">
        <span class="box-title">80 km Radar · Oñati</span>
        <span class="box-sub" id="radar-sub">≤ 80 km</span>
      </div>
      <svg id="radar-svg" viewBox="0 0 240 196"></svg>
      <div class="legend">
        <span><i style="background:var(--chart-2, #10b981)"></i>Cineclub</span>
        <span><i style="background:var(--chart-1, #f59e0b)"></i>Arthouse</span>
        <span><i style="background:var(--chart-3, #6366f1)"></i>Filmoteca</span>
        <span><i style="background:var(--chart-4, #94a3b8)"></i>Multiplex</span>
      </div>
    </div>

    <div class="box">
      <div class="box-hdr">
        <span class="box-title">Next 30 Days (Dec 20 – Jan 19)</span>
        <span class="box-sub" id="day-sub">Click bar to filter</span>
      </div>
      <div class="range-bar" id="ranges">
        <button class="chip active" data-r="all">All 30d</button>
        <button class="chip" data-r="today">Today</button>
        <button class="chip" data-r="week">Next 7d</button>
        <button class="chip" data-r="jan">Jan 2027</button>
      </div>
      <div class="strip" id="strip"></div>
      <div class="note">
        <span>Weeks 2–4: Filmotecas, Tabakalera, Bergara/Getxo/Ermua cineclubs &amp; pre-sales.</span>
      </div>
    </div>
  </div>

  <div class="controls">
    <div class="ctrl-left">
      <div class="tabs">
        <button class="tbtn active" data-v="films">By Film</button>
        <button class="tbtn" data-v="agenda">Full Agenda</button>
      </div>
      <select id="s-city"><option value="">All cities</option></select>
      <select id="s-lang"><option value="">All languages</option></select>
      <button class="chip" id="b-expall">Expand all cinemas</button>
    </div>
    <div class="ctrl-right">
      <input id="s-dist" type="range" min="10" max="80" step="5" value="80" />
      <span class="km-txt" id="s-dist-v">≤ 80 km</span>
    </div>
  </div>

  <div id="out"></div>

  <div class="note">
    <span>Live sources: SADE Cines, Golem, Euskadiko Filmategia, Filmoteca de Navarra, Kulturklik Open Data, whatson.movie</span>
    <span>Click any showtime to open tickets/info</span>
  </div>

  <script>
    const DATA = __DATA_JSON__;
    const st = { view: 'films', city: '', lang: 'en', maxKm: 80, range: 'all', date: '', expanded: new Set(), expandAll: false };
    const CAT_COL = {
      cineclub: 'var(--chart-2, #10b981)',
      arthouse: 'var(--chart-1, #f59e0b)',
      filmoteca: 'var(--chart-3, #6366f1)',
      multiplex: 'var(--chart-4, #94a3b8)',
    };

    function fmtD(iso) {
      const [y, m, d] = iso.split('-').map(Number);
      return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', timeZone: 'UTC' });
    }
    function windowDates() {
      const [y, m, d] = DATA.window_start.split('-').map(Number);
      const cur = new Date(Date.UTC(y, m - 1, d));
      const a = [];
      for (let i = 0; i <= DATA.window_days; i++) {
        a.push(cur.toISOString().slice(0, 10));
        cur.setUTCDate(cur.getUTCDate() + 1);
      }
      return a;
    }
    function okDate(iso) {
      if (st.date) return iso === st.date;
      if (st.range === 'today') return iso === DATA.window_start;
      if (st.range === 'week') return iso <= '2026-12-26';
      if (st.range === 'jan') return iso >= '2027-01-01';
      return true;
    }
    function filtered() {
      const films = [], flat = [];
      for (const f of DATA.films) {
        if (st.lang && f.lang !== st.lang) continue;
        const ss = f.sessions.filter(s => {
          const v = DATA.venues[s.venue_id];
          if (!v || v.distance_km > st.maxKm) return false;
          if (st.city && v.city !== st.city) return false;
          return okDate(s.date);
        });
        if (ss.length) {
          const md = Math.min(...ss.map(s => DATA.venues[s.venue_id].distance_km));
          films.push({ ...f, ss, md });
          for (const s of ss) flat.push({ f, s, v: DATA.venues[s.venue_id] });
        }
      }
      return { films, flat };
    }

    function drawRadar(flat) {
      const svg = document.getElementById('radar-svg');
      const cx = 120, cy = 104, R = 82;
      const cosLat = Math.cos(DATA.origin.lat * Math.PI / 180);
      const cnt = {};
      for (const x of flat) cnt[x.v.id] = (cnt[x.v.id] || 0) + 1;

      let h = '';
      for (const km of [20, 40, 60, 80]) {
        const r = (km / 80) * R;
        h += `<circle cx="${cx}" cy="${cy}" r="${r.toFixed(1)}" fill="none" stroke="var(--border)" stroke-dasharray="${km===80?'none':'2 2'}" />`;
        if (km === 40 || km === 80) {
          h += `<text x="${cx-4}" y="${(cy+r-3).toFixed(1)}" text-anchor="end" fill="var(--muted-foreground, var(--muted))" font-size="7.5" font-family="var(--font-mono, monospace)">${km}km</text>`;
        }
      }
      const sr = (st.maxKm / 80) * R;
      h += `<circle cx="${cx}" cy="${cy}" r="${sr.toFixed(1)}" fill="var(--chart-1, var(--primary))" fill-opacity="0.06" stroke="var(--chart-1, var(--primary))" stroke-opacity="0.5" />`;

      const labelPos = {
        'Bergara': [0, -8, 'middle'],
        'Vitoria-Gasteiz': [-6, 12, 'end'],
        'Donostia': [6, -6, 'start'],
        'Bilbao': [-6, -7, 'end'],
        'Pamplona / Iruña': [-6, 12, 'end'],
      };
      const hubs = new Set();
      for (const v of Object.values(DATA.venues)) {
        const dy = (v.lat - DATA.origin.lat) * 111.32;
        const dx = (v.lon - DATA.origin.lon) * 111.32 * cosLat;
        const x = cx + (dx / 80) * R;
        const y = cy - (dy / 80) * R;
        const c = cnt[v.id] || 0;
        const r = c ? Math.min(7, 2.8 + Math.sqrt(c) * 0.9) : 2;
        h += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${r.toFixed(1)}" fill="${CAT_COL[v.category]}" fill-opacity="${c?0.9:0.2}" stroke="var(--card)" stroke-width="0.9"><title>${v.name} (${v.city}) · ${v.distance_km}km · ${c} screenings</title></circle>`;
        if (labelPos[v.city] && !hubs.has(v.city)) {
          hubs.add(v.city);
          const lbl = v.city.replace(' / Iruña', '').replace('-Gasteiz', '');
          const [ox, oy, an] = labelPos[v.city];
          h += `<text x="${(x+ox).toFixed(1)}" y="${(y+oy).toFixed(1)}" text-anchor="${an}" fill="var(--foreground)" font-size="8.5" font-weight="500">${lbl}</text>`;
        }
      }
      h += `<circle cx="${cx}" cy="${cy}" r="3.8" fill="var(--primary)" stroke="var(--card)" stroke-width="1.2" />`;
      h += `<text x="${cx+6}" y="${cy+3}" fill="var(--primary)" font-size="9" font-weight="600">Oñati</text>`;
      svg.innerHTML = h;
      document.getElementById('radar-sub').textContent = `≤ ${st.maxKm} km`;
    }

    function drawStrip() {
      const dates = windowDates();
      const cnt = {};
      for (const f of DATA.films) {
        if (st.lang && f.lang !== st.lang) continue;
        for (const s of f.sessions) {
          const v = DATA.venues[s.venue_id];
          if (!v || v.distance_km > st.maxKm) continue;
          if (st.city && v.city !== st.city) continue;
          cnt[s.date] = (cnt[s.date] || 0) + 1;
        }
      }
      const maxC = Math.max(1, ...Object.values(cnt));
      const el = document.getElementById('strip');
      el.innerHTML = dates.map(iso => {
        const c = cnt[iso] || 0;
        const pct = c ? Math.max(10, Math.round((Math.sqrt(c) / Math.sqrt(maxC)) * 100)) : 4;
        const d = Number(iso.slice(8));
        const lbl = d === 1 ? 'J1' : (d % 2 === 0 || c > 0 ? String(d) : '');
        return `<div class="dcol ${c?'has':''} ${st.date===iso?'sel':''}" data-d="${iso}" title="${fmtD(iso)}: ${c} screenings">
          <div class="dcnt">${c || ''}</div>
          <div class="dbwrap"><div class="dbar" style="height:${pct}%"></div></div>
          <div class="dlbl">${lbl}</div>
        </div>`;
      }).join('');
      el.querySelectorAll('.dcol').forEach(n => n.addEventListener('click', () => {
        const d = n.getAttribute('data-d');
        st.date = st.date === d ? '' : d;
        document.querySelectorAll('#ranges .chip').forEach(b => b.classList.remove('active'));
        if (!st.date) document.querySelector(`#ranges [data-r="${st.range}"]`)?.classList.add('active');
        render();
      }));
      document.getElementById('day-sub').textContent = st.date ? `Day: ${fmtD(st.date)}` : 'Click bar to filter';
    }

    function render() {
      const { films, flat } = filtered();
      const vset = new Set(flat.map(x => x.v.id));
      const cl = flat.length ? Math.min(...flat.map(x => x.v.distance_km)) : null;

      document.getElementById('k-films').textContent = films.length;
      document.getElementById('k-sess').textContent = flat.length;
      document.getElementById('k-ven').textContent = vset.size;
      document.getElementById('k-km').textContent = cl !== null ? `${cl} km` : '—';

      drawRadar(flat);
      drawStrip();

      const out = document.getElementById('out');
      if (!films.length) {
        out.innerHTML = `<div class="box" style="text-align:center;color:var(--muted-foreground)">No screenings match these filters.</div>`;
        return;
      }

      const expAllBtn = document.getElementById('b-expall');
      expAllBtn.style.display = st.view === 'films' ? 'inline-block' : 'none';
      expAllBtn.textContent = st.expandAll ? 'Collapse cinemas' : 'Expand all cinemas';
      expAllBtn.classList.toggle('active', st.expandAll);

      if (st.view === 'films') {
        out.innerHTML = `<div class="film-list">` + films.map(f => {
          const byV = new Map();
          for (const s of f.ss) {
            if (!byV.has(s.venue_id)) byV.set(s.venue_id, []);
            byV.get(s.venue_id).push(s);
          }
          const vEntries = [...byV.entries()].sort((a, b) => DATA.venues[a[0]].distance_km - DATA.venues[b[0]].distance_km);
          const isExp = st.expandAll || st.expanded.has(f.id);
          const shown = isExp ? vEntries : vEntries.slice(0, 2);
          const extraV = vEntries.length - shown.length;
          const meta = [f.year, f.genre, f.runtime ? f.runtime + 'm' : ''].filter(Boolean).join(' · ');

          return `<div class="fcard">
            <div class="fhead">
              <div>
                <div class="ftitle"><a href="${f.info_url}" target="_blank" rel="noopener">${f.title}</a></div>
                ${meta ? `<div class="fmeta">${meta}</div>` : ''}
              </div>
              <div class="badges">
                <span class="b lang">${f.lang_label}</span>
                <span class="b dist">${f.md} km</span>
                ${f.score ? `<span class="b">★${f.score.toFixed(1)}</span>` : ''}
              </div>
            </div>
            <div class="vlist">
              ${shown.map(([vid, ss]) => {
                const v = DATA.venues[vid];
                // Group all showtimes by date — zero truncated showtimes
                const byD = new Map();
                for (const s of ss) {
                  if (!byD.has(s.date)) byD.set(s.date, []);
                  byD.get(s.date).push(s);
                }
                const rows = [...byD.entries()].map(([iso, dss]) =>
                  `<div class="drow"><span class="dtag">${fmtD(iso)}</span>${dss.map(s => `<a class="pill" href="${s.ticket_url}" target="_blank" rel="noopener">${s.time}</a>`).join('')}</div>`
                ).join('');
                return `<div>
                  <div class="vrow"><span><span class="vn">${v.name}</span> <span class="vc">· ${v.city}</span></span><span class="vd">${v.distance_km} km</span></div>
                  <div class="pills">${rows}</div>
                </div>`;
              }).join('')}
              ${vEntries.length > 2 ? `<button class="exp-btn" data-exp="${f.id}">${isExp ? 'Collapse extra cinemas ↑' : `+ ${extraV} more cinema${extraV>1?'s':''} (${f.ss.length} total screenings) ↓`}</button>` : ''}
            </div>
          </div>`;
        }).join('') + `</div>`;
        out.querySelectorAll('[data-exp]').forEach(btn => btn.addEventListener('click', () => {
          const id = btn.getAttribute('data-exp');
          if (st.expandAll) {
            st.expandAll = false;
            st.expanded = new Set(films.map(x => x.id).filter(x => x !== id));
          } else if (st.expanded.has(id)) {
            st.expanded.delete(id);
          } else {
            st.expanded.add(id);
          }
          render();
        }));
      } else {
        const sorted = [...flat].sort((a, b) =>
          a.s.date.localeCompare(b.s.date) || a.s.time.localeCompare(b.s.time) || a.v.distance_km - b.v.distance_km
        );
        out.innerHTML = `<div class="table-wrap"><table>
          <thead><tr><th>Date</th><th>Time</th><th>Film</th><th>Lang</th><th>Venue</th><th>Dist</th></tr></thead>
          <tbody>${sorted.map(({ f, s, v }) => `
            <tr>
              <td class="mono">${fmtD(s.date)}</td>
              <td class="mono">${s.time}</td>
              <td><a href="${s.ticket_url}" target="_blank" rel="noopener" style="font-weight:500">${f.title}</a></td>
              <td class="mono">${f.lang_label}</td>
              <td>${v.name} · ${v.city}</td>
              <td class="mono">${v.distance_km} km</td>
            </tr>`).join('')}
          </tbody>
        </table></div>`;
      }
    }

    // Init selects
    const cities = [...new Set(Object.values(DATA.venues).map(v => v.city))].sort((a, b) =>
      Math.min(...Object.values(DATA.venues).filter(v => v.city === a).map(v => v.distance_km)) -
      Math.min(...Object.values(DATA.venues).filter(v => v.city === b).map(v => v.distance_km))
    );
    for (const c of cities) {
      const km = Math.min(...Object.values(DATA.venues).filter(v => v.city === c).map(v => v.distance_km));
      document.getElementById('s-city').insertAdjacentHTML('beforeend', `<option value="${c}">${c} (${km} km)</option>`);
    }
    const langs = [...new Set(DATA.films.map(f => f.lang))].sort();
    for (const l of langs) {
      const lbl = DATA.films.find(f => f.lang === l).lang_label;
      document.getElementById('s-lang').insertAdjacentHTML('beforeend', `<option value="${l}">${lbl}</option>`);
    }
    if (!langs.includes(st.lang)) st.lang = '';
    document.getElementById('s-lang').value = st.lang;

    document.getElementById('s-city').addEventListener('change', e => { st.city = e.target.value; render(); });
    document.getElementById('s-lang').addEventListener('change', e => { st.lang = e.target.value; render(); });
    document.getElementById('s-dist').addEventListener('input', e => {
      st.maxKm = Number(e.target.value);
      document.getElementById('s-dist-v').textContent = `≤ ${st.maxKm} km`;
      render();
    });
    document.querySelectorAll('#ranges .chip').forEach(b => b.addEventListener('click', () => {
      st.range = b.getAttribute('data-r');
      st.date = '';
      document.querySelectorAll('#ranges .chip').forEach(x => x.classList.remove('active'));
      b.classList.add('active');
      render();
    }));
    document.getElementById('b-expall').addEventListener('click', () => {
      st.expandAll = !st.expandAll;
      if (!st.expandAll) st.expanded.clear();
      render();
    });
    document.querySelectorAll('.tbtn').forEach(b => b.addEventListener('click', () => {
      st.view = b.getAttribute('data-v');
      document.querySelectorAll('.tbtn').forEach(x => x.classList.remove('active'));
      b.classList.add('active');
      render();
    }));

    render();
  </script>
</body>
</html>
"""

out_path = BASE / "thread_view.html"
out_path.write_text(
    HTML_TEMPLATE.replace("__DATA_JSON__", json.dumps(DATA, ensure_ascii=False)),
    encoding="utf-8",
)
print(f"Wrote {out_path} ({out_path.stat().st_size:,} bytes)")
