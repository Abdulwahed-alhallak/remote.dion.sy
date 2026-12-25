#!/usr/bin/env python3
"""Generate and verify RustDesk 1.5.5 compatible --config strings for Dion Remote."""
from __future__ import annotations

import argparse
import base64
import json
import sys


def encode_config(host: str, key: str, api: str = "", relay: str = "") -> str:
    """Encode CustomServer JSON matching src/custom_server.rs (reversed URL-safe base64, no pad)."""
    host = host.strip()
    key = key.strip()
    api = api.strip()
    relay = relay.strip()
    if not host:
        raise ValueError("host is required")
    if not key:
        raise ValueError("key is required")

    payload: dict[str, str] = {"host": host, "key": key}
    if api:
        payload["api"] = api
    if relay:
        payload["relay"] = relay

    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    return b64[::-1]


def decode_config(config_str: str) -> dict[str, str]:
    """Inverse decoder matching src/custom_server.rs."""
    rev = config_str.strip()[::-1]
    pad_len = (-len(rev)) % 4
    data = base64.urlsafe_b64decode(rev + ("=" * pad_len))
    parsed = json.loads(data.decode("utf-8"))
    if not isinstance(parsed, dict):
        raise ValueError("Decoded config must be a JSON object")
    return {k: str(v) for k, v in parsed.items()}


def main() -> int:
    parser = argparse.ArgumentParser(description="Encode Dion Remote server config string")
    parser.add_argument("--host", required=True, help="Rendezvous host, e.g. remote.dion.sy")
    parser.add_argument("--key", required=True, help="Server Ed25519 public key (id_ed25519.pub)")
    parser.add_argument("--api", default="", help="API URL, e.g. https://remote.dion.sy")
    parser.add_argument("--relay", default="", help="Relay server, e.g. remote.dion.sy:21117")
    parser.add_argument("--format", choices=["raw", "cli", "json"], default="raw")
    args = parser.parse_args()

    token = encode_config(args.host, args.key, args.api, args.relay)
    if args.format == "raw":
        print(token)
    elif args.format == "cli":
        print(f'dion-remote.exe --config "{token}"')
    else:
        print(json.dumps({
            "config": token,
            "host": args.host,
            "api": args.api,
            "relay": args.relay,
            "cliWindows": f'dion-remote.exe --config "{token}"',
            "cliLinux": f'sudo dion-remote --config "{token}"',
        }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
