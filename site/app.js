"use strict";
const $ = (id) => document.getElementById(id);
const pct = (v, d = 1) => (v == null ? "" : `${(100 * v).toFixed(d)}%`);
const num = (v, d = 2) => (v == null ? "" : v.toFixed(d).replace("-", "\u2212"));
const signed = (v) => (v == null ? "" : `${v > 0 ? "+" : "\u2212"}${pct(Math.abs(v))}`);
const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const get = (name) =>
  fetch(`data/${name}.json`, { cache: "no-cache" }).then((r) => {
    if (!r.ok) throw new Error(`${name}: ${r.status}`);
    return r.json();
  });

function table(el, columns, rows) {
  const head = document.createElement("thead").insertRow();
  for (const c of columns) {
    const th = document.createElement("th");
    th.textContent = c.label;
    th.scope = "col";
    if (c.n) th.className = "n";
    head.append(th);
  }
  const body = document.createElement("tbody");
  for (const r of rows) {
    const tr = body.insertRow();
    for (const c of columns) {
      const td = tr.insertCell();
      td.textContent = c.get(r);
      if (c.n) td.className = c.keep ? "n keep" : "n";
    }
  }
  el.replaceChildren(head.parentNode, body);
}

function plotOptions(width) {
  return {
    width,
    style: { background: "transparent", color: css("--ink"), fontSize: "13px" },
  };
}

function board(rows) {
  const box = $("board");
  const width = Math.min(box.clientWidth, 900);
  const narrow = width < 560;
  const blue = css("--series");
  const label = (r) => (narrow ? r.operator_id : `${short(r.name)} (${r.operator_id})`);
  const left = narrow ? 50 : 300;
  const low = Math.min(-0.25, Math.floor(4 * Math.min(...rows.map((r) => Math.max(r.skill_lo, -5)))) / 4);
  box.replaceChildren(
    Plot.plot({
      ...plotOptions(width),
      height: rows.length * 21 + 40,
      marginTop: 30,
      marginLeft: left,
      marginRight: 16,
      ariaLabel: "Skill score by operator, best first. The table below has the same numbers.",
      x: { domain: [low, 1], axis: "top", label: null, ticks: narrow ? 4 : 8, clamp: true },
      y: { domain: rows.map(label), label: null, tickSize: 0 },
      marks: [
        Plot.gridX({ stroke: css("--line"), strokeOpacity: 1 }),
        Plot.ruleX([0], { stroke: css("--muted") }),
        Plot.ruleY(rows, { y: label, x1: "skill_lo", x2: "skill_hi", stroke: blue, strokeWidth: 2, strokeOpacity: 0.45 }),
        Plot.dot(rows, {
          y: label, x: "skill_vs_naive", r: 4.5, stroke: blue, strokeWidth: 2,
          fill: (r) => (r.steady_gap ? css("--surface") : blue),
        }),
        Plot.tip(rows, Plot.pointerY({
          y: label, x: "skill_vs_naive", fill: css("--surface"), stroke: css("--line"),
          title: (r) =>
            `${r.name}\nRank ${r.rank}, skill ${num(r.skill_vs_naive)} (${num(r.skill_lo)} to ${num(r.skill_hi)})` +
            `\nError ${pct(r.wape)} of demand, bias ${signed(r.bias_pct)}`,
        })),
      ],
    }),
  );
  table($("table"), [
    { label: "Rank", n: true, get: (r) => r.rank },
    { label: "Operator", get: (r) => `${r.name} (${r.operator_id})` },
    { label: "Skill", n: true, get: (r) => num(r.skill_vs_naive) },
    { label: "95% interval", n: true, keep: true, get: (r) => `${num(r.skill_lo)} to ${num(r.skill_hi)}` },
    { label: "Error (WAPE)", n: true, get: (r) => pct(r.wape) },
    { label: "Bias", n: true, get: (r) => signed(r.bias_pct) },
    { label: "MAPE", n: true, get: (r) => pct(r.mape) },
    { label: "Hours", n: true, get: (r) => r.n_hours.toLocaleString("en-US") },
  ], rows);
}

function short(name) {
  const cut = name.replace(/,? (Inc\.|LLC|Co\.)/g, "").replace("Public Utility District", "PUD");
  return cut.length > 38 ? `${cut.slice(0, 36).trimEnd()}\u2026` : cut;
}

const LABELS = {
  "1: below 20F": "<20\u00b0F", "2: 20 to 35F": "20\u201335\u00b0", "3: 35 to 50F": "35\u201350\u00b0",
  "4: 50 to 65F": "50\u201365\u00b0", "5: 65 to 80F": "65\u201380\u00b0", "6: 80 to 95F": "80\u201395\u00b0",
  "7: 95F and above": "95\u00b0F+",
};

function bands(rows) {
  const box = $("bands");
  const width = Math.min(box.clientWidth, 720);
  const groups = d3.groups(rows.filter((r) => r.n_hours >= 100), (r) => r.band)
    .map(([band, g]) => {
      const v = g.map((r) => r.wape);
      return { band: LABELS[band] ?? band, key: band, n: v.length, mid: d3.median(v), lo: d3.quantile(v, 0.25), hi: d3.quantile(v, 0.75) };
    })
    .sort((a, b) => d3.ascending(a.key, b.key));
  const blue = css("--series");
  box.replaceChildren(
    Plot.plot({
      ...plotOptions(width),
      style: { ...plotOptions(width).style, fontSize: width < 560 ? "10px" : "13px" },
      height: 300, marginBottom: 40, marginLeft: 44,
      ariaLabel: groups.map((g) => `${g.band}: ${pct(g.mid)}`).join("; "),
      x: { domain: groups.map((g) => g.band), label: null, tickSize: 0 },
      y: { label: "Error, % of demand", tickFormat: (v) => `${Math.round(100 * v)}%`, domain: [0, 1.1 * d3.max(groups, (g) => g.hi)], ticks: 5 },
      marks: [
        Plot.gridY({ stroke: css("--line"), strokeOpacity: 1, ticks: 5 }),
        Plot.ruleX(groups, { x: "band", y1: "lo", y2: "hi", stroke: blue, strokeWidth: 2, strokeOpacity: 0.45 }),
        Plot.dot(groups, { x: "band", y: "mid", r: 5, fill: blue }),
        Plot.text(groups, { x: "band", y: "mid", text: (g) => pct(g.mid), dx: 7, dy: -8, fontSize: 11, textAnchor: "start", fill: css("--ink") }),
        Plot.tip(groups, Plot.pointerX({
          x: "band", y: "mid", fill: css("--surface"), stroke: css("--line"),
          title: (g) => `${g.band}\nMiddle operator ${pct(g.mid)}\nMiddle half ${pct(g.lo)} to ${pct(g.hi)}\n${g.n} operators`,
        })),
      ],
    }),
  );
}

function findingText(f) {
  const m = f.specs.main, s = f.specs.error_over_median_demand;
  const range = (t) => `${num(t.lo)} to ${num(t.hi)}`;
  const clear = (t) => t.lo > 0 || t.hi < 0;
  const none = !clear(m.cdd) && !clear(m.hdd);
  $("finding").textContent =
    (none
      ? "Not in percentage terms, as far as this data can tell. "
      : "In percentage terms, error did change with temperature. ") +
    `Each degree above 65\u00b0F went with a change of ${num(m.cdd.estimate)} percentage points in percentage error ` +
    `(95% interval ${range(m.cdd)}), and each degree below with ${num(m.hdd.estimate)} (${range(m.hdd)}). ` +
    `Demand itself is higher on such days, so the misses are larger in megawatts: error measured against an ` +
    `operator's typical demand was ${num(s.cdd.estimate)} points higher per degree of heat (${range(s.cdd)}) and ` +
    `${num(s.hdd.estimate)} per degree of cold (${range(s.hdd)}).`;
}

async function main() {
  const score = await get("scorecard");
  const made = new Date(score.generated_at);
  const hours = (Date.now() - made) / 36e5;
  if (hours > 48) {
    $("stale").hidden = false;
    $("stale").textContent = `These scores are ${Math.floor(hours / 24)} days old. The daily refresh has not run.`;
  }
  const date = (d) => d.toLocaleDateString("en-US", { year: "numeric", month: "long", day: "numeric", timeZone: "UTC" });
  $("updated").textContent = `Last refreshed ${date(made)}, with data through ${date(new Date(score.data_through))} (UTC).`;
  const [a, b, c] = score.rows;
  const beat = score.rows.filter((r) => r.skill_lo > 0).length;
  $("answer").textContent =
    `${a.name} leads the last 12 months: its forecast error was ${Math.round(100 * a.skill_vs_naive)}% smaller than ` +
    `simply reusing last week's demand. ${short(b.name)} and ${short(c.name)} follow. ` +
    `${beat} of ${score.rows.length} ranked operators clearly beat last week.`;

  let rows = score.rows;
  const draw = () => board(rows);
  $("windows").addEventListener("change", (e) => { rows = score[e.target.value]; draw(); });
  draw();
  table($("excluded"), [
    { label: "Operator", get: (r) => `${r.name} (${r.operator_id})` },
    { label: "Reason", get: (r) => r.reason },
  ], score.excluded);

  const [weather, finding, recon] = await Promise.all([get("bands"), get("finding"), get("reconciliation")]);
  bands(weather.rows);
  findingText(finding);
  const us = recon.rows.find((r) => r.region === "US48");
  $("recon").textContent =
    `On the middle day, the operators' reported demand differs from EIA's own Lower 48 total by ` +
    `${us.median_abs_diff_pct.toFixed(4)}%. On the worst day, ${us.worst_day}, one operator's impossible reading ` +
    `put the sum ${Math.round(us.worst_diff_pct).toLocaleString("en-US")}% off. Such hours are flagged and never scored.`;

  let last = innerWidth;
  const redraw = () => { draw(); bands(weather.rows); };
  addEventListener("resize", () => { if (innerWidth !== last) { last = innerWidth; redraw(); } });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", redraw);
}

main().catch((e) => {
  $("stale").hidden = false;
  $("stale").textContent = "The scores could not be loaded. Try again in a few minutes.";
  console.error(e);
});
