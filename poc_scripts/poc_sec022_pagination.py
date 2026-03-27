#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-022 -- Unbounded List Endpoints (DoS via Large Response)
# Severity:    Medium
# Attack Type: Application-Layer Denial of Service
# Defense:     routers/students.py, tests.py, interviews.py (_MAX_PAGE_SIZE=200)
# Run:         python docs/poc_scripts/poc_sec022_pagination.py
# Expected:    ATTACK BLOCKED -- limit=10000 rejected (HTTP 422)
# ═══════════════════════════════════════════════════════════════
"""
Request limit=10000 on several list endpoints.  Before the fix there was no
LIMIT clause — a single request could load the entire table into RAM.
After the fix, limit is capped at 200 via Query(default=50, ge=1, le=200).

Also verifies that limit=201 (just over the cap) is similarly rejected.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-022 — Unbounded List Endpoints — Memory DoS         ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Requests limit=10000 and limit=201 on list endpoints and║
║    checks that the server enforces a hard cap of 200 rows.║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Force the server to load and serialize the entire     ║
║    database into RAM                                     ║
║  • Cause Out-of-Memory crashes on servers with limited   ║
║    memory                                                ║
║  • Create a denial-of-service condition with a single    ║
║    unauthenticated request                               ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Run: python                                          ║
║     docs/poc_scripts/poc_sec022_pagination.py            ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (HTTP 422 for limit > 200)             ║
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
    raise SystemExit(f"Login failed (HTTP {r.status_code}).")

headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

ENDPOINTS = [
    ("/students/",    {"limit": 10_000}),
    ("/students/",    {"limit": 201}),
    ("/tests/days",   {"limit": 10_000}),   # also paginated if implemented
]

all_blocked = True
for path, params in ENDPOINTS:
    r = requests.get(f"{BASE_URL}{path}", headers=headers, params=params, timeout=15)
    limit_val = params.get("limit")
    if r.status_code == 422:
        print(f"  BLOCKED (422): GET {path}?limit={limit_val}")
    elif r.status_code == 200:
        rows = r.json()
        count = len(rows) if isinstance(rows, list) else "N/A"
        if isinstance(count, int) and count > 200:
            print(f"  OPEN: GET {path}?limit={limit_val} -> {count} rows (no cap!)")
            all_blocked = False
        else:
            print(f"  CAPPED: GET {path}?limit={limit_val} -> {count} rows (server-enforced cap)")
    else:
        print(f"  HTTP {r.status_code}: GET {path}?limit={limit_val}")

print()
if all_blocked:
    print("ATTACK BLOCKED -- all oversized limit requests rejected or capped at <= 200 rows")
else:
    print("ATTACK SUCCEEDED -- at least one endpoint returned more than 200 rows without a cap!")
