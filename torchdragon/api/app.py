"""FastAPI application exposing the monitoring dashboard and JSON API."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .. import __version__
from ..analysis import evaluate_alerts, evaluate_symbol
from ..config import Settings
from ..data import MarketCache, MarketDataProvider, get_provider
from ..scheduler import start_refresh_loop

PROJECT_ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = PROJECT_ROOT / "web"


def create_app(
    settings: Settings | None = None,
    provider: MarketDataProvider | None = None,
) -> FastAPI:
    settings = settings or Settings.load()
    provider = provider or get_provider()
    cache = MarketCache(settings.cache_ttl_seconds)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        stop = start_refresh_loop(settings.refresh_interval_seconds, cache.clear)
        app.state.stop_refresh = stop
        yield
        stop()

    app = FastAPI(
        title="TorchDragon",
        description="A股量化分析监控平台 API",
        version=__version__,
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")

    def build_dashboard() -> dict[str, Any]:
        overview = cache.get_or_set(
            "overview", lambda: provider.market_overview(settings.indices)
        )
        quotes: list[dict[str, Any]] = []
        for code in settings.watchlist:
            quote = cache.get_or_set(f"quote:{code}", lambda c=code: provider.quote(c))
            signal = cache.get_or_set(
                f"signal:{code}",
                lambda c=code: evaluate_symbol(provider.history(c), settings.strategies),
            )
            quotes.append(
                {
                    **quote,
                    "signal": signal.get("signal"),
                    "trend": signal.get("trend"),
                    "rsi": signal.get("rsi"),
                    "ma_fast": signal.get("ma_fast"),
                    "ma_slow": signal.get("ma_slow"),
                }
            )
        return {
            "version": __version__,
            "source": overview.get("source", provider.source),
            "updated_at": overview.get("updated_at"),
            "overview": overview,
            "watchlist": quotes,
            "alerts": evaluate_alerts(quotes, settings.alerts),
        }

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(WEB_DIR / "index.html")

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {"status": "ok", "version": __version__, "data_source": provider.source}

    @app.get("/api/config")
    def config() -> dict[str, Any]:
        return settings.to_dict()

    @app.get("/api/market/overview")
    def market_overview() -> dict[str, Any]:
        return cache.get_or_set(
            "overview", lambda: provider.market_overview(settings.indices)
        )

    @app.get("/api/watchlist")
    def watchlist() -> list[dict[str, Any]]:
        return build_dashboard()["watchlist"]

    @app.post("/api/watchlist")
    def add_watch(code: dict[str, Any]) -> dict[str, Any]:
        symbol = str(code.get("code", "")).strip()
        if not symbol:
            raise HTTPException(status_code=400, detail="code is required")
        if symbol not in settings.watchlist:
            settings.watchlist.append(symbol)
            cache.clear()
        return {"watchlist": settings.watchlist}

    @app.delete("/api/watchlist/{symbol}")
    def remove_watch(symbol: str) -> dict[str, Any]:
        if symbol in settings.watchlist:
            settings.watchlist.remove(symbol)
            cache.clear()
        return {"watchlist": settings.watchlist}

    @app.get("/api/signals/{symbol}")
    def signals(symbol: str) -> dict[str, Any]:
        history = provider.history(symbol)
        result = evaluate_symbol(history, settings.strategies)
        return {"code": symbol, "name": provider.quote(symbol).get("name", symbol), **result}

    @app.get("/api/alerts")
    def alerts() -> list[dict[str, Any]]:
        return build_dashboard()["alerts"]

    @app.get("/api/dashboard")
    def dashboard() -> dict[str, Any]:
        return build_dashboard()

    return app
