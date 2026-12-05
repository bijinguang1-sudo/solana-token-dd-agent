const $ = (id) => document.getElementById(id);

const fmtUsd = (v) => v == null ? "n/a" :
  Math.abs(v) >= 1e9 ? "$" + (v / 1e9).toFixed(2) + "B" :
  Math.abs(v) >= 1e6 ? "$" + (v / 1e6).toFixed(2) + "M" :
  Math.abs(v) >= 1e3 ? "$" + (v / 1e3).toFixed(1) + "K" : "$" + v.toFixed(2);
const fmtPrice = (v) => v == null ? "n/a" :
  v >= 1 ? "$" + v.toFixed(4).replace(/0+$/, "").replace(/\.$/, "") :
  v >= 0.001 ? "$" + v.toFixed(4).replace(/0+$/, "").replace(/\.$/, "") :
  "$" + v.toFixed(8).replace(/0+$/, "").replace(/\.$/, "");
const fmtPct = (v) => v == null ? "n/a" : (v >= 0 ? "+" : "") + v.toFixed(1) + "%";
const fmtNum = (v) => v == null ? "n/a" : Number(v).toLocaleString("en-US");

function dl(el, rows) {
  el.innerHTML = rows.map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join("");
}

function sparkline(series) {
  const svg = $("spark");
  if (!series || series.length < 2) { svg.innerHTML = ""; return; }
  const vals = series.map((p) => p[1]);
  const min = Math.min(...vals), max = Math.max(...vals), pad = (max - min) * 0.08 || max * 0.01;
  const W = 560, H = 150;
  const pts = vals.map((v, i) =>
    `${(i / (vals.length - 1)) * W},${H - ((v - min + pad) / (max - min + 2 * pad)) * H}`).join(" ");
  const up = vals[vals.length - 1] >= vals[0];
  svg.innerHTML =
    `<polyline points="${pts}" fill="none" stroke="${up ? "#14f195" : "#e5484d"}" stroke-width="2.5"/>` +
    `<text x="8" y="16" fill="#93a4bd" font-size="11">30d price (USD)</text>`;
}

