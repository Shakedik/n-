#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-006 -- Refresh Token Not Rotated (Single-Use Enforcement)
# Severity:    High
# Attack Type: Token Replay
# Defense:     routers/auth.py
# Run:         python docs/poc_scripts/poc_sec006_refresh_rotation.py
# Expected:    ATTACK BLOCKED -- replayed refresh token rejected (HTTP 401)
# ═══════════════════════════════════════════════════════════════
"""
Login to get a refresh token, use it once (first /auth/refresh), then
attempt to replay the same refresh token a second time.
After the fix, the consumed token is blacklisted by its JTI — replay returns 401.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-006 — Refresh Token Not Rotated (Single-Use         ║
║    Enforcement)                                          ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Uses a refresh token once, then replays the exact same  ║
║    token. After the fix the consumed JTI is blacklisted; ║
║    replay returns 401.                                   ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Reuse a stolen refresh token indefinitely to          ║
║    generate new access tokens                            ║
║  • Maintain persistent access even after the victim re-  ║
║    authenticates                                         ║
║  • Intercept the token once (from a log or network       ║
║    sniff) and own the account                            ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Run: python                                          ║
║     docs/poc_scripts/poc_sec006_refresh_rotation.py      ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (HTTP 401 on replay)                   ║
╚══════════════════════════════════════════════════════════╝
""")







try:
    import requests
except ImportError:
    raise SystemExit("pip install requests")

BASE_URL = "http://localhost:8000/api"

try:
    r = requests.post(f"{BASE_URL}/auth/login",
                      json={"username": "menahel", "password": "Menahel1!"},
                      timeout=10)
except requests.ConnectionError:
    raise SystemExit("Cannot connect to server. Start it with: uvicorn app.main:app --reload")

if r.status_code != 200:
    raise SystemExit(f"Login failed (HTTP {r.status_code}). Check admin credentials.")

refresh_token = r.json()["refresh_token"]
print(f"[1] Got refresh token: {refresh_token[:40]}...")

# First use — must succeed
r1 = requests.post(f"{BASE_URL}/auth/refresh",
                   json={"refresh_token": refresh_token}, timeout=10)
print(f"[2] First use:  HTTP {r1.status_code}")

# Replay the exact same refresh token — must be rejected
r2 = requests.post(f"{BASE_URL}/auth/refresh",
                   json={"refresh_token": refresh_token}, timeout=10)
print(f"[3] Replay:     HTTP {r2.status_code}")

if r2.status_code == 200:
    print("\nATTACK SUCCEEDED -- same refresh token accepted twice (no rotation enforced)")
else:
    detail = r2.json().get("detail", "") if r2.headers.get("content-type","").startswith("application/json") else ""
    print(f"\nATTACK BLOCKED -- replayed refresh token rejected (HTTP {r2.status_code}): {detail}")
