#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-018 -- Missing Security Headers
# Severity:    Medium
# Attack Type: XSS / Clickjacking / Information Disclosure
# Defense:     security_layer/headers.py (SecurityHeadersMiddleware)
# Run:         python docs/poc_scripts/poc_sec018_security_headers.py
# Expected:    ATTACK BLOCKED -- all required headers present, deprecated absent
# ═══════════════════════════════════════════════════════════════
"""
Fetch /health and verify that the OWASP-recommended security headers are present.
Also verify that the deprecated X-XSS-Protection header is ABSENT (it can cause
browser DoS when set to "1; mode=block").
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-018 — Missing Security Headers                      ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Fetches /api/health and checks for all OWASP-required   ║
║    headers. Also verifies the deprecated X-XSS-Protection║
║    is absent.                                            ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Execute XSS payloads without restriction (no          ║
║    Content-Security-Policy)                              ║
║  • Embed the app in an iframe for clickjacking attacks   ║
║    (no X-Frame-Options)                                  ║
║  • Cause browser DoS via X-XSS-Protection: 1;            ║
║    mode=block on old browsers                            ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Run: python                                          ║
║     docs/poc_scripts/poc_sec018_security_headers.py      ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (all 5 headers present, X-XSS-         ║
║    Protection absent)                                    ║
╚══════════════════════════════════════════════════════════╝
""")







try:
    import requests
except ImportError:
    raise SystemExit("pip install requests")

BASE_URL = "http://localhost:8000/api"

try:
    r = requests.get(f"{BASE_URL}/health", timeout=10)
except requests.ConnectionError:
    raise SystemExit("Cannot connect to server. Start it with: uvicorn app.main:app --reload")

hdrs = r.headers

REQUIRED = {
    "X-Content-Type-Options":  "nosniff",
    "X-Frame-Options":         "DENY",
    "Referrer-Policy":         None,    # any value accepted
    "Permissions-Policy":      None,
    "Content-Security-Policy": None,
}
MUST_NOT_EXIST = ["X-XSS-Protection"]

print("=== Security Header Audit ===")
all_ok = True
for header, expected_value in REQUIRED.items():
    value = hdrs.get(header, "(missing)")
    present = header in hdrs
    value_ok = expected_value is None or (present and expected_value.lower() in value.lower())
    ok = present and value_ok
    symbol = "OK  " if ok else "FAIL"
    print(f"  [{symbol}] {header}: {value[:80]}")
    if not ok:
        all_ok = False

for header in MUST_NOT_EXIST:
    if header in hdrs:
        print(f"  [FAIL] {header}: {hdrs[header]} (MUST be absent -- deprecated, causes browser DoS)")
        all_ok = False
    else:
        print(f"  [OK  ] {header}: (correctly absent)")

print()
if all_ok:
    print("ATTACK BLOCKED -- all required security headers present; deprecated headers absent")
else:
    print("ATTACK SUCCEEDED -- one or more security headers missing or misconfigured")
