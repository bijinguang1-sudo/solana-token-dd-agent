"""Data access layer.

Every fetch returns ``(payload, source)`` where ``source`` records the
provider, the exact endpoint, and when it was fetched, so the memo can cite
each figure. In fixture mode the same shapes come from ``fixtures.py`` and
the source is marked ``mode: "fixture"``.
"""
from datetime import datetime, timezone

import httpx

from . import config, fixtures


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


class SourceLog:
    """Collects sources and hands out citation ids (S1, S2, ...)."""

    def __init__(self):
        self.sources = []

    def add(self, provider: str, endpoint: str, mode: str) -> str:
        sid = f"S{len(self.sources) + 1}"
        self.sources.append(
            {"id": sid, "provider": provider, "endpoint": endpoint, "fetched_at": _now(), "mode": mode}
        )
        return sid


class CoinGecko:
    def __init__(self, log: SourceLog):
        self.log = log
        self.live = config.live_mode()
        self.client = httpx.Client(
            base_url=config.CG_PRO_BASE,
            headers={"x-cg-pro-api-key": config.COINGECKO_API_KEY, "accept": "application/json"},
            timeout=20,
            trust_env=False,
        )

    def _get(self, path: str, params: dict | None = None):
        resp = self.client.get(path, params=params or {})
        resp.raise_for_status()
        return resp.json()

    # -- identity ---------------------------------------------------------
    def search(self, query: str):
        if self.live:
            sid = self.log.add("CoinGecko", f"GET /search?query={query}", "live")
            data = self._get("/search", {"query": query})
            coins = [
                {"cg_id": c["id"], "symbol": c["symbol"].upper(), "name": c["name"]}
                for c in data.get("coins", [])[:8]
            ]
            return coins, sid
        sid = self.log.add("CoinGecko (sample)", "fixture registry search", "fixture")
        q = query.lower()
        coins = [
            {"cg_id": t["cg_id"], "symbol": t["symbol"], "name": t["name"]}
            for t in fixtures.TOKENS.values()
            if q in t["symbol"].lower() or q in t["name"].lower() or q in t["cg_id"]
        ]
        return coins, sid

    def fixture_by_mint(self, mint: str):
        for t in fixtures.TOKENS.values():
            if t["mint"] == mint:
                return t
        return None

    def fixture_by_id(self, cg_id: str):
        return fixtures.TOKENS.get(cg_id)

    # -- market / onchain data -------------------------------------------
    def token_onchain(self, mint: str):
        if self.live:
            path = f"/onchain/networks/solana/tokens/{mint}"
            sid = self.log.add("CoinGecko", f"GET {path}", "live")
            return self._get(path), sid
        sid = self.log.add("CoinGecko (sample)", f"GET /onchain/networks/solana/tokens/{mint} (fixture)", "fixture")
        return fixtures.token_info_payload(self.fixture_by_mint(mint)), sid

    def token_info(self, mint: str):
        """Token metadata incl. holders count and mint/freeze authority."""
        if self.live:
            path = f"/onchain/networks/solana/tokens/{mint}/info"
            sid = self.log.add("CoinGecko", f"GET {path}", "live")
            try:
                return self._get(path), sid
            except httpx.HTTPError:
                return None, sid
        sid = self.log.add("CoinGecko (sample)", f"GET /onchain/networks/solana/tokens/{mint}/info (fixture)", "fixture")
        t = self.fixture_by_mint(mint)
        return (fixtures.token_metadata_payload(t) if t else None), sid

    def pools(self, mint: str):
        if self.live:
            path = f"/onchain/networks/solana/tokens/{mint}/pools"
            sid = self.log.add("CoinGecko", f"GET {path}", "live")
            return self._get(path, {"page": 1}), sid
        sid = self.log.add("CoinGecko (sample)", f"GET /onchain/networks/solana/tokens/{mint}/pools (fixture)", "fixture")
        return self.fixture_by_mint(mint)["pools"], sid

    def top_holders(self, mint: str):
        if self.live:
            path = f"/onchain/networks/solana/tokens/{mint}/top_holders"
            sid = self.log.add("CoinGecko", f"GET {path}", "live")
            try:
                return self._get(path), sid
            except httpx.HTTPError:
                return None, sid
        sid = self.log.add("CoinGecko (sample)", f"GET /onchain/networks/solana/tokens/{mint}/top_holders (fixture)", "fixture")
        return self.fixture_by_mint(mint)["holders"], sid

    def market_chart(self, cg_id: str, days: int = 30):
        if self.live:
            path = f"/coins/{cg_id}/market_chart"
            sid = self.log.add("CoinGecko", f"GET {path}?vs_currency=usd&days={days}", "live")
            return self._get(path, {"vs_currency": "usd", "days": days}), sid
        sid = self.log.add("CoinGecko (sample)", f"GET /coins/{cg_id}/market_chart (fixture)", "fixture")
        return self.fixture_by_id(cg_id)["chart"], sid

    def ohlc(self, cg_id: str, days: int = 30):
        if self.live:
            path = f"/coins/{cg_id}/ohlc"
            sid = self.log.add("CoinGecko", f"GET {path}?vs_currency=usd&days={days}", "live")
            return self._get(path, {"vs_currency": "usd", "days": days}), sid
        sid = self.log.add("CoinGecko (sample)", f"GET /coins/{cg_id}/ohlc (fixture)", "fixture")
        return self.fixture_by_id(cg_id)["ohlc"], sid

    def comparables(self, category: str = "solana-ecosystem", limit: int = 8):
        if self.live:
            sid = self.log.add(
                "CoinGecko", f"GET /coins/markets?category={category}&order=market_cap_desc", "live"
            )
            data = self._get(
                "/coins/markets",
                {"vs_currency": "usd", "category": category, "order": "market_cap_desc", "per_page": limit, "page": 1},
            )
            return data, sid
        sid = self.log.add("CoinGecko (sample)", f"GET /coins/markets?category={category} (fixture)", "fixture")
        return fixtures.COMPARABLES[:limit], sid


