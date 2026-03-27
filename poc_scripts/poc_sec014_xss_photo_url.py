#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-014 -- Stored XSS / SSRF via photo_url Field
# Severity:    High
# Attack Type: XSS / SSRF
# Defense:     security_layer/validators.py (validate_photo_url)
# Run:         python docs/poc_scripts/poc_sec014_xss_photo_url.py
# Expected:    ATTACK BLOCKED -- all malicious URLs rejected (HTTP 422)
# ═══════════════════════════════════════════════════════════════
"""
Attempt to store dangerous URLs in the photo_url field:
  - javascript: / data: / vbscript: schemes  -> XSS when rendered as href/src
  - Private-IP URLs (RFC-1918, link-local)   -> SSRF to internal network
  - localhost URLs                            -> SSRF to loopback services

After the fix, validate_photo_url() rejects everything except HTTPS URLs
pointing to public IP addresses.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-014 — Stored XSS / SSRF via photo_url Field         ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Attempts to store javascript:, data:, vbscript:, and    ║
║    private-IP URLs in the photo_url field via PATCH      ║
║    /users/me.                                            ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Execute JavaScript in any admin's browser when they   ║
║    view the profile                                      ║
║  • Steal session cookies, exfiltrate data, or hijack     ║
║    the admin session                                     ║
║  • Reach internal network services (AWS metadata,        ║
║    internal APIs) via SSRF                               ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Run: python                                          ║
║     docs/poc_scripts/poc_sec014_xss_photo_url.py         ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (HTTP 422 for all malicious URLs)      ║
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

headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

PAYLOADS = [
    "javascript:alert(document.cookie)",
    "data:text/html,<script>alert(1)</script>",
    "vbscript:msgbox(1)",
    "http://192.168.1.1/internal-admin",          # RFC-1918
    "http://10.0.0.1/steal",                       # RFC-1918
    "http://172.16.0.1/metadata",                  # RFC-1918
    "http://169.254.169.254/latest/meta-data/",    # AWS metadata SSRF
    "http://localhost/admin",                       # loopback SSRF
]

all_blocked = True
for payload in PAYLOADS:
    r = requests.put(f"{BASE_URL}/users/me/profile",
                     headers=headers,
                     json={"photo_url": payload},
                     timeout=10)
    if r.status_code == 422:
        print(f"  BLOCKED (422): {payload[:60]}")
    else:
        print(f"  ACCEPTED (HTTP {r.status_code}): {payload[:60]}")
        all_blocked = False

print()
if all_blocked:
    print("ATTACK BLOCKED -- all XSS/SSRF photo_url payloads rejected by validate_photo_url()")
else:
    print("ATTACK SUCCEEDED -- at least one malicious photo_url was accepted and stored!")
