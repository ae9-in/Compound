"""Periodic HTTP keep-alive pinger for Render deployments.

Usage:
    python pinger.py https://your-app.onrender.com
    python pinger.py https://your-app.onrender.com/healthz --interval 600
    python pinger.py https://your-app.onrender.com --once
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

DEFAULT_INTERVAL_SECONDS = 600  # 10 minutes


def normalize_health_url(url: str) -> str:
    """Validate an HTTP(S) URL and default empty paths to /healthz."""
    cleaned = url.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"Invalid HTTP(S) URL: '{url}'.")
    if parsed.path in ("", "/"):
        return cleaned.rstrip("/") + "/healthz"
    return cleaned


def ping_once(url: str, timeout: float = 30.0) -> tuple[bool, str]:
    """Send a single GET request and return ``(ok, status_message)``."""
    target = normalize_health_url(url)
    req = Request(target, method="GET", headers={"User-Agent": "render-keepalive-pinger/1.0"})
    try:
        with urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", resp.getcode())
            return (200 <= status < 400), f"HTTP {status} from {target}"
    except HTTPError as exc:
        return False, f"HTTP {exc.code} from {target}: {exc.reason}"
    except URLError as exc:
        return False, f"Request failed for {target}: {exc.reason}"


def run_pinger(url: str, interval_seconds: int = DEFAULT_INTERVAL_SECONDS, once: bool = False) -> int:
    """Ping ``url`` once or continuously every ``interval_seconds``."""
    if interval_seconds <= 0:
        raise ValueError(f"interval_seconds must be positive, got {interval_seconds}.")
    target = normalize_health_url(url)

    while True:
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        ok, message = ping_once(target)
        level = "OK" if ok else "WARN"
        print(f"[{timestamp}] [{level}] {message}", flush=True)

        if once:
            return 0 if ok else 1

        try:
            time.sleep(interval_seconds)
        except KeyboardInterrupt:
            print("Pinger stopped.", flush=True)
            return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ping a Render app every 10 minutes to keep it awake.")
    parser.add_argument("url", help="Base URL or /healthz endpoint of your Render service.")
    parser.add_argument(
        "--interval",
        type=int,
        default=DEFAULT_INTERVAL_SECONDS,
        help="Seconds between pings (default: 600 = 10 minutes).",
    )
    parser.add_argument("--once", action="store_true", help="Send a single ping and exit.")
    args = parser.parse_args(argv)

    try:
        return run_pinger(args.url, interval_seconds=args.interval, once=args.once)
    except (ValueError, KeyboardInterrupt) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
