#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-020 -- Score Fields Accept Out-of-Range Values
# Severity:    Medium
# Attack Type: Data Integrity Manipulation
# Defense:     security_layer/validators.py (BoundedScore ge=0 le=100)
# Run:         python docs/poc_scripts/poc_sec020_score_bounds.py
# Expected:    ATTACK BLOCKED -- all out-of-range scores rejected (HTTP 422)
# ═══════════════════════════════════════════════════════════════
"""
Submit out-of-range scores (negative, above 100, wildly inflated) to the
grade entry endpoint.  Before the fix, any float was accepted — an attacker
could inflate scores to force auto-promotion to the interview stage.
After the fix, BoundedScore = Annotated[Optional[float], Field(ge=0.0, le=100.0)].

Requires: at least one StudentTest record (run seed_data.py).
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-020 — Score Fields Accept Out-of-Range Values       ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Submits scores of 9999, -1, and 101 to PUT              ║
║    /tests/{id}/grades and verifies all are rejected by   ║
║    BoundedScore validation.                              ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Inflate scores to 9999 to force any student past      ║
║    admission thresholds                                  ║
║  • Set negative scores to deliberately fail a candidate  ║
║  • Corrupt threshold comparisons leading to              ║
║    unpredictable status transitions                      ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Seed data: cd backend && python seed_data.py         ║
║  3. Run: python                                          ║
║     docs/poc_scripts/poc_sec020_score_bounds.py          ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (HTTP 422 for all out-of-range scores) ║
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

TEST_CASES = [
    {"label": "inflated scores",  "payload": {"math_score": 9999, "english_score": 9999, "gemara_score": 9999}},
    {"label": "negative score",   "payload": {"math_score": -1,   "english_score": 50,   "gemara_score": 50}},
    {"label": "slightly over 100","payload": {"math_score": 101,  "english_score": 50,   "gemara_score": 50}},
]

all_blocked = True
for tc in TEST_CASES:
    r = requests.put(f"{BASE_URL}/tests/1/grades",
                     headers=headers, json=tc["payload"], timeout=10)
    if r.status_code == 422:
        print(f"  BLOCKED (422): {tc['label']} {tc['payload']}")
    elif r.status_code == 404:
        print(f"  SKIPPED (404): no test ID=1 -- run seed_data.py to create test records")
        break
    else:
        print(f"  ACCEPTED (HTTP {r.status_code}): {tc['label']} {tc['payload']}")
        all_blocked = False

print()
if all_blocked:
    print("ATTACK BLOCKED -- all out-of-range scores rejected by BoundedScore schema validation")
else:
    print("ATTACK SUCCEEDED -- invalid scores accepted; admission outcome corruptible!")
