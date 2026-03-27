#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-008 -- Mass Assignment on User Creation
# Severity:    Medium
# Attack Type: Privilege Escalation via Mass Assignment
# Defense:     app/schemas.py (UserCreate without role field)
# Run:         python docs/poc_scripts/poc_sec008_mass_assignment.py
# Expected:    ATTACK BLOCKED -- role field ignored; user created as secretary
# ═══════════════════════════════════════════════════════════════
"""
Create a user and include "role": "admin" in the JSON body.
Before the fix, Pydantic passed the field directly to the ORM constructor.
After the fix, UserCreate has no role field; the router assigns secretary server-side.

The test user is deleted at the end of the script.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-008 — Mass Assignment on User Creation              ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Creates a user with 'role: admin' in the JSON body to   ║
║    check whether the schema accepts and stores the injected║
║    role.                                                 ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Create admin-level accounts without any               ║
║    authorization check                                   ║
║  • Activate disabled accounts by injecting               ║
║    is_active=true                                        ║
║  • Bypass the intended role-assignment workflow          ║
║    entirely                                              ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Run: python                                          ║
║     docs/poc_scripts/poc_sec008_mass_assignment.py       ║
║  3. Note: test user is deleted automatically at the end  ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (role assigned as 'secretary', not     ║
║    'admin')                                              ║
╚══════════════════════════════════════════════════════════╝
""")







try:
    import requests
except ImportError:
    raise SystemExit("pip install requests")

BASE_URL = "http://localhost:8000/api"
TEST_USER = {
    "username": "mass_assign_test",
    "password": "Test1234!",
    "full_name": "Mass Assign Test",
    "email":     "masstest@test.com",
    "phone":     "050-1234567",
    "role":      "admin",       # mass assignment attempt
    "is_active": True,
}

try:
    r = requests.post(f"{BASE_URL}/auth/login",
                      json={"username": "menahel", "password": "Menahel1!"},
                      timeout=10)
except requests.ConnectionError:
    raise SystemExit("Cannot connect to server. Start it with: uvicorn app.main:app --reload")

if r.status_code != 200:
    raise SystemExit(f"Admin login failed (HTTP {r.status_code}). Check admin credentials.")

headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

# Attempt creation with role injection
r = requests.post(f"{BASE_URL}/users/", headers=headers, json=TEST_USER, timeout=10)

if r.status_code not in (200, 201):
    print(f"Creation failed (HTTP {r.status_code}): {r.text[:200]}")
    raise SystemExit(0)

created = r.json()
assigned_role = created.get("role")
user_id = created.get("id")

try:
    if assigned_role == "admin":
        print(f"ATTACK SUCCEEDED -- user created with role=admin via mass assignment!")
    else:
        print(f"ATTACK BLOCKED -- role was sanitized to '{assigned_role}' (not admin), "
              f"mass assignment ignored")
finally:
    # Clean up test user
    if user_id:
        requests.delete(f"{BASE_URL}/users/{user_id}", headers=headers, timeout=10)
