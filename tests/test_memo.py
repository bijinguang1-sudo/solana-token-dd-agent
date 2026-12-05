"""Smoke tests for the memo engine (fixture mode, no network)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.memo import build_report, to_markdown


def test_bonk_report():
    r = build_report("BONK")
    assert r["token"]["symbol"] == "BONK"
    assert r["mode"] == "fixture"
    assert 0 <= r["verdict"]["score"] <= 100
    assert r["sources"], "sources must be recorded"
    md = to_markdown(r)
    assert "Due-diligence memo" in md
    assert "Data by CoinGecko" in md


def test_jup_flags_mint_authority():
    r = build_report("JUPyiwrYJFskUPiHa7hkeR8VUtASFoSYbKedZNsDvCN")
    titles = [f["title"] for f in r["security"]["flags"]]
    assert "Mint authority active" in titles


def test_unknown_token_raises():
    try:
        build_report("NOTAREALTOKEN")
    except LookupError:
        return
    raise AssertionError("expected LookupError")


if __name__ == "__main__":
    test_bonk_report()
    test_jup_flags_mint_authority()
    test_unknown_token_raises()
    print("all tests passed")
