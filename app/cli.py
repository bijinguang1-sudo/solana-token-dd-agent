"""CLI: python -m app.cli <mint|symbol|cg-id> [--json]"""
import argparse
import json
import sys

from .memo import build_report, to_markdown


def main(argv=None):
    parser = argparse.ArgumentParser(description="Solana Token Due-Diligence Agent")
    parser.add_argument("token", help="Solana mint address, CoinGecko id, or symbol (e.g. BONK)")
    parser.add_argument("--json", action="store_true", help="print the full report as JSON")
    args = parser.parse_args(argv)
    try:
        report = build_report(args.token)
    except LookupError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Data fetch failed: {e}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2) if args.json else to_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