class SolanaRPC:
    def __init__(self, log: SourceLog):
        self.log = log
        self.live = config.live_mode()
        self.client = httpx.Client(timeout=15, trust_env=False)

    def _call(self, method: str, params: list):
        last_err = None
        for attempt in range(2):  # public RPC rate-limits; one retry
            try:
                resp = self.client.post(
                    config.SOLANA_RPC_URL,
                    json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
                )
                resp.raise_for_status()
                body = resp.json()
                if "error" in body:
                    raise RuntimeError(str(body["error"]))
                return body["result"]
            except Exception as e:  # noqa: BLE001 - retried once, then surfaced
                last_err = e
                if attempt == 0:
                    import time

                    time.sleep(1.0)
        raise last_err

    def mint_info(self, mint: str):
        """Returns {mint_authority, freeze_authority, decimals, supply} or None."""
        if not self.live:
            sid = self.log.add("Solana RPC (sample)", "getAccountInfo (fixture)", "fixture")
            t = next((x for x in fixtures.TOKENS.values() if x["mint"] == mint), None)
            if t is None:
                return None, sid
            return {
                "mint_authority": t["rpc"]["mint_authority"],
                "freeze_authority": t["rpc"]["freeze_authority"],
                "decimals": t["decimals"],
                "supply": t["supply"],
            }, sid
        sid = self.log.add("Solana RPC", f"getAccountInfo({mint}) via {config.SOLANA_RPC_URL}", "live")
        try:
            result = self._call("getAccountInfo", [mint, {"encoding": "jsonParsed"}])
            info = result["value"]["data"]["parsed"]["info"]
            return {
                "mint_authority": info.get("mintAuthority"),
                "freeze_authority": info.get("freezeAuthority"),
                "decimals": info.get("decimals"),
                "supply": int(info.get("supply", 0)) / (10 ** info.get("decimals", 0)),
            }, sid
        except Exception:
            return None, sid

    def largest_accounts(self, mint: str):
        """Top token accounts by balance: [{address, ui_amount}] or None."""
        if not self.live:
            return None, None  # fixture holder data comes from CoinGecko side
        sid = self.log.add("Solana RPC", f"getTokenLargestAccounts({mint})", "live")
        try:
            result = self._call("getTokenLargestAccounts", [mint])
            return [
                {"address": a["address"], "ui_amount": a.get("uiAmount")}
                for a in result.get("value", [])
            ], sid
        except Exception:
            return None, sid
