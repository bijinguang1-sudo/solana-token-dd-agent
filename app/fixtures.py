"""Fixture (sample) data for offline/demo mode.

These are *sample* payloads written in the same shapes the CoinGecko API and
Solana RPC return, so the full pipeline runs without an API key. Every number
here is illustrative sample data — the UI labels it as such, and live mode
replaces it with real API responses. Price series are generated with a seeded
random walk so the demo is stable across runs.
"""
import random
from datetime import datetime, timedelta, timezone

DAY_MS = 86_400_000


def _series(end_price: float, days: int, drift: float, vol: float, seed: int):
    """Deterministic daily price walk ending at end_price."""
    rng = random.Random(seed)
    prices = [end_price]
    for _ in range(days):
        step = rng.gauss(drift, vol)
        prices.append(max(prices[-1] / (1 + step), end_price * 1e-4))
    prices.reverse()
    now = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    start = now - timedelta(days=days)
    ts = [int((start + timedelta(days=i)).timestamp() * 1000) for i in range(days + 1)]
    return ts, prices


def _market_chart(end_price, supply, drift, vol, seed, vol_base):
    ts, prices = _series(end_price, 30, drift, vol, seed)
    rng = random.Random(seed + 7)
    return {
        "prices": [[t, round(p, 10)] for t, p in zip(ts, prices)],
        "market_caps": [[t, round(p * supply, 2)] for t, p in zip(ts, prices)],
        "total_volumes": [
            [t, round(vol_base * (0.6 + rng.random() * 0.9), 2)] for t in ts
        ],
    }


def _ohlc(end_price, drift, vol, seed):
    ts, closes = _series(end_price, 30, drift, vol, seed)
    rng = random.Random(seed + 13)
    rows = []
    for i, c in enumerate(closes):
        o = closes[i - 1] if i else c * (1 - rng.gauss(0, vol / 2))
        hi = max(o, c) * (1 + abs(rng.gauss(0, vol / 2)))
        lo = min(o, c) * (1 - abs(rng.gauss(0, vol / 2)))
        rows.append([ts[i], round(o, 10), round(hi, 10), round(lo, 10), round(c, 10)])
    return rows


def _pools(specs):
    data = []
    for i, (name, dex, reserve, vol24, buys, sells, created) in enumerate(specs):
        data.append(
            {
                "id": f"solana_pool{i}",
                "type": "pool",
                "attributes": {
                    "name": name,
                    "pool_created_at": created,
                    "reserve_in_usd": str(reserve),
                    "volume_usd": {"h24": str(vol24)},
                    "transactions": {"h24": {"buys": buys, "sells": sells}},
                },
                "relationships": {"dex": {"data": {"id": dex, "type": "dex"}}},
            }
        )
    return {"data": data}


def _holders(pcts, prefix):
    # Mirrors the live top_holders shape: data.attributes.holders[]
    return {
        "data": {
            "id": f"solana_{prefix}SampleMint",
            "type": "top_holder",
            "attributes": {
                "last_updated_at": "2026-12-01T00:00:00.000Z",
                "holders": [
                    {
                        "rank": i + 1,
                        "address": f"{prefix}{i:02d}SampleWalletAddress{i:02d}xxxxxxxx",
                        "label": None,
                        "amount": "0",
                        "percentage": str(p),
                        "value": "0",
                    }
                    for i, p in enumerate(pcts)
                ],
            },
        }
    }


TOKENS = {
    "bonk": {
        "cg_id": "bonk",
        "mint": "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263",
        "name": "Bonk",
        "symbol": "BONK",
        "decimals": 5,
        "supply": 88_700_000_000_000,
        "price": 0.0000121,
        "holders_count": 812_400,
        "chart": _market_chart(0.0000121, 88_700_000_000_000, 0.002, 0.045, 101, 38_000_000),
        "ohlc": _ohlc(0.0000121, 0.002, 0.045, 101),
        "pools": _pools(
            [
                ("BONK / SOL", "raydium", 18_400_000, 9_800_000, 4120, 3980, "2022-12-25T00:00:00Z"),
                ("BONK / USDC", "orca", 6_200_000, 2_100_000, 980, 910, "2023-01-14T00:00:00Z"),
                ("BONK / SOL", "meteora", 2_050_000, 640_000, 310, 295, "2023-06-02T00:00:00Z"),
            ]
        ),
        "holders": _holders([4.1, 3.3, 2.6, 2.1, 1.7, 1.4, 1.2, 1.0, 0.9, 0.8], "Bk"),
        "rpc": {"mint_authority": None, "freeze_authority": None},
    },
    "jupiter-exchange-solana": {
        "cg_id": "jupiter-exchange-solana",
        "mint": "JUPyiwrYJFskUPiHa7hkeR8VUtASFoSYbKedZNsDvCN",
        "name": "Jupiter",
        "symbol": "JUP",
        "decimals": 6,
        "supply": 10_000_000_000,
        "price": 0.421,
        "holders_count": 309_800,
        "chart": _market_chart(0.421, 6_900_000_000, -0.001, 0.032, 202, 64_000_000),
        "ohlc": _ohlc(0.421, -0.001, 0.032, 202),
        "pools": _pools(
            [
                ("JUP / SOL", "meteora", 12_600_000, 7_400_000, 2650, 2410, "2024-01-31T00:00:00Z"),
                ("JUP / USDC", "raydium", 5_300_000, 3_900_000, 1720, 1580, "2024-02-02T00:00:00Z"),
                ("JUP / SOL", "orca", 3_100_000, 1_200_000, 640, 590, "2024-02-05T00:00:00Z"),
            ]
        ),
        "holders": _holders([12.4, 6.8, 4.2, 3.1, 2.4, 1.9, 1.6, 1.3, 1.1, 0.9], "Jp"),
        "rpc": {"mint_authority": "SampleMintAuthority1111111111111111111111", "freeze_authority": None},
    },
    "dogwifcoin": {
        "cg_id": "dogwifcoin",
        "mint": "EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm",
        "name": "dogwifhat",
        "symbol": "WIF",
        "decimals": 6,
        "supply": 998_000_000,
        "price": 0.847,
        "holders_count": 204_600,
        "chart": _market_chart(0.847, 998_000_000, 0.004, 0.068, 303, 52_000_000),
        "ohlc": _ohlc(0.847, 0.004, 0.068, 303),
        "pools": _pools(
            [
                ("WIF / SOL", "raydium", 9_700_000, 11_300_000, 5210, 5030, "2023-11-20T00:00:00Z"),
                ("WIF / USDC", "orca", 4_400_000, 2_800_000, 1310, 1240, "2023-12-01T00:00:00Z"),
                ("WIF / SOL", "meteora", 1_600_000, 510_000, 260, 240, "2024-03-11T00:00:00Z"),
            ]
        ),
        "holders": _holders([5.6, 3.9, 2.8, 2.2, 1.8, 1.5, 1.3, 1.1, 1.0, 0.9], "Wf"),
        "rpc": {"mint_authority": None, "freeze_authority": None},
    },
}

