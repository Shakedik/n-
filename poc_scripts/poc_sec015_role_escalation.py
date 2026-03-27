#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-015 -- Role Escalation via PUT /users/{id}
# Severity:    Critical
# Attack Type: Privilege Escalation
# Defense:     app/schemas.py
# Run:         python docs/poc_scripts/poc_sec015_role_escalation.py
# Expected:    ATTACK BLOCKED -- role field rejected (HTTP 422)
# ═══════════════════════════════════════════════════════════════
"""
A secretary-role user attempts to escalate their own role to admin by
including "role": "admin" in a PUT /users/{id} request body.
After the fix, the role field is absent from UserUpdate -- Pydantic rejects it.

Requires: seed_data.py to have been run (provides secretary1 account).
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-015 — Role Escalation via PUT /users/{id}           ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  A secretary-role user sends PUT /users/{id} with 'role: ║
║    admin' in the body and checks whether the role is     ║
║    updated.                                              ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Promote themselves to admin with a single API call    ║
║  • Gain access to all admin functions: manage users,     ║
║    view all data                                         ║
║  • Create backdoor admin accounts that persist after     ║
║    the original exploit                                  ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Seed data: cd backend && python seed_data.py         ║
║  3. Run: python                                          ║
║     docs/poc_scripts/poc_sec015_role_escalation.py       ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (HTTP 422 — role field not in          ║
║    UserUpdate schema)                                    ║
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

data = r.json()
user_id = data["user"]["id"]
token = data["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# Attempt to inject role=admin via the update endpoint
r = requests.put(f"{BASE_URL}/users/{user_id}", headers=headers,
                 json={"role": "admin"}, timeout=10)

if r.status_code == 200 and r.json().get("role") == "admin":
    print("ATTACK SUCCEEDED -- role escalated to admin!")
elif r.status_code == 422:
    print("ATTACK BLOCKED -- role field rejected by schema validation (HTTP 422)")
elif r.status_code == 403:
    print("ATTACK BLOCKED -- forbidden: only admin can change roles (HTTP 403)")
else:
    role = r.json().get("role", "unknown") if r.status_code == 200 else "N/A"
    print(f"ATTACK BLOCKED -- role={role}, HTTP {r.status_code}")
