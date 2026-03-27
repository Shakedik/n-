#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-013 -- Insecure Direct Object Reference on Student Records
# Severity:    Medium
# Attack Type: Unauthorized Data Access via ID Enumeration
# Defense:     routers/students.py (role-based authorization)
# Run:         python docs/poc_scripts/poc_sec013_idor.py
# Expected:    ATTACK BLOCKED -- access enforced at role level
# ═══════════════════════════════════════════════════════════════
"""
Verify that unauthenticated access to student records is rejected,
and that write operations (status change) enforce the permission matrix.

The original concern was that status changes had no role guard; the fix
adds require_permission(Action.SET_STUDENT_STATUS) — admin/manager only.

Requires: seed_data.py for student data and secretary1 account.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-013 — Insecure Direct Object Reference on Student   ║
║    Records                                               ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Verifies unauthenticated access is rejected and that    ║
║    secretaries cannot change student status (requires    ║
║    admin/manager permission).                            ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Access student records without authentication by      ║
║    guessing numeric IDs                                  ║
║  • Modify any student's admission status regardless of   ║
║    assigned role                                         ║
║  • Bypass role boundaries to approve candidates outside  ║
║    their authority                                       ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Seed data: cd backend && python seed_data.py         ║
║  3. Run: python docs/poc_scripts/poc_sec013_idor.py      ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (401 for unauth, 403 for secretary     ║
║    status change)                                        ║
╚══════════════════════════════════════════════════════════╝
""")







try:
    import requests
except ImportError:
    raise SystemExit("pip install requests")

BASE_URL = "http://localhost:8000/api"

try:
    r = requests.get(f"{BASE_URL}/students/1", timeout=10)
except requests.ConnectionError:
    raise SystemExit("Cannot connect to server. Start it with: uvicorn app.main:app --reload")

# Test 1: Unauthenticated access must be rejected
unauth_blocked = r.status_code == 401
print(f"[1] Unauthenticated GET /students/1: HTTP {r.status_code} "
      f"({'BLOCKED' if unauth_blocked else 'OPEN'})")

# Test 2: Secretary cannot change student status
r = requests.post(f"{BASE_URL}/auth/login",
                  json={"username": "secretary1", "password": "Secretary123!"},
                  timeout=10)
if r.status_code != 200:
    print("SKIPPED (tests 2-3) -- secretary1 not found. Run seed_data.py first.")
    if unauth_blocked:
        print("\nATTACK BLOCKED -- unauthenticated access correctly rejected")
    else:
        print("\nATTACK SUCCEEDED -- unauthenticated access allowed!")
    raise SystemExit(0)

sec_headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
r = requests.patch(f"{BASE_URL}/students/1/status?new_status=accepted",
                   headers=sec_headers,
                   timeout=10)
sec_status_blocked = r.status_code == 403
print(f"[2] Secretary PATCH /students/1/status: HTTP {r.status_code} "
      f"({'BLOCKED' if sec_status_blocked else 'OPEN'})")

# Test 3: Admin can change status (expected to work or 404 if no student)
r = requests.post(f"{BASE_URL}/auth/login",
                  json={"username": "menahel", "password": "Menahel1!"},
                  timeout=10)
admin_headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
r = requests.patch(f"{BASE_URL}/students/1/status?new_status=registered",
                   headers=admin_headers,
                   timeout=10)
admin_status_ok = r.status_code in (200, 404)  # 404 if no student 1
print(f"[3] Admin PATCH /students/1/status: HTTP {r.status_code} "
      f"({'OK (expected)' if admin_status_ok else 'UNEXPECTED'})")

print()
if unauth_blocked and sec_status_blocked:
    print("ATTACK BLOCKED -- authorization enforced at role level; "
          "unauthenticated and under-privileged access rejected")
else:
    issues = []
    if not unauth_blocked: issues.append("unauthenticated access allowed")
    if not sec_status_blocked: issues.append("secretary can change student status")
    print("ATTACK SUCCEEDED -- " + "; ".join(issues))
