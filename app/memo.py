"""Due-diligence analysis: turns sourced data into a memo.

All figures are computed from the fetched payloads; nothing is invented.
Each metric group carries the citation id of the source it came from.
"""
import math
import statistics
from datetime import datetime, timezone

from .coingecko import CoinGecko, SolanaRPC, SourceLog


def _f(v, default=None):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def fmt_usd(v):
    if v is None:
        return "n/a"
    if abs(v) >= 1e9:
        return f"${v / 1e9:,.2f}B"
    if abs(v) >= 1e6:
        return f"${v / 1e6:,.2f}M"
    if abs(v) >= 1e3:
        return f"${v / 1e3:,.1f}K"
    return f"${v:,.2f}"


def fmt_price(v):
    if v is None:
        return "n/a"
    if v >= 0.001:
        return f"${v:,.4f}".rstrip("0").rstrip(".")
    return f"${v:.8f}".rstrip("0").rstrip(".")


def fmt_pct(v):
    return "n/a" if v is None else f"{v:+.1f}%"


def _parse_pools(payload):
    pools = []
    for p in (payload or {}).get("data", []):
        a = p.get("attributes", {})
        dex = (
            p.get("relationships", {}).get("dex", {}).get("data", {}).get("id", "unknown")
        )
        pools.append(
            {
                "name": a.get("name", "?"),
                "dex": dex,
                "reserve_usd": _f(a.get("reserve_in_usd"), 0.0),
                "volume_h24": _f((a.get("volume_usd") or {}).get("h24"), 0.0),
                "buys_h24": (a.get("transactions", {}).get("h24", {}) or {}).get("buys"),
                "sells_h24": (a.get("transactions", {}).get("h24", {}) or {}).get("sells"),
                "created_at": a.get("pool_created_at"),
            }
        )
    pools.sort(key=lambda x: x["reserve_usd"], reverse=True)
    return pools


STABLECOINS = {"USDT", "USDC", "DAI", "USDG", "PYUSD", "FDUSD", "USDS", "USDE", "USDY", "USYC", "USD1", "PAXG", "XAUT"}
# Wrapped/bridged assets and dollar-pegged funds: ecosystem residents, but not
# meaningful comparables for a native token's risk memo.
WRAPPED_OR_PEGGED = {"WBTC", "CBBTC", "WETH", "WSTETH", "CBETH", "RETH", "SOLVBTC", "LBTC", "BUIDL", "OUSD", "SUSDE", "USDGO", "USTB", "JAAA"}


def _parse_holders(payload):
    # Live shape: data.attributes.holders[]; tolerate a list-shaped data too.
    data = (payload or {}).get("data")
    if isinstance(data, dict):
        rows = data.get("attributes", {}).get("holders", [])
    elif isinstance(data, list):
        rows = [h.get("attributes", {}) for h in data]
    else:
        rows = []
    holders = []
    for a in rows:
        pct = _f(a.get("percentage"))
        if pct is None:
            continue
        addr = a.get("address", "")
        holders.append(
            {
                "rank": a.get("rank"),
                "address": addr,
                "address_short": (addr[:4] + "…" + addr[-4:]) if len(addr) > 10 else addr,
                "percentage": pct,
            }
        )
    holders.sort(key=lambda x: x["percentage"], reverse=True)
    return holders


def _market_stats(chart):
    prices = [(int(ts), float(p)) for ts, p in chart.get("prices", []) if p]
    if len(prices) < 2:
        return None
    vals = [p for _, p in prices]
    last = vals[-1]

    def chg(days):
        idx = max(0, len(vals) - 1 - days)
        base = vals[idx]
        return (last / base - 1) * 100 if base else None

    returns = [vals[i] / vals[i - 1] - 1 for i in range(1, len(vals)) if vals[i - 1]]
    vol = statistics.pstdev(returns) * 100 if len(returns) > 1 else None
    peak, max_dd = vals[0], 0.0
    for v in vals:
        peak = max(peak, v)
        max_dd = min(max_dd, v / peak - 1)
    vols = [float(v) for _, v in chart.get("total_volumes", [])]
    return {
        "series": [[ts, p] for ts, p in prices],
        "last_price": last,
        "chg_7d_pct": chg(7),
        "chg_30d_pct": chg(30),
        "volatility_daily_pct": vol,
        "max_drawdown_pct": max_dd * 100,
        "high_30d": max(vals),
        "low_30d": min(vals),
        "avg_daily_volume_usd": (sum(vols) / len(vols)) if vols else None,
    }


def _age_days(pools):
    dates = []
    for p in pools:
        raw = p.get("created_at")
        if not raw:
            continue
        try:
            dates.append(datetime.fromisoformat(raw.replace("Z", "+00:00")))
        except ValueError:
            pass
    if not dates:
        return None
    return (datetime.now(timezone.utc) - min(dates)).days


def build_report(query: str) -> dict:
    """Resolve `query` (mint, CoinGecko id, or symbol) and build the memo."""
    log = SourceLog()
    cg = CoinGecko(log)
    rpc = SolanaRPC(log)
    mode = "live" if cg.live else "fixture"

    # --- resolve identity -------------------------------------------------
    token = None
    if not cg.live:
        token = cg.fixture_by_mint(query) or cg.fixture_by_id(query.lower())
        if token is None:
            coins, _ = cg.search(query)
            if coins:
                token = cg.fixture_by_id(coins[0]["cg_id"])
        if token is None:
            raise LookupError(
                "Sample mode only includes BONK, JUP and WIF. Add a CoinGecko API key for live lookups."
            )
        mint, cg_id = token["mint"], token["cg_id"]
    else:
        if 32 <= len(query) <= 44 and query.isalnum():
            mint = query
            payload, _ = cg.token_onchain(mint)
            cg_id = payload["data"]["attributes"].get("coingecko_coin_id")
            if not cg_id:
                raise LookupError("Token found onchain but has no CoinGecko listing yet.")
        else:
            coins, _ = cg.search(query)
            if not coins:
                raise LookupError(f"No CoinGecko match for '{query}'.")
            cg_id = coins[0]["cg_id"]
            detail = cg._get(f"/coins/{cg_id}", {"localization": "false", "tickers": "false",
                                                  "market_data": "false", "community_data": "false",
                                                  "developer_data": "false"})
            mint = (detail.get("platforms") or {}).get("solana")
            if not mint:
                raise LookupError(f"{coins[0]['name']} has no Solana mint on CoinGecko.")

    # --- fetch ------------------------------------------------------------
    onchain, s_onchain = cg.token_onchain(mint)
    info_payload, s_info = cg.token_info(mint)
    pools_payload, s_pools = cg.pools(mint)
    holders_payload, s_holders = cg.top_holders(mint)
    chart, s_chart = cg.market_chart(cg_id)
    ohlc, s_ohlc = cg.ohlc(cg_id)
    comps, s_comps = cg.comparables(limit=30)
    mint_info, s_rpc = rpc.mint_info(mint)

    attrs = onchain["data"]["attributes"]
    info_attrs = ((info_payload or {}).get("data") or {}).get("attributes", {})
    pools = _parse_pools(pools_payload)
    holders = _parse_holders(holders_payload)
    stats = _market_stats(chart)

    total_liq = sum(p["reserve_usd"] for p in pools)
    total_vol24 = sum(p["volume_h24"] for p in pools)
    top_pool_share = (pools[0]["reserve_usd"] / total_liq * 100) if pools and total_liq else None
    top1 = holders[0]["percentage"] if holders else None
    top10 = sum(h["percentage"] for h in holders[:10]) if holders else None
    age = _age_days(pools)
    holders_count = (
        _f((info_attrs.get("holders") or {}).get("count"))
        or _f(attrs.get("holders"))
        or (token or {}).get("holders_count")
    )

    # Authority checks prefer the chain (RPC); CoinGecko token info is the
    # documented fallback when the RPC endpoint is unreachable.
    auth = mint_info
    auth_source = s_rpc
    auth_via_info = False
    if auth is None and "mint_authority" in info_attrs:
        def _authority(value):
            # CoinGecko token info reports "no" for a revoked authority.
            if value is None or str(value).strip().lower() in ("no", "none", "", "false"):
                return None
            return value

        auth = {
            "mint_authority": _authority(info_attrs.get("mint_authority")),
            "freeze_authority": _authority(info_attrs.get("freeze_authority")),
            "supply": None,
        }
        auth_source = s_info
        auth_via_info = True
    total_supply = (auth or {}).get("supply") or _f(attrs.get("normalized_total_supply"))

    # --- flags + rubric ---------------------------------------------------
    flags, rubric, score = [], [], 0

    def flag(level, title, detail, sid):
        flags.append({"level": level, "title": title, "detail": detail, "source": sid})

    def add(factor, points, note, sid):
        nonlocal score
        score += points
        rubric.append({"factor": factor, "points": points, "note": note, "source": sid})

    if auth is None:
        flag("warn", "Mint account not verified", "Solana RPC lookup failed; authority status unknown.", s_rpc)
        add("Mint authority", 10, "unknown — RPC unavailable", s_rpc)
    elif auth["mint_authority"]:
        flag("risk", "Mint authority active", "The mint authority can create new supply at any time.", auth_source)
        add("Mint authority", 25, "active — supply can be inflated", auth_source)
    else:
        flag("ok", "Mint authority revoked", "Supply cannot be inflated by the mint authority.", auth_source)
        add("Mint authority", 0, "revoked", auth_source)
    if auth_via_info:
        flag(
            "warn",
            "Solana RPC unavailable",
            "Mint/freeze authorities taken from CoinGecko token info instead of the chain.",
            s_info,
        )

    if auth and auth["freeze_authority"]:
        flag("risk", "Freeze authority active", "Token accounts can be frozen by the freeze authority.", auth_source)
        add("Freeze authority", 15, "active — accounts can be frozen", auth_source)
    elif auth:
        flag("ok", "No freeze authority", "Accounts cannot be frozen by an authority.", auth_source)
        add("Freeze authority", 0, "none", auth_source)

    if top10 is not None:
        if top10 > 50:
            flag("risk", "High holder concentration", f"Top 10 holders control {top10:.1f}% of supply.", s_holders)
            add("Holder concentration", 20, f"top 10 = {top10:.1f}%", s_holders)
        elif top10 > 30:
            flag("warn", "Elevated holder concentration", f"Top 10 holders control {top10:.1f}% of supply.", s_holders)
            add("Holder concentration", 12, f"top 10 = {top10:.1f}%", s_holders)
        elif top10 > 15:
            add("Holder concentration", 6, f"top 10 = {top10:.1f}%", s_holders)
        else:
            flag("ok", "Holder base looks distributed", f"Top 10 holders control {top10:.1f}% of supply.", s_holders)
            add("Holder concentration", 0, f"top 10 = {top10:.1f}%", s_holders)

    if total_liq < 50_000:
        flag("risk", "Very thin liquidity", f"Total pool liquidity is {fmt_usd(total_liq)}.", s_pools)
        add("Liquidity depth", 20, fmt_usd(total_liq), s_pools)
    elif total_liq < 250_000:
        flag("warn", "Thin liquidity", f"Total pool liquidity is {fmt_usd(total_liq)}.", s_pools)
        add("Liquidity depth", 12, fmt_usd(total_liq), s_pools)
    elif total_liq < 1_000_000:
        add("Liquidity depth", 6, fmt_usd(total_liq), s_pools)
    else:
        flag("ok", "Deep liquidity", f"{fmt_usd(total_liq)} across {len(pools)} pools.", s_pools)
        add("Liquidity depth", 0, fmt_usd(total_liq), s_pools)

    vol = stats["volatility_daily_pct"] if stats else None
    if vol is not None:
        if vol > 8:
            flag("warn", "High volatility", f"Daily volatility over 30d is {vol:.1f}%.", s_chart)
            add("Volatility (30d)", 10, f"{vol:.1f}% daily", s_chart)
        elif vol > 5:
            add("Volatility (30d)", 5, f"{vol:.1f}% daily", s_chart)
        else:
            add("Volatility (30d)", 0, f"{vol:.1f}% daily", s_chart)

    if age is not None:
        if age < 30:
            flag("warn", "Very new token", f"Oldest pool is {age} days old.", s_pools)
            add("Token age", 10, f"{age} days", s_pools)
        elif age < 90:
            add("Token age", 5, f"{age} days", s_pools)
        else:
            add("Token age", 0, f"{age} days", s_pools)

    if score < 25:
        band = "Lower risk"
    elif score < 50:
        band = "Moderate risk"
    elif score < 75:
        band = "Elevated risk"
    else:
        band = "High risk"

    reasons = [f["title"] for f in flags if f["level"] in ("risk", "warn")][:3]
    if not reasons:
        reasons = ["No major red flags in the checks performed"]

    return {
        "token": {
            "name": attrs.get("name"),
            "symbol": attrs.get("symbol"),
            "mint": mint,
            "cg_id": cg_id,
            "decimals": attrs.get("decimals"),
            "holders_count": int(holders_count) if holders_count else None,
        },
        "mode": mode,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "verdict": {"band": band, "score": score, "reasons": reasons},
        "snapshot": {
            "price_usd": _f(attrs.get("price_usd")) or (stats or {}).get("last_price"),
            "market_cap_usd": _f(attrs.get("market_cap_usd")),
            "fdv_usd": _f(attrs.get("fdv_usd")),
            "volume_24h_usd": total_vol24,
            "total_supply": total_supply,
            "source": s_onchain,
        },
        "market": {**(stats or {}), "ohlc": ohlc, "source": s_chart, "ohlc_source": s_ohlc},
        "liquidity": {
            "total_reserve_usd": total_liq,
            "top_pool_share_pct": top_pool_share,
            "volume_liquidity_ratio": (total_vol24 / total_liq) if total_liq else None,
            "pools": pools,
            "source": s_pools,
        },
        "holders": {
            "top1_pct": top1,
            "top10_pct": top10,
            "count": int(holders_count) if holders_count else None,
            "list": holders[:10],
            "source": s_holders,
        },
        "security": {
            "mint_authority": (auth or {}).get("mint_authority"),
            "freeze_authority": (auth or {}).get("freeze_authority"),
            "age_days": age,
            "flags": flags,
            "source": auth_source,
        },
        "comparables": {
            "rows": [
                {
                    "name": c.get("name"),
                    "symbol": (c.get("symbol") or "").upper(),
                    "price_usd": c.get("current_price"),
                    "market_cap_usd": c.get("market_cap"),
                    "chg_24h_pct": c.get("price_change_percentage_24h"),
                    "is_self": c.get("id") == cg_id,
                }
                for c in comps
                if c.get("id") == cg_id
                or (
                    (c.get("symbol") or "").upper() not in STABLECOINS | WRAPPED_OR_PEGGED
                    and "USD" not in (c.get("symbol") or "").upper()
                    and "wrapped" not in (c.get("name") or "").lower()
                )
            ][:8],
            "source": s_comps,
        },
        "rubric": rubric,
        "sources": log.sources,
        "disclaimer": "Automated summary of public data for research only — not financial advice. "
        + ("Sample data shown (fixture mode)." if mode == "fixture" else "Live data."),
    }


def to_markdown(r: dict) -> str:
    t, v, s = r["token"], r["verdict"], r["snapshot"]
    m, liq, h, sec = r["market"], r["liquidity"], r["holders"], r["security"]
    lines = [
        f"# Due-diligence memo: {t['name']} ({t['symbol']})",
        f"Mint: `{t['mint']}` · Generated {r['generated_at']} · Mode: {r['mode']}",
        "",
        f"## Verdict — {v['band']} (score {v['score']}/100)",
        *[f"- {x}" for x in v["reasons"]],
        "",
        "## Snapshot",
        f"- Price: {fmt_price(s['price_usd'])} [{s['source']}]",
        f"- Market cap: {fmt_usd(s['market_cap_usd'])} · FDV: {fmt_usd(s['fdv_usd'])} [{s['source']}]",
        f"- 24h volume (pools): {fmt_usd(s['volume_24h_usd'])} [{liq['source']}]",
        f"- Total supply: {s['total_supply']:,.0f}" if s["total_supply"] else "- Total supply: n/a",
        "",
        "## Market behaviour (30d)",
        f"- 7d change: {fmt_pct(m.get('chg_7d_pct'))} · 30d change: {fmt_pct(m.get('chg_30d_pct'))} [{m['source']}]",
        f"- Daily volatility: {m.get('volatility_daily_pct'):.1f}% · Max drawdown: {m.get('max_drawdown_pct'):.1f}%"
        if m.get("volatility_daily_pct") is not None
        else "- Volatility: n/a",
        "",
        "## Liquidity",
        f"- Total reserve: {fmt_usd(liq['total_reserve_usd'])} across {len(liq['pools'])} pools [{liq['source']}]",
    ]
    for p in liq["pools"]:
        lines.append(f"  - {p['name']} on {p['dex']}: {fmt_usd(p['reserve_usd'])} reserve, {fmt_usd(p['volume_h24'])} 24h vol")
    lines += [
        "",
        "## Holders",
        f"- Top 1: {h['top1_pct']:.1f}% · Top 10: {h['top10_pct']:.1f}% [{h['source']}]"
        if h["top10_pct"] is not None
        else "- Holder data unavailable",
        "",
        "## Security flags",
    ]
    for f in sec["flags"]:
        lines.append(f"- [{f['level'].upper()}] {f['title']} — {f['detail']} [{f['source']}]")
    comps = r.get("comparables", {})
    lines += ["", "## Category comparables (Solana ecosystem, by market cap)"]
    if comps.get("rows"):
        for c in comps["rows"]:
            mark = " ← this token" if c.get("is_self") else ""
            lines.append(
                f"- {c['name']} ({c['symbol']}): {fmt_price(c.get('price_usd'))}, "
                f"mcap {fmt_usd(c.get('market_cap_usd'))}, 24h {fmt_pct(c.get('chg_24h_pct'))}{mark} [{comps['source']}]"
            )
        lines.append("- Stablecoins, wrapped assets and dollar-pegged funds are filtered out.")
    else:
        lines.append("- Comparables unavailable")
    lines += ["", "## Risk rubric"]
    for row in r["rubric"]:
        lines.append(f"- {row['factor']}: +{row['points']} ({row['note']}) [{row['source']}]")
    lines += ["", "## Sources"]
    for src in r["sources"]:
        lines.append(f"- [{src['id']}] {src['provider']} — {src['endpoint']} — fetched {src['fetched_at']} ({src['mode']})")
    lines += ["", f"_{r['disclaimer']} Data by CoinGecko._"]
    return "\n".join(lines)
