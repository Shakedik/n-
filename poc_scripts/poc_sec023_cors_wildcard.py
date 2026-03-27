#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-023 -- CORS Wildcard (*) in Production
# Severity:    High
# Attack Type: CSRF / Cross-Origin Data Theft
# Defense:     security_layer/config.py (get_cors_origins)
# Run:         python docs/poc_scripts/poc_sec023_cors_wildcard.py
# Expected:    ATTACK BLOCKED -- evil origin not reflected in CORS header
# ═══════════════════════════════════════════════════════════════
"""
Send a preflight OPTIONS request with Origin: https://evil-attacker.com.
If the server responds with Access-Control-Allow-Origin: * or reflects the
evil origin back, any website can make credentialed cross-origin requests.
After the fix, only the explicit allowlist is accepted.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-023 — CORS Wildcard (*) Allows Any Origin           ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Sends an OPTIONS preflight with Origin: https://evil-   ║
║    attacker.com and checks if the server reflects or     ║
║    wildcards the origin.                                 ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Host a malicious website that reads API responses     ║
║    via the victim's browser                              ║
║  • Steal authentication tokens or PII using cross-       ║
║    origin JavaScript                                     ║
║  • Perform CSRF-like attacks with full read access to    ║
║    JSON responses                                        ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Run: python                                          ║
║     docs/poc_scripts/poc_sec023_cors_wildcard.py         ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (evil origin not in Access-Control-    ║
║    Allow-Origin)                                         ║
╚══════════════════════════════════════════════════════════╝
""")







try:
    import requests
except ImportError:
    raise SystemExit("pip install requests")

BASE_URL = "http://localhost:8000/api"
EVIL_ORIGIN = "https://evil-attacker.com"

try:
    r = requests.options(
        f"{BASE_URL}/auth/login",
        headers={
            "Origin": EVIL_ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type",
        },
        timeout=10,
    )
except requests.ConnectionError:
    raise SystemExit("Cannot connect to server. Start it with: uvicorn app.main:app --reload")

allow_origin = r.headers.get("access-control-allow-origin", "(not set)")
print(f"HTTP {r.status_code}")
print(f"Access-Control-Allow-Origin: {allow_origin}")

if allow_origin == "*":
    print(f"\nATTACK SUCCEEDED -- wildcard CORS header present! Any origin is allowed.")
elif allow_origin == EVIL_ORIGIN:
    print(f"\nATTACK SUCCEEDED -- evil origin reflected back (misconfigured allowlist)!")
else:
    print(f"\nATTACK BLOCKED -- evil origin not reflected; "
          f"server only allows configured origins (got: {allow_origin})")
