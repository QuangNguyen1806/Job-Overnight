#!/usr/bin/env python3
"""Smoke timing for common API flows using FastAPI TestClient.

Requires local Postgres and backend/.env (see .env.example). Does not print secrets.
"""

from __future__ import annotations

import os
import sys
import time
import uuid

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.chdir(ROOT)

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from fastapi.testclient import TestClient

from app.main import app


def timed(label: str, fn):
    started = time.perf_counter()
    try:
        result = fn()
        ok = True
        detail = ""
    except Exception as exc:  # noqa: BLE001 — bench script
        ok = False
        detail = str(exc)
        result = None
    elapsed_ms = (time.perf_counter() - started) * 1000
    status = "ok" if ok else "error"
    print(f"{label:40} {elapsed_ms:8.1f}ms  {status}  {detail}")
    return result


def main() -> int:
    client = TestClient(app)

    print("Flow timing (local TestClient, unmeasured vs production LLM latency)\n")
    print(f"{'Step':40} {'ms':>8}  {'status':<5} detail")
    print("-" * 72)

    email = f"bench-{uuid.uuid4().hex[:8]}@example.com"
    password = "BenchTestPass1!"

    timed("POST /api/auth/register", lambda: client.post(
        "/api/auth/register",
        json={"email": email, "password": password},
    ))

    login = timed("POST /api/auth/login", lambda: client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    ))

    token = None
    if login is not None and login.status_code == 200:
        token = login.json().get("access_token")

    headers = (
        {"Authorization": f"Bearer {token}"}
        if token
        else {}
    )

    timed("GET /health", lambda: client.get("/health"))

    me = timed("GET /api/auth/me", lambda: client.get(
        "/api/auth/me",
        headers=headers,
    ))

    user_id = None
    if me is not None and me.status_code == 200:
        user_id = me.json().get("user_id")

    if user_id:
        timed(
            "GET /api/criteria",
            lambda: client.get("/api/criteria", headers=headers),
        )
        timed(
            "GET /api/resume/profile/supplemental-questions",
            lambda: client.get(
                "/api/resume/profile/supplemental-questions",
                headers=headers,
            ),
        )

    print("\nDone. Re-run after performance changes to compare the table.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())