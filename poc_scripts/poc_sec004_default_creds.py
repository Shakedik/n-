#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-004 -- Default Admin Credentials in Init Script
# Severity:    Critical
# Attack Type: Credential Theft
# Defense:     backend/init_db.py
# Run:         python docs/poc_scripts/poc_sec004_default_creds.py
# Expected:    ATTACK BLOCKED -- default credentials rejected (HTTP 401)
# ═══════════════════════════════════════════════════════════════
"""
Try the hardcoded default password "Admin123!" that was printed to stdout
in the original init_db.py.  After the fix, that password is never used or
printed; ADMIN_INITIAL_PASSWORD must be set at init time.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-004 — Default Admin Credentials in Init Script      ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Tries the hardcoded default password 'Admin123!' that   ║
║    was printed to stdout in the original init_db.py.     ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Gain full admin access with a publicly known          ║
║    password                                              ║
║  • Access the password from any system that captures     ║
║    stdout/logs                                           ║
║  • Exploit CI pipeline logs, Docker logs, or log         ║
║    aggregators                                           ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Run: python                                          ║
║     docs/poc_scripts/poc_sec004_default_creds.py         ║
║  3. Note: BLOCKED only if admin password was changed     ║
║     from 'Admin123!'                                     ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (HTTP 401 if password was changed)     ║
╚══════════════════════════════════════════════════════════╝
""")







try:
    import requests
except ImportError:
    raise SystemExit("pip install requests")

BASE_URL = "http://localhost:8000/api"
DEFAULT_CREDS = {"username": "admin", "password": "Admin123!"}

try:
    r = requests.post(f"{BASE_URL}/auth/login", json=DEFAULT_CREDS, timeout=10)
except requests.ConnectionError:
    raise SystemExit("Cannot connect to server. Start it with: uvicorn app.main:app --reload")

if r.status_code == 200:
    token = r.json().get("access_token", "")[:30]
    print(f"ATTACK SUCCEEDED -- default credentials accepted! Token: {token}...")
else:
    print(f"ATTACK BLOCKED -- default credentials rejected (HTTP {r.status_code})")
