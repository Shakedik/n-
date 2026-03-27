#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-001 -- Hardcoded JWT Secret Key
# Severity:    Critical
# Attack Type: Token Forgery
# Defense:     security_layer/config.py
# Run:         python docs/poc_scripts/poc_sec001_forged_jwt.py
# Expected:    ATTACK BLOCKED -- forged token rejected (HTTP 401)
# ═══════════════════════════════════════════════════════════════
"""
Forge a valid admin JWT using the old hardcoded secret "your-secret-key-here".
If the server accepts it, anyone who reads the source code can impersonate any user.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-001 — Hardcoded JWT Secret Key                      ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Forges a valid JWT access token using the original      ║
║    hardcoded secret 'your-secret-key-here' and attempts to║
║    access /auth/me.                                      ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Impersonate any user, including admin, without a      ║
║    password                                              ║
║  • Issue unlimited tokens that bypass all                ║
║    authentication                                        ║
║  • Persist access forever — no expiry matters once the   ║
║    key is known                                          ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Run: python                                          ║
║     docs/poc_scripts/poc_sec001_forged_jwt.py            ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED                                        ║
╚══════════════════════════════════════════════════════════╝
""")







import base64
import hashlib
import hmac
import json
import time

try:
    import requests
except ImportError:
    raise SystemExit("pip install requests")

BASE_URL = "http://localhost:8000/api"
KNOWN_SECRET = "your-secret-key-here"   # the original hardcoded default


def b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


header  = b64url(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
payload = b64url(json.dumps({
    "sub": "1",
    "type": "access",
    "exp": int(time.time()) + 3600,
}).encode())

signing_input = f"{header}.{payload}".encode()
sig = hmac.new(KNOWN_SECRET.encode(), signing_input, hashlib.sha256).digest()
forged_token = f"{header}.{payload}.{b64url(sig)}"

try:
    r = requests.get(
        f"{BASE_URL}/auth/me",
        headers={"Authorization": f"Bearer {forged_token}"},
        timeout=10,
    )
except requests.ConnectionError:
    raise SystemExit("Cannot connect to server. Start it with: uvicorn app.main:app --reload")

if r.status_code == 200:
    print(f"ATTACK SUCCEEDED -- forged token accepted! User: {r.json().get('username')}")
else:
    print(f"ATTACK BLOCKED -- forged token rejected (HTTP {r.status_code})")
