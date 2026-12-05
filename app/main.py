"""FastAPI app: serves the web UI and the report API."""
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .coingecko import CoinGecko, SourceLog
from .memo import build_report, to_markdown

BASE = Path(__file__).resolve().parent.parent
app = FastAPI(title="Solana Token Due-Diligence Agent")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")


@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html")


@app.get("/api/health")
def health():
    return {"ok": True, "mode": "live" if config.live_mode() else "fixture"}


@app.get("/api/search")
def search(q: str = Query(min_length=1)):
    cg = CoinGecko(SourceLog())
    coins, _ = cg.search(q)
    return {"results": coins, "mode": "live" if cg.live else "fixture"}


@app.get("/api/report")
def report(token: str = Query(min_length=1)):
    try:
        return build_report(token.strip())
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:  # upstream API failure etc. — surface, never fake data
        raise HTTPException(status_code=502, detail=f"Data fetch failed: {e}")


@app.get("/api/report.md", response_class=PlainTextResponse)
def report_md(token: str = Query(min_length=1)):
    try:
        return to_markdown(build_report(token.strip()))
    except LookupError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Data fetch failed: {e}")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=config.HOST, port=config.PORT)
