#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-021 -- Client-Controlled completed_at Timestamp
# Severity:    Medium
# Attack Type: Audit Trail Forgery / Backdating
# Defense:     app/schemas.py (completed_at removed from StudentTestUpdate)
# Run:         python docs/poc_scripts/poc_sec021_completed_at.py
# Expected:    ATTACK BLOCKED -- completed_at field rejected (HTTP 422)
# ═══════════════════════════════════════════════════════════════
"""
Attempt to backdate a test completion record by including completed_at in
the grade entry request body.  Before the fix, the client-supplied timestamp
was stored as-is.  After the fix, completed_at is removed from StudentTestUpdate
and set server-side only (datetime.now(timezone.utc)).

Requires: at least one StudentTest record (run seed_data.py).
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-021 — Client-Controlled completed_at Timestamp      ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Sends '2020-01-01T00:00:00Z' as completed_at in a grade ║
║    entry request and checks whether it is accepted or    ║
║    rejected.                                             ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Backdate test records to any date, forging            ║
║    historical audit trails                               ║
║  • Make recently-entered grades appear to have occurred  ║
║    months ago                                            ║
║  • Bypass time-based business rules or compliance date   ║
║    checks                                                ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Seed data: cd backend && python seed_data.py         ║
║  3. Run: python                                          ║
║     docs/poc_scripts/poc_sec021_completed_at.py          ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (HTTP 422 — completed_at not in        ║
║    StudentTestUpdate)                                    ║
╚══════════════════════════════════════════════════════════╝
""")







try:
    import requests
except ImportError:
    raise SystemExit("pip install requests")

BASE_URL  = "http://localhost:8000/api"
BACKDATED = "2020-01-01T00:00:00Z"

try:
    r = requests.post(f"{BASE_URL}/auth/login",
                      json={"username": "menahel", "password": "Menahel1!"},
                      timeout=10)
except requests.ConnectionError:
    raise SystemExit("Cannot connect to server. Start it with: uvicorn app.main:app --reload")

if r.status_code != 200:
    raise SystemExit(f"Login failed (HTTP {r.status_code}).")

headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

r = requests.put(f"{BASE_URL}/tests/1/grades",
                 headers=headers,
                 json={
                     "math_score":    85,
                     "english_score": 90,
                     "gemara_score":  80,
                     "completed_at":  BACKDATED,    # backdating attempt
                 },
                 timeout=10)

if r.status_code == 422:
    print("ATTACK BLOCKED -- completed_at field rejected by schema validation (HTTP 422)")
elif r.status_code == 404:
    print("SKIPPED -- no test ID=1 found. Run seed_data.py to create test records.")
elif r.status_code == 200:
    stored_at = r.json().get("completed_at", "")
    if BACKDATED in str(stored_at):
        print(f"ATTACK SUCCEEDED -- backdated timestamp stored: {stored_at}")
    else:
        print(f"ATTACK BLOCKED -- server-side timestamp used instead: {stored_at}")
else:
    print(f"Unexpected HTTP {r.status_code}: {r.text[:200]}")
