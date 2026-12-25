#!/usr/bin/env python3
"""
Manage client channels.

  python manage_clients.py list                       # show every client
  python manage_clients.py check                      # find mistakes in client.json files
  python manage_clients.py add busan-cafe "부산 카페"   # new client from the template
"""

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone

from reelmaker import clients

KST = timezone(timedelta(hours=9))


def matrix(only: str = "", today: str = "") -> list[dict]:
    """Clients for the GitHub workflow: one named client, or every enabled client scheduled for today."""
    if only:
        chosen = [clients.load(only)]
    else:
        today = today or clients.DAYS[datetime.now(KST).weekday()]
        chosen = []
        for client_id in clients.all_ids():
            try:
                client = clients.load(client_id)
            except clients.ClientError as exc:  # one broken file must not stop the other clients
                print(f"::error::{str(exc).replace(chr(10), '%0A')}", file=sys.stderr)
                continue
            if client.enabled and today in client.days:
                chosen.append(client)
    return [{"id": c.id, "key": c.secret_key} for c in chosen]


def main() -> int:
    p = argparse.ArgumentParser(description="Manage client channels.")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    sub.add_parser("check")
    add = sub.add_parser("add")
    add.add_argument("id")
    add.add_argument("name")
    mat = sub.add_parser("matrix", help="(used by GitHub Actions)")
    mat.add_argument("--client", default="")
    args = p.parse_args()

    try:
        if args.command == "matrix":
            print(json.dumps(matrix(args.client)))
            return 0
        if args.command == "add":
            path = clients.create(args.id, args.name)
            print(f"만들었습니다: {path}\n이 파일을 열어 주제, 목소리, 색상을 고쳐 주세요.")
            return 0
    except clients.ClientError as exc:
        print(exc, file=sys.stderr)
        return 1

    failed = 0
    for client_id in clients.all_ids():
        try:
            c = clients.load(client_id)
        except clients.ClientError as exc:
            failed += 1
            print(f"❌ {exc}")
            continue
        state = "자동 제작 켜짐" if c.enabled else "꺼짐"
        print(f"✅ {c.id} | {c.name} | {state} | {c.language} | {c.voice_name} | {c.privacy} | 비밀값: {c.token_env}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
