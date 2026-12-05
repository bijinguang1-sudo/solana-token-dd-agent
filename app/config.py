"""Runtime configuration. Secrets come from the environment / .env only."""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:  # dotenv optional; plain env vars still work
    pass

COINGECKO_API_KEY = os.getenv("COINGECKO_API_KEY", "").strip()
CG_PRO_BASE = "https://pro-api.coingecko.com/api/v3"
SOLANA_RPC_URL = os.getenv("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com").strip()
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))


def live_mode() -> bool:
    """Live CoinGecko mode requires an API key; otherwise fixture mode."""
    return bool(COINGECKO_API_KEY)
