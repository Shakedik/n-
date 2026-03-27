#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-016 -- Workflow Bypass via status Field on Student
# Severity:    Critical
# Attack Type: Business Logic Bypass
# Defense:     app/schemas.py
# Run:         python docs/poc_scripts/poc_sec016_student_status_bypass.py
# Expected:    ATTACK BLOCKED -- status field rejected (HTTP 422)
# ═══════════════════════════════════════════════════════════════
"""
Attempt to skip the entire admission workflow by sending status="approved"
directly in a student update request body.
After the fix, the status field is absent from StudentUpdate.

Requires: at least one student in the database (run seed_data.py).
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-016 — Admission Workflow Bypass via status Field    ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Sends PUT /students/{id} with 'status: approved' to skip║
║    the entire testing and interview admission workflow.  ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Approve any candidate instantly without testing or    ║
║    interviews                                            ║
║  • Set any student to 'approved' regardless of their     ║
║    actual scores                                         ║
║  • Corrupt the integrity of the entire admission         ║
║    process                                               ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Seed data: cd backend && python seed_data.py         ║
║  3. Run: python docs/poc_scripts/poc_sec016_student_sta  ║
║     tus_bypass.py                                        ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (HTTP 422 — status field not in        ║
║    StudentUpdate)                                        ║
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

token = r.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# Get any student to test on
students = requests.get(f"{BASE_URL}/students/", headers=headers,
                        params={"limit": 1}, timeout=10).json()
if not students:
    print("SKIPPED -- no students found. Run seed_data.py first.")
    raise SystemExit(0)

student_id = students[0]["id"]
original_status = students[0].get("status", "unknown")
print(f"Student ID {student_id}, current status: {original_status}")

# Attempt to bypass workflow
r = requests.put(f"{BASE_URL}/students/{student_id}", headers=headers,
                 json={"status": "approved"}, timeout=10)

if r.status_code == 422:
    print("ATTACK BLOCKED -- status field rejected by schema validation (HTTP 422)")
elif r.status_code == 200 and r.json().get("status") == "approved":
    print("ATTACK SUCCEEDED -- student status bypassed to 'approved'!")
else:
    new_status = r.json().get("status", "N/A") if r.status_code == 200 else "N/A"
    print(f"ATTACK BLOCKED -- status={new_status}, HTTP {r.status_code}")
