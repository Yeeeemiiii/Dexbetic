<script>
  import { onMount } from 'svelte';

  const W = 700, H = 260, LO = 40, HI = 300;

  let readings = $state([]);
  let meals = $state([]);
  let summary = $state([]);
  let form = $state({ carbs_g: '', fat_g: '', protein_g: '' });
  let error = $state('');
  let importMsg = $state('');
  let glucoseMsg = $state('');
  let hours = $state(24);
  let tStart = $state(null);
  let tEnd = $state(null);

  async function load() {
    try {
      const tl = await (await fetch(`/api/timeline?hours=${hours}`)).json();
      tStart = new Date(tl.start);
      tEnd = new Date(tl.end);
      readings = tl.readings.map((r) => ({ ...r, t: new Date(r.time) }));
      meals = tl.meals.map((m) => ({ ...m, t: new Date(m.time) }));
      summary = await (await fetch(`/api/summary?hours=${hours}`)).json();
      error = '';
    } catch (e) {
      error = 'Could not load data';
    }
  }

  async function logMeal(e) {
    e.preventDefault();
    const body = {};
    for (const [k, v] of Object.entries(form)) if (v !== '') body[k] = Number(v);
    await fetch('/api/meals', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    });
    form = { carbs_g: '', fat_g: '', protein_g: '' };
    load();
  }

  async function importCsv(e) {
    const file = e.target.files[0];
    if (!file) return;
    importMsg = 'Importing…';
    try {
      const text = await file.text();
      const res = await fetch('/api/import/carbetic', { method: 'POST', body: text });
      if (!res.ok) throw new Error(res.status);
      const r = await res.json();
      importMsg = `Added ${r.added}, already there ${r.duplicates}, skipped ${r.skipped}`;
      load();
    } catch (err) {
      importMsg = 'Import failed (check the file, or the token if one is set)';
    }
    e.target.value = '';
  }

  async function importClarity(e) {
    const file = e.target.files[0];
    if (!file) return;
    glucoseMsg = 'Importing…';
    try {
      const res = await fetch('/api/import/clarity', { method: 'POST', body: await file.text() });
      if (res.status === 422) throw new Error((await res.json()).detail);
      if (!res.ok) throw new Error(res.status);
      const r = await res.json();
      glucoseMsg = `Added ${r.added} readings (${r.unit}), already there ${r.duplicates}, skipped ${r.skipped}` +
        (r.first ? `, ${r.first.slice(0, 10)} to ${r.last.slice(0, 10)}` : '');
      load();
    } catch (err) {
      glucoseMsg = `Import failed: ${err.message}`;
    }
    e.target.value = '';
  }

  onMount(() => {
    load();
    const id = setInterval(load, 300000); // every 5 min (G7 reading interval)
    return () => clearInterval(id);
  });

  let last = $derived(readings.at(-1));
  const X = (t) => (tStart && tEnd ? ((t - tStart) / (tEnd - tStart)) * W : 0);
  const Y = (v) => H - ((v - LO) / (HI - LO)) * H;
  let path = $derived(readings.map((r, i) => `${i ? 'L' : 'M'}${X(r.t)},${Y(r.mg_dl)}`).join(' '));
  const fmt = (v) => v ?? '–';
</script>

<main>
  <h2>Glucose + Meals</h2>
  <p class="now">{last ? `Now: ${last.mg_dl} mg/dL ${last.trend}` : 'No data'}</p>
  {#if error}<p class="err">{error}</p>{/if}

  <p>
    Range:
    <select bind:value={hours} onchange={load}>
      <option value={6}>6 h</option><option value={24}>24 h</option><option value={72}>3 days</option>
      <option value={168}>7 days</option><option value={720}>30 days</option>
    </select>
    {#if tEnd}<span class="note">ends {tEnd.toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })}</span>{/if}
  </p>

  <svg viewBox="0 0 {W} {H}" role="img" aria-label="Glucose over the selected period with meals">
    <rect x="0" y={Y(180)} width={W} height={Y(70) - Y(180)} fill="#e8f5e9" />
    <path d={path} fill="none" stroke="#1565c0" stroke-width="2" />
    {#each meals as m}
      <line x1={X(m.t)} x2={X(m.t)} y1="0" y2={H} stroke="#ef6c00" />
      <text x={X(m.t) + 3} y="12" fill="#ef6c00" font-size="11">{m.carbs_g}g</text>
    {/each}
  </svg>

  <form onsubmit={logMeal}>
    <input type="number" step="0.1" placeholder="Carbs g" bind:value={form.carbs_g} required />
    <input type="number" step="0.1" placeholder="Fat g" bind:value={form.fat_g} />
    <input type="number" step="0.1" placeholder="Protein g" bind:value={form.protein_g} />
    <button>Log meal</button>
  </form>

  <p class="import">
    Import Carbetic CSV: <input type="file" accept=".csv,text/csv" onchange={importCsv} />
    {#if importMsg}<span class="note">{importMsg}</span>{/if}
  </p>

  <p class="import">
    Import Dexcom Clarity CSV (glucose): <input type="file" accept=".csv,text/csv" onchange={importClarity} />
    {#if glucoseMsg}<span class="note">{glucoseMsg}</span>{/if}
  </p>

  <h3>After-meal changes</h3>
  <table>
    <thead>
      <tr><th>Time</th><th>Carbs</th><th>Start</th><th>Peak</th><th>Rise</th><th>Min to peak</th></tr>
    </thead>
    <tbody>
      {#each summary as r}
        <tr>
          <td>{new Date(r.time).toLocaleString([], { weekday: 'short', hour: '2-digit', minute: '2-digit' })}</td>
          <td>{r.carbs_g}g</td>
          <td>{fmt(r.start_mg_dl)}</td>
          <td>{fmt(r.peak_mg_dl)}</td>
          <td>{fmt(r.rise_mg_dl)}</td>
          <td>{fmt(r.minutes_to_peak)}</td>
        </tr>
      {/each}
    </tbody>
  </table>

  <p class="note">
    Informational only. This app does not calculate or recommend insulin doses. Dose decisions follow
    your doctor's plan.
  </p>
</main>

<style>
  main { font-family: system-ui, sans-serif; margin: 12px auto; max-width: 720px; padding: 0 12px; }
  svg { width: 100%; height: auto; border: 1px solid #ccc; border-radius: 8px; }
  form { display: flex; gap: 6px; flex-wrap: wrap; margin: 10px 0; }
  input { padding: 8px; width: 90px; }
  button { padding: 8px 14px; }
  table { width: 100%; border-collapse: collapse; }
  th, td { padding: 4px; border-bottom: 1px solid #eee; text-align: left; }
  .note { color: #666; font-size: 0.85em; }
  .import input { width: auto; }
  .err { color: #b71c1c; }
</style>
