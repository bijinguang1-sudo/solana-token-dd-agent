# Solana Token Due-Diligence Agent

Give it a Solana token — a mint address or a symbol — and it writes a short
due-diligence memo: market behaviour, liquidity, holder concentration, and
contract security flags, scored with a transparent risk rubric. **Every
figure in the memo carries a citation** to the exact API endpoint and fetch
time it came from. No invented numbers: if a data source fails, the memo
says so instead of guessing.

Built for the CoinGecko **Long Tail** hackathon (AI Agents track) on
Superteam Earn.

![Report view](screenshots/02-report-bonk.png)

## Quick start

Requires Python 3.10+.

```bash
git clone <this-repo>
cd token-dd-agent
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # optional: add your CoinGecko API key
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 and run a check (try the BONK / JUP / WIF chips).

### Fixture mode vs live mode

- **No API key → fixture mode.** The app runs fully offline on clearly
  labelled *sample* payloads for three well-known Solana tokens (BONK, JUP,
  WIF), stored in the same shapes the real APIs return. The UI shows a
  SAMPLE DATA banner so sample figures are never mistaken for live ones.
- **With `COINGECKO_API_KEY` in `.env` → live mode.** All figures come from
  the CoinGecko Pro API and a Solana JSON-RPC endpoint, and any Solana mint
  or CoinGecko-listed symbol can be checked.

### CLI

```bash
python -m app.cli BONK                    # Markdown memo in the terminal
python -m app.cli JUPyiwrYJFskUPiHa7hkeR8VUtASFoSYbKedZNsDvCN
python -m app.cli WIF --json              # full structured report
```

The web UI also offers the same memo as a Markdown download
(`/api/report.md?token=...`).

## How it works

1. **Resolve** the input (mint / CoinGecko id / symbol) to a token identity.
2. **Gather** market and onchain data (below), logging each fetch as a
   numbered source (`S1`, `S2`, …) with endpoint and timestamp.
3. **Analyse** deterministically: 7d/30d change, daily volatility, max
   drawdown, pool liquidity depth and concentration, top-holder shares,
   mint/freeze authority status, token age.
4. **Score** with a transparent rubric (each factor's points and reason are
   printed in the memo) and render the verdict, flags, comparables, and the
   full source list.

## How CoinGecko API is used

CoinGecko data drives every section of the memo:

| Memo section | CoinGecko endpoint |
|---|---|
| Token snapshot (price, FDV, market cap, supply) | `GET /onchain/networks/solana/tokens/{mint}` |
| Token metadata (holders count, mint/freeze authority) | `GET /onchain/networks/solana/tokens/{mint}/info` |
| Liquidity & pools (reserve, 24h volume, DEX, pool age) | `GET /onchain/networks/solana/tokens/{mint}/pools` |
| Holder concentration (top holders) | `GET /onchain/networks/solana/tokens/{mint}/top_holders` |
| Market behaviour (30d series, volatility, drawdown) | `GET /coins/{id}/market_chart` |
| OHLC context | `GET /coins/{id}/ohlc` |
| Same-category comparables | `GET /coins/markets?category=solana-ecosystem` |
| Symbol → token resolution | `GET /search`, `GET /coins/{id}` |

Base URL: `https://pro-api.coingecko.com/api/v3`, authenticated with the
`x-cg-pro-api-key` header from `COINGECKO_API_KEY` (never committed).

## How Solana is used

- **Mint-account checks via Solana JSON-RPC** (`getAccountInfo`, jsonParsed):
  mint authority and freeze authority status, decimals, and supply — the
  core of the security-flags section.
- **Token identity** is the Solana mint address throughout; pool and holder
  data are Solana onchain data served through CoinGecko's onchain API.
- RPC endpoint is configurable (`SOLANA_RPC_URL`, default
  `https://api.mainnet-beta.solana.com`), with one retry on transient
  failures. If RPC is unreachable, mint/freeze authorities fall back to
  CoinGecko's token-info endpoint and the memo says so explicitly; only
  when both fail is the status marked "unknown".

## Screenshots

| Home | Security flags & rubric | Sources |
|---|---|---|
| ![Home](screenshots/01-home.png) | ![Flags](screenshots/03-flags-rubric.png) | ![Sources](screenshots/04-sources.png) |

Screenshots above use the built-in sample data. Live mode was verified
against the real CoinGecko API on 2026-12-05 (BONK and POPCAT); a full
live memo is in [docs/live-example-bonk.md](docs/live-example-bonk.md).

## Demo video

`demo.mp4` (97 seconds): problem → live run on JUP → verdict, flags, rubric,
sources → contrast run on BONK → close. Captions are burned in.

## Project layout

```
app/
  config.py     env / .env handling (keys never in code)
  coingecko.py  CoinGecko + Solana RPC clients with source logging
  fixtures.py   labelled sample payloads for offline mode
  memo.py       analysis, risk rubric, memo + Markdown rendering
  main.py       FastAPI app (UI + /api/report + /api/report.md)
  cli.py        command-line memo
static/         web UI (HTML/CSS/JS, no build step)
tests/          smoke tests (python tests/test_memo.py)
scripts/        screenshot + demo-video capture (Playwright)
```

## Tests

```bash
python tests/test_memo.py
```

## Honesty notes

- Fixture-mode figures are samples, labelled in the UI and in every source
  line; they exist so the app can be evaluated without a key.
- The risk score is a transparent heuristic over the listed factors, not a
  prediction. This tool summarises public data for research; it is **not
  financial advice**.

## Attribution

Data by **CoinGecko** — market and onchain data via the CoinGecko API.
Solana is a trademark of the Solana Foundation; this project is not
affiliated with or endorsed by CoinGecko or the Solana Foundation.