function render(r) {
  $("report").classList.remove("hidden");
  $("v-name").textContent = `${r.token.name} (${r.token.symbol})`;
  $("v-mint").textContent = "Mint: " + r.token.mint;
  $("v-reasons").innerHTML = r.verdict.reasons.map((x) => `<li>${x}</li>`).join("");
  $("v-score").textContent = r.verdict.score;
  $("v-band").textContent = r.verdict.band;
  $("v-band").style.color = r.verdict.score < 25 ? "#2fbf71" : r.verdict.score < 50 ? "#f5a623" : "#e5484d";
  $("v-meter-fill").style.width = r.verdict.score + "%";

  $("snap-src").textContent = `[${r.snapshot.source}]`;
  dl($("snapshot"), [
    ["Price", fmtPrice(r.snapshot.price_usd)],
    ["Market cap", fmtUsd(r.snapshot.market_cap_usd)],
    ["FDV", fmtUsd(r.snapshot.fdv_usd)],
    ["24h volume (pools)", fmtUsd(r.snapshot.volume_24h_usd)],
    ["Total supply", fmtNum(r.snapshot.total_supply)],
    ["Holders", fmtNum(r.token.holders_count)],
  ]);

  $("mkt-src").textContent = `[${r.market.source}]`;
  sparkline(r.market.series);
  dl($("market-stats"), [
    ["7d change", fmtPct(r.market.chg_7d_pct)],
    ["30d change", fmtPct(r.market.chg_30d_pct)],
    ["Daily volatility", r.market.volatility_daily_pct == null ? "n/a" : r.market.volatility_daily_pct.toFixed(1) + "%"],
    ["Max drawdown (30d)", r.market.max_drawdown_pct == null ? "n/a" : r.market.max_drawdown_pct.toFixed(1) + "%"],
    ["30d range", fmtPrice(r.market.low_30d) + " – " + fmtPrice(r.market.high_30d)],
    ["Avg daily volume", fmtUsd(r.market.avg_daily_volume_usd)],
  ]);

  $("liq-src").textContent = `[${r.liquidity.source}]`;
  dl($("liquidity"), [
    ["Total liquidity", fmtUsd(r.liquidity.total_reserve_usd)],
    ["Pools tracked", r.liquidity.pools.length],
    ["Top pool share", r.liquidity.top_pool_share_pct == null ? "n/a" : r.liquidity.top_pool_share_pct.toFixed(1) + "%"],
    ["24h vol / liquidity", r.liquidity.volume_liquidity_ratio == null ? "n/a" : r.liquidity.volume_liquidity_ratio.toFixed(2) + "x"],
  ]);
  $("pools-table").innerHTML =
    "<tr><th>Pool</th><th>DEX</th><th>Reserve</th><th>24h vol</th></tr>" +
    r.liquidity.pools.map((p) =>
      `<tr><td>${p.name}</td><td>${p.dex}</td><td>${fmtUsd(p.reserve_usd)}</td><td>${fmtUsd(p.volume_h24)}</td></tr>`).join("");

  $("hold-src").textContent = `[${r.holders.source}]`;
  dl($("holders"), [
    ["Top 1 holder", r.holders.top1_pct == null ? "n/a" : r.holders.top1_pct.toFixed(1) + "%"],
    ["Top 10 holders", r.holders.top10_pct == null ? "n/a" : r.holders.top10_pct.toFixed(1) + "%"],
    ["Holder count", fmtNum(r.holders.count)],
  ]);
  $("holders-table").innerHTML =
    "<tr><th>#</th><th>Wallet</th><th>Share</th></tr>" +
    r.holders.list.map((h, i) =>
      `<tr><td>${i + 1}</td><td>${h.address_short}</td><td>${h.percentage.toFixed(2)}%</td></tr>`).join("");

  $("sec-src").textContent = `[${r.security.source}]`;
  $("flags").innerHTML = r.security.flags.map((f) =>
    `<div class="flag ${f.level}"><b>${f.level === "ok" ? "✓" : f.level === "warn" ? "!" : "✕"} ${f.title} [${f.source}]</b><span>${f.detail}</span></div>`).join("");

  $("rubric-table").innerHTML =
    "<tr><th>Factor</th><th>Points</th><th>Note</th></tr>" +
    r.rubric.map((x) => `<tr><td>${x.factor}</td><td>+${x.points}</td><td>${x.note} [${x.source}]</td></tr>`).join("");

  $("comp-src").textContent = `[${r.comparables.source}]`;
  $("comp-table").innerHTML =
    "<tr><th>Token</th><th>Price</th><th>Market cap</th><th>24h</th></tr>" +
    r.comparables.rows.map((c) =>
      `<tr class="${c.is_self ? "self" : ""}"><td>${c.name} (${c.symbol})</td><td>${fmtPrice(c.price_usd)}</td><td>${fmtUsd(c.market_cap_usd)}</td><td>${fmtPct(c.chg_24h_pct)}</td></tr>`).join("");

  $("sources").innerHTML = r.sources.map((s) =>
    `<li>[${s.id}] ${s.provider} — ${s.endpoint} — fetched ${s.fetched_at} (${s.mode})</li>`).join("");
  $("disclaimer").textContent = r.disclaimer;
  $("md-link").href = "/api/report.md?token=" + encodeURIComponent(r.token.mint);
}

async function run(token) {
  const btn = $("run-btn"), status = $("status");
  btn.disabled = true;
  status.className = "status";
  status.textContent = "Gathering CoinGecko + Solana data and writing the memo…";
  try {
    const res = await fetch("/api/report?token=" + encodeURIComponent(token));
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || res.statusText);
    render(data);
    status.textContent = `Memo generated ${data.generated_at} · ${data.mode} mode`;
    document.getElementById("report").scrollIntoView({ behavior: "smooth" });
  } catch (e) {
    status.className = "status error";
    status.textContent = "Error: " + e.message;
  } finally {
    btn.disabled = false;
  }
}

$("search-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const v = $("token-input").value.trim();
  if (v) run(v);
});
document.querySelectorAll(".chip").forEach((c) =>
  c.addEventListener("click", () => { $("token-input").value = c.dataset.token; run(c.dataset.token); }));

fetch("/api/health").then((r) => r.json()).then((h) => {
  const b = $("mode-badge");
  b.textContent = h.mode === "live" ? "● LIVE DATA" : "● SAMPLE DATA (fixture mode)";
  b.className = "badge" + (h.mode === "live" ? " live" : "");
  if (h.mode !== "live") $("sample-banner").classList.remove("hidden");
});

// Demo helper: the recording script drives captions through this hook.
window.__caption = (text) => {
  const c = $("caption");
  if (!text) { c.classList.add("hidden"); return; }
  c.textContent = text;
  c.classList.remove("hidden");
};
