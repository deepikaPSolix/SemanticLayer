async function addConn() {
  const db_id = document.getElementById('db_id').value.trim();
  const region = document.getElementById('region').value.trim();
  const dsn = document.getElementById('dsn').value.trim();
  const msg = document.getElementById('add_conn_msg');
  msg.innerText = '...';
  const r = await fetch('/api/connections', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({db_id, dsn, region})
  });
  const j = await r.json();
  msg.innerText = j.ok ? 'Saved ✅' : ('Error ❌ ' + (j.error || ''));
  listConns();
}

async function listConns() {
  const r = await fetch('/api/connections');
  const j = await r.json();
  const el = document.getElementById('conns');
  el.innerHTML = '';
  const tbl = document.createElement('table');
  tbl.innerHTML = '<tr><th>db_id</th><th>engine</th><th>region</th><th>enabled</th><th>created_at</th></tr>';
  (j.connections||[]).forEach(c => {
    const tr = document.createElement('tr');
    tr.innerHTML = `<td>${c.db_id}</td><td>${c.engine_name||''}</td><td>${c.region||''}</td><td>${c.enabled}</td><td>${c.created_at}</td>`;
    tbl.appendChild(tr);
  });
  el.appendChild(tbl);
}

async function runQuery() {
  const nl = document.getElementById('nl').value.trim();
  document.getElementById('plan').innerText = 'Planning...';
  const r = await fetch('/api/query', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({nl_query: nl})
  });
  const j = await r.json();
  document.getElementById('plan').innerHTML = '<pre>'+JSON.stringify(j.artifacts, null, 2)+'</pre>';
  const resDiv = document.getElementById('results');
  resDiv.innerHTML = '';
  if (j.results && j.results.per_db) {
    for (const db_id of Object.keys(j.results.per_db)) {
      const card = document.createElement('div');
      card.className = 'card';
      const r = j.results.per_db[db_id];
      card.innerHTML = `<h4>${db_id} <span class="badge">${r.row_count} rows / ${r.elapsed_ms} ms</span></h4>
        <div><strong>SQL</strong><pre>${r.sql_effective}</pre></div>`;
      const tbl = document.createElement('table');
      if (r.columns && r.rows) {
        const thead = document.createElement('thead');
        thead.innerHTML = '<tr>' + r.columns.map(c=>`<th>${c}</th>`).join('') + '</tr>';
        tbl.appendChild(thead);
        const tbody = document.createElement('tbody');
        r.rows.slice(0, 1000).forEach(row => {
          const tr = document.createElement('tr');
          tr.innerHTML = r.columns.map(c=>`<td>${row[c]}</td>`).join('');
          tbody.appendChild(tr);
        });
        tbl.appendChild(tbody);
        card.appendChild(tbl);
      }
      resDiv.appendChild(card);
    }
  }
  if (j.results && j.results.stacked && j.results.stacked.enabled) {
    const card = document.createElement('div');
    card.className = 'card';
    const r = j.results.stacked;
    card.innerHTML = `<h4>Combined (stacked) <span class="badge warn">Display-only; no cross-DB analytics</span>
      <span class="badge">${r.row_count} rows</span></h4>`;
    const tbl = document.createElement('table');
    if (r.columns && r.rows) {
      const thead = document.createElement('thead');
      thead.innerHTML = '<tr>' + r.columns.map(c=>`<th>${c}</th>`).join('') + '</tr>';
      tbl.appendChild(thead);
      const tbody = document.createElement('tbody');
      r.rows.slice(0, 1000).forEach(row => {
        const tr = document.createElement('tr');
        tr.innerHTML = r.columns.map(c=>`<td>${row[c]}</td>`).join('');
        tbody.appendChild(tr);
      });
      tbl.appendChild(tbody);
      card.appendChild(tbl);
    }
    resDiv.appendChild(card);
  }
}

listConns();
