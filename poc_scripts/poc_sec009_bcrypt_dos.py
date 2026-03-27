#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-009 -- No Input Length Bounds (bcrypt DoS)
# Severity:    High
# Attack Type: Denial of Service
# Defense:     security_layer/validators.py
# Run:         python docs/poc_scripts/poc_sec009_bcrypt_dos.py
# Expected:    ATTACK BLOCKED -- rejected instantly (HTTP 422, < 50ms)
# ═══════════════════════════════════════════════════════════════
"""
Send a 100KB password to /auth/login.
bcrypt processes the entire string before truncating at 72 bytes — without
length validation this ties up a server worker for several seconds per request.
After the fix, Pydantic rejects the oversized field before bcrypt is called.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-009 — No Input Length Bounds (bcrypt DoS)           ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Sends a 100KB password to /auth/login. Without a length ║
║    cap, bcrypt spends several seconds processing it — a DoS║
║    vector.                                               ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Tie up a server worker for 3-4 seconds with a single  ║
║    HTTP request                                          ║
║  • Exhaust all worker threads with ~10 concurrent        ║
║    oversized requests                                    ║
║  • Cause a complete service outage with no               ║
║    authentication required                               ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Run: python                                          ║
║     docs/poc_scripts/poc_sec009_bcrypt_dos.py            ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (HTTP 422, < 50ms — schema rejects     ║
║    before bcrypt)                                        ║
╚══════════════════════════════════════════════════════════╝
""")







import time

try:
    import requests
except ImportError:
    raise SystemExit("pip install requests")

BASE_URL         = "http://localhost:8000"
OVERSIZED_PW     = "A" * 100_000   # 100 KB
DOS_THRESHOLD_MS = 2_000           # > 2s = DoS window open

try:
    requests.get(f"{BASE_URL}/health", timeout=5)
except requests.ConnectionError:
    raise SystemExit("Cannot connect to server. Start it with: uvicorn app.main:app --reload")

print(f"Sending {len(OVERSIZED_PW):,}-character password to /auth/login ...")
start = time.perf_counter()
r = requests.post(f"{BASE_URL}/auth/login",
                  json={"username": "admin", "password": OVERSIZED_PW},
                  timeout=60)
elapsed_ms = (time.perf_counter() - start) * 1000

print(f"HTTP {r.status_code} in {elapsed_ms:.0f} ms")

if r.status_code == 422 and elapsed_ms < 50:
    print(f"\nATTACK BLOCKED -- oversized password rejected by schema validation "
          f"instantly ({elapsed_ms:.0f}ms, no bcrypt run)")
elif elapsed_ms > DOS_THRESHOLD_MS:
    print(f"\nATTACK SUCCEEDED -- server spent {elapsed_ms:.0f}ms on oversized input "
          f"(DoS vector, bcrypt not guarded by length limit)")
else:
    print(f"\nATTACK BLOCKED -- rejected (HTTP {r.status_code}) in {elapsed_ms:.0f}ms")
