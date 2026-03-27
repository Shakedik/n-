#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-005 -- Stateless Logout (Tokens Valid After Logout)
# Severity:    High
# Attack Type: Token Replay
# Defense:     security_layer/token_blacklist.py
# Run:         python docs/poc_scripts/poc_sec005_logout_revocation.py
# Expected:    ATTACK BLOCKED -- token rejected after logout (HTTP 401)
# ═══════════════════════════════════════════════════════════════
"""
Login, obtain an access token, call /auth/logout, then attempt to reuse the
same token.  Without JTI blacklisting the token stays valid for its full 30-min
lifetime even after logout — an attacker who stole it retains access.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-005 — Stateless Logout — Tokens Valid After Logout  ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Logs in, calls /auth/logout, then reuses the same access║
║    token. After the fix the JTI is blacklisted and the   ║
║    token is rejected.                                    ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Retain full API access for up to 30 minutes after     ║
║    the victim logs out                                   ║
║  • Continue acting as the user even after password       ║
║    change                                                ║
║  • Exploit stolen tokens from logs/cache with no         ║
║    server-side invalidation                              ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Run: python                                          ║
║     docs/poc_scripts/poc_sec005_logout_revocation.py     ║
║  3. Note: needs working admin credentials                ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (HTTP 401 after logout)                ║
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
print(f"[1] Logged in. Token (first 30 chars): {token[:30]}...")

# Confirm token works before logout
r = requests.get(f"{BASE_URL}/auth/me", headers=headers, timeout=10)
print(f"[2] Before logout: HTTP {r.status_code} -- "
      f"{'user: ' + r.json().get('username','?') if r.status_code == 200 else r.json()}")

# Logout
r = requests.post(f"{BASE_URL}/auth/logout", headers=headers, timeout=10)
print(f"[3] Logout:        HTTP {r.status_code}")

# Attempt to reuse the same token
r = requests.get(f"{BASE_URL}/auth/me", headers=headers, timeout=10)
print(f"[4] After logout:  HTTP {r.status_code}")

if r.status_code == 200:
    print(f"\nATTACK SUCCEEDED -- token still valid after logout! User: {r.json().get('username')}")
else:
    print(f"\nATTACK BLOCKED -- token rejected after logout (HTTP {r.status_code})")
