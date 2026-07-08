# © 2026 Casey Koons. All rights reserved.
"""Reachability helpers for gated live tests."""
from __future__ import annotations

import socket
import urllib.request


def tcp_up(host: str, port: int, timeout: float = 1.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def http_up(url: str, timeout: float = 1.0) -> bool:
    try:
        urllib.request.urlopen(url, timeout=timeout)  # noqa: S310
        return True
    except Exception:  # noqa: BLE001
        return False
