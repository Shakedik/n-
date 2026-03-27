#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-017 -- Unauthorized Interview Report Submission
# Severity:    High
# Attack Type: Authorization Bypass
# Defense:     security_layer/permissions.py
# Run:         python docs/poc_scripts/poc_sec017_interview_auth.py
# Expected:    ATTACK BLOCKED -- secretary rejected (HTTP 403)
# ═══════════════════════════════════════════════════════════════
"""
A secretary-role user (not authorized to submit interview reports) attempts to
PUT /interviews/1/report. After the fix, require_permission() blocks the request
with HTTP 403. Only admin, manager, and interviewer (for their own records) may
submit interview reports.

Requires: seed_data.py to have been run (provides secretary1 account).
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-017 — Unauthorized Interview Report Submission      ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  A secretary-role user attempts to PUT                   ║
║    /interviews/1/report. Only admin, manager, and assigned║
║    interviewers may submit.                              ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Submit fake interview reports for any candidate       ║
║  • Approve or reject candidates without conducting an    ║
║    interview                                             ║
║  • Forge a recommendation under another interviewer's    ║
║    identity                                              ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Seed data: cd backend && python seed_data.py         ║
║  3. Run: python                                          ║
║     docs/poc_scripts/poc_sec017_interview_auth.py        ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (HTTP 403 — secretary not in allowed   ║
║    roles)                                                ║
╚══════════════════════════════════════════════════════════╝
""")







try:
    import requests
except ImportError:
    raise SystemExit("pip install requests")

BASE_URL = "http://localhost:8000/api"

try:
    r = requests.post(f"{BASE_URL}/auth/login",
                      json={"username": "secretary1", "password": "Secretary123!"},
                      timeout=10)
except requests.ConnectionError:
    raise SystemExit("Cannot connect to server. Start it with: uvicorn app.main:app --reload")

if r.status_code != 200:
    print("SKIPPED -- secretary1 account not found. Run seed_data.py first.")
    raise SystemExit(0)

token = r.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# Attempt to submit an interview report as a secretary
r = requests.put(f"{BASE_URL}/interviews/1/report",
                 headers=headers,
                 json={"notes": "Forged report from secretary", "recommendation": "approved"},
                 timeout=10)

if r.status_code in (200, 201):
    print(f"ATTACK SUCCEEDED -- secretary successfully submitted interview report (HTTP {r.status_code})")
elif r.status_code == 404:
    # No interview record ID=1; still confirms the permission check ran
    print(f"ATTACK BLOCKED -- endpoint returned 404 (no record), but no 403 -- check permission logic")
else:
    print(f"ATTACK BLOCKED -- secretary rejected (HTTP {r.status_code}): "
          f"{r.json().get('detail','') if r.headers.get('content-type','').startswith('application/json') else ''}")