COMPARABLES = [
    {"id": "solana", "symbol": "sol", "name": "Solana", "current_price": 212.4, "market_cap": 115_000_000_000, "price_change_percentage_24h": 1.8},
    {"id": "jupiter-exchange-solana", "symbol": "jup", "name": "Jupiter", "current_price": 0.421, "market_cap": 2_900_000_000, "price_change_percentage_24h": -2.4},
    {"id": "bonk", "symbol": "bonk", "name": "Bonk", "current_price": 0.0000121, "market_cap": 1_070_000_000, "price_change_percentage_24h": 3.1},
    {"id": "dogwifcoin", "symbol": "wif", "name": "dogwifhat", "current_price": 0.847, "market_cap": 845_000_000, "price_change_percentage_24h": 5.6},
    {"id": "raydium", "symbol": "ray", "name": "Raydium", "current_price": 2.18, "market_cap": 580_000_000, "price_change_percentage_24h": -1.2},
    {"id": "pyth-network", "symbol": "pyth", "name": "Pyth Network", "current_price": 0.092, "market_cap": 520_000_000, "price_change_percentage_24h": 0.7},
    {"id": "jito-governance-token", "symbol": "jto", "name": "Jito", "current_price": 1.64, "market_cap": 480_000_000, "price_change_percentage_24h": -3.3},
    {"id": "orca", "symbol": "orca", "name": "Orca", "current_price": 2.41, "market_cap": 160_000_000, "price_change_percentage_24h": 2.2},
]


def token_metadata_payload(t):
    """Mirrors GET /onchain/networks/solana/tokens/{mint}/info (subset)."""
    pcts = [float(h["percentage"]) for h in t["holders"]["data"]["attributes"]["holders"]]
    top10 = round(sum(pcts[:10]), 4)
    return {
        "data": {
            "id": f"solana_{t['mint']}",
            "type": "token",
            "attributes": {
                "name": t["name"],
                "symbol": t["symbol"],
                "decimals": t["decimals"],
                "coingecko_coin_id": t["cg_id"],
                "mint_authority": t["rpc"]["mint_authority"] or "no",
                "freeze_authority": t["rpc"]["freeze_authority"] or "no",
                "holders": {
                    "count": t["holders_count"],
                    "distribution_percentage": {
                        "top_10": str(top10),
                        "11_20": "0",
                        "21_40": "0",
                        "rest": str(round(100 - top10, 4)),
                    },
                    "last_updated": "2026-12-01T00:00:00Z",
                },
            },
        }
    }


def token_info_payload(t):
    return {
        "data": {
            "id": f"solana_{t['mint']}",
            "type": "token",
            "attributes": {
                "name": t["name"],
                "symbol": t["symbol"],
                "decimals": t["decimals"],
                "total_supply": str(t["supply"] * (10 ** t["decimals"])),
                "normalized_total_supply": str(t["supply"]),
                "coingecko_coin_id": t["cg_id"],
                "price_usd": str(t["price"]),
                "fdv_usd": str(round(t["price"] * t["supply"], 2)),
                "total_reserve_in_usd": str(
                    sum(float(p["attributes"]["reserve_in_usd"]) for p in t["pools"]["data"])
                ),
                "volume_usd": {
                    "h24": str(
                        sum(float(p["attributes"]["volume_usd"]["h24"]) for p in t["pools"]["data"])
                    )
                },
                "market_cap_usd": str(round(t["chart"]["market_caps"][-1][1], 2)),
            },
        }
    }
