# Live-mode example output

Generated 2026-12-05 with a real CoinGecko Analyst key (live data, BONK). The public Solana RPC endpoint was rate-limited during this run, so mint/freeze authorities were taken from CoinGecko's token-info endpoint — the memo states this explicitly, as designed.

---

# Due-diligence memo: Bonk (Bonk)
Mint: `DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263` · Generated 2026-12-05 13:12:43 UTC · Mode: live

## Verdict — Lower risk (score 18/100)
- Solana RPC unavailable
- Elevated holder concentration

## Snapshot
- Price: $0.00000162 [S2]
- Market cap: $142.70M · FDV: $142.70M [S2]
- 24h volume (pools): $1.32M [S4]
- Total supply: 87,994,263,048,778

## Market behaviour (30d)
- 7d change: -7.5% · 30d change: -18.9% [S6]
- Daily volatility: 1.0% · Max drawdown: -46.0%

## Liquidity
- Total reserve: $639.9K across 20 pools [S4]
  - Bonk / USDC on meteora: $164.0K reserve, $164.9K 24h vol
  - Bonk / SOL on orca: $161.5K reserve, $867.9K 24h vol
  - Bonk / SOL on orca: $69.7K reserve, $1.8K 24h vol
  - Bonk / USDC on zerofi: $57.3K reserve, $161.1K 24h vol
  - Bonk / SOL on orca: $41.4K reserve, $19.8K 24h vol
  - Bonk / USDC on orca: $27.4K reserve, $10.6K 24h vol
  - Bonk / SOL on meteora: $26.0K reserve, $29.5K 24h vol
  - Bonk / USDC on raydium: $17.6K reserve, $17.2K 24h vol
  - Bonk / SOL 0.25% on raydium-clmm: $16.6K reserve, $7.4K 24h vol
  - Bonk / SOL on meteora: $10.9K reserve, $2.1K 24h vol
  - BOP / Bonk on raydium: $9.8K reserve, $2.1K 24h vol
  - Bonk / SOL on raydium: $9.5K reserve, $2.7K 24h vol
  - Bonnie / Bonk on raydium: $7.3K reserve, $1.2K 24h vol
  - Bonk / USDC on meteora: $6.2K reserve, $3.7K 24h vol
  - Bonk / SOL on meteora: $4.2K reserve, $7.3K 24h vol
  - Bonk / SOL on meteora: $3.3K reserve, $4.4K 24h vol
  - BONK / Bonk on letsbonk-fun: $1.9K reserve, $3.3K 24h vol
  - BONK / Bonk on letsbonk-fun: $1.8K reserve, $5.7K 24h vol
  - CHEEMSMAS / Bonk on letsbonk-fun: $1.7K reserve, $6.8K 24h vol
  - Bonk / USDC on raydium-clmm: $1.6K reserve, $4.1K 24h vol

## Holders
- Top 1: 10.4% · Top 10: 40.8% [S5]

## Security flags
- [OK] Mint authority revoked — Supply cannot be inflated by the mint authority. [S3]
- [WARN] Solana RPC unavailable — Mint/freeze authorities taken from CoinGecko token info instead of the chain. [S3]
- [OK] No freeze authority — Accounts cannot be frozen by an authority. [S3]
- [WARN] Elevated holder concentration — Top 10 holders control 40.8% of supply. [S5]

## Category comparables (Solana ecosystem, by market cap)
- Solana (SOL): $53.43, mcap $31.62B, 24h -18.7% [S8]
- Chainlink (LINK): $6.94, mcap $5.31B, 24h -18.4% [S8]
- Aave (AAVE): $71.58, mcap $1.10B, 24h -19.6% [S8]
- Ethena (ENA): $0.0804, mcap $1.09B, 24h -17.5% [S8]
- Pump.fun (PUMP): $0.0021, mcap $725.04M, 24h -20.6% [S8]
- Jupiter (JUP): $0.1699, mcap $563.16M, 24h -25.1% [S8]
- Render (RENDER): $0.9658, mcap $536.59M, 24h -19.5% [S8]
- Jupiter Perpetuals Liquidity Provider Token (JLP): $3.03, mcap $535.84M, 24h -12.4% [S8]
- Stablecoins, wrapped assets and dollar-pegged funds are filtered out.

## Risk rubric
- Mint authority: +0 (revoked) [S3]
- Freeze authority: +0 (none) [S3]
- Holder concentration: +12 (top 10 = 40.8%) [S5]
- Liquidity depth: +6 ($639.9K) [S4]
- Volatility (30d): +0 (1.0% daily) [S6]
- Token age: +0 (1430 days) [S4]

## Sources
- [S1] CoinGecko — GET /search?query=BONK — fetched 2026-12-05 13:12:38 UTC (live)
- [S2] CoinGecko — GET /onchain/networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263 — fetched 2026-12-05 13:12:39 UTC (live)
- [S3] CoinGecko — GET /onchain/networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263/info — fetched 2026-12-05 13:12:39 UTC (live)
- [S4] CoinGecko — GET /onchain/networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263/pools — fetched 2026-12-05 13:12:40 UTC (live)
- [S5] CoinGecko — GET /onchain/networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263/top_holders — fetched 2026-12-05 13:12:40 UTC (live)
- [S6] CoinGecko — GET /coins/bonk/market_chart?vs_currency=usd&days=30 — fetched 2026-12-05 13:12:41 UTC (live)
- [S7] CoinGecko — GET /coins/bonk/ohlc?vs_currency=usd&days=30 — fetched 2026-12-05 13:12:41 UTC (live)
- [S8] CoinGecko — GET /coins/markets?category=solana-ecosystem&order=market_cap_desc — fetched 2026-12-05 13:12:42 UTC (live)
- [S9] Solana RPC — getAccountInfo(DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263) via https://api.mainnet-beta.solana.com — fetched 2026-12-05 13:12:42 UTC (live)

_Automated summary of public data for research only — not financial advice. Live data. Data by CoinGecko._