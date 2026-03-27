#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-012 -- No is_active Check on Protected Routes
# Severity:    Medium
# Attack Type: Authentication Bypass via Deactivated Account
# Defense:     app/dependencies.py (get_current_user)
# Run:         python docs/poc_scripts/poc_sec012_inactive_user.py
# Expected:    ATTACK BLOCKED -- deactivated user rejected (HTTP 401)
# ═══════════════════════════════════════════════════════════════
"""
Create a user, log in to get a token, deactivate the user, then try to use
the still-valid token.  Before the fix: the token stays valid since is_active
was only checked at login.  After the fix: get_current_user() queries the DB
on every request and rejects users with is_active=False.

Test user is deleted at the end of the script.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-012 — No is_active Check on Protected Routes        ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Creates a user, logs in, deactivates the account, then  ║
║    verifies the still-valid token is rejected by         ║
║    get_current_user().                                   ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Retain API access even after an admin deactivates     ║
║    the account                                           ║
║  • Continue operating for up to 30 minutes after         ║
║    account suspension                                    ║
║  • Bypass emergency account lockout procedures           ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Run: python                                          ║
║     docs/poc_scripts/poc_sec012_inactive_user.py         ║
║  3. Note: creates and deletes a test user automatically  ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (HTTP 401 after account deactivation)  ║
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
    raise SystemExit(f"Admin login failed (HTTP {r.status_code}).")

admin_headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

# Create a test user
r = requests.post(f"{BASE_URL}/users/", headers=admin_headers, json={
    "username": "inactive_test_user",
    "password": "Test1234!",
    "full_name": "Inactive Test",
    "email":     "inactive@test.com",
    "phone":     "050-9999999",
}, timeout=10)
if r.status_code not in (200, 201):
    raise SystemExit(f"Could not create test user: {r.status_code} {r.text[:100]}")

test_user_id = r.json()["id"]

try:
    # Activate the test user (ensure is_active=True before login)
    requests.put(f"{BASE_URL}/users/{test_user_id}",
                 headers=admin_headers,
                 json={"is_active": True},
                 timeout=10)

    # Login as test user to get a valid token
    r = requests.post(f"{BASE_URL}/auth/login",
                      json={"username": "inactive_test_user", "password": "Test1234!"},
                      timeout=10)
    if r.status_code != 200:
        print(f"SKIPPED -- could not log in as test user (HTTP {r.status_code})")
        raise SystemExit(0)

    test_token = r.json()["access_token"]
    test_headers = {"Authorization": f"Bearer {test_token}"}
    print("[1] Test user logged in and token obtained")

    # Deactivate the user while the token is still live
    requests.put(f"{BASE_URL}/users/{test_user_id}",
                 headers=admin_headers,
                 json={"is_active": False},
                 timeout=10)
    print("[2] Admin deactivated the test user")

    # Attempt to use the still-valid token
    r = requests.get(f"{BASE_URL}/auth/me", headers=test_headers, timeout=10)
    print(f"[3] Token reuse attempt: HTTP {r.status_code}")

    if r.status_code == 200:
        print(f"\nATTACK SUCCEEDED -- deactivated user token still works! "
              f"username: {r.json().get('username')}")
    else:
        print(f"\nATTACK BLOCKED -- deactivated user rejected (HTTP {r.status_code})")

finally:
    requests.delete(f"{BASE_URL}/users/{test_user_id}", headers=admin_headers, timeout=10)
