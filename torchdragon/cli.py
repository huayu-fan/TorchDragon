"""Command line entry point for TorchDragon."""

from __future__ import annotations

import argparse
import json
from typing import Sequence

from .analysis import evaluate_alerts, evaluate_symbol
from .config import Settings
from .data import get_provider


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="torchdragon", description="A股量化监控平台")
    sub = parser.add_subparsers(dest="command", required=True)

    serve = sub.add_parser("serve", help="启动 Web 服务")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)

    check = sub.add_parser("check", help="输出一次监控快照 JSON")
    check.add_argument("--config", default=None)

    args = parser.parse_args(argv)

    if args.command == "serve":
        import uvicorn

        uvicorn.run(
            "torchdragon.api.app:create_app",
            factory=True,
            host=args.host,
            port=args.port,
        )
        return 0

    settings = Settings.load(args.config)
    provider = get_provider()
    quotes = []
    for code in settings.watchlist:
        quote = provider.quote(code)
        signal = evaluate_symbol(provider.history(code), settings.strategies)
        quotes.append(
            {
                **quote,
                "signal": signal.get("signal"),
                "trend": signal.get("trend"),
                "rsi": signal.get("rsi"),
            }
        )
    snapshot = {
        "source": provider.source,
        "overview": provider.market_overview(settings.indices),
        "watchlist": quotes,
        "alerts": evaluate_alerts(quotes, settings.alerts),
    }
    print(json.dumps(snapshot, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
