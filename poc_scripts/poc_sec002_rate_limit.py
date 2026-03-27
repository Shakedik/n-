#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-002 -- No Rate Limiting on Login
# Severity:    High
# Attack Type: Brute Force / Credential Stuffing
# Defense:     security_layer/rate_limiting.py
# Run:         python docs/poc_scripts/poc_sec002_rate_limit.py
# Expected:    ATTACK BLOCKED -- rate limit triggered at attempt 6
# ═══════════════════════════════════════════════════════════════
"""
Send 11 rapid login attempts from the same IP and verify that the server
enforces a 5/minute rate limit (HTTP 429) starting at the 6th request.
Without rate limiting, brute-force attacks are feasible despite bcrypt.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-002 — No Rate Limiting on Login                     ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Sends 11 rapid login attempts from the same IP and      ║
║    checks that HTTP 429 is returned starting at the 6th  ║
║    request.                                              ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Brute-force ~600 password guesses per minute despite  ║
║    bcrypt                                                ║
║  • Run credential-stuffing attacks from a single IP      ║
║    undetected                                            ║
║  • Enumerate valid usernames at high speed via response  ║
║    timing                                                ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Run: python                                          ║
║     docs/poc_scripts/poc_sec002_rate_limit.py            ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (HTTP 429 at attempt 6)                ║
╚══════════════════════════════════════════════════════════╝
""")







import time

try:
    import requests
except ImportError:
    raise SystemExit("pip install requests")

BASE_URL = "http://localhost:8000/api"

try:
    # First request to confirm server is up
    requests.get(f"{BASE_URL}/health", timeout=5)
except requests.ConnectionError:
    raise SystemExit("Cannot connect to server. Start it with: uvicorn app.main:app --reload")

print("Sending 11 rapid login attempts (5/minute limit expected)...")
blocked_at = None
for i in range(1, 12):
    r = requests.post(f"{BASE_URL}/auth/login",
                      json={"username": "admin", "password": f"wrong_password_{i}"},
                      timeout=10)
    print(f"  Attempt {i:2d}: HTTP {r.status_code}")
    if r.status_code == 429:
        blocked_at = i
        break
    time.sleep(0.05)   # 50 ms — well under 1/s, but stays within the minute window

if blocked_at:
    print(f"\nATTACK BLOCKED -- rate limit triggered at attempt {blocked_at} (HTTP 429)")
else:
    print("\nATTACK SUCCEEDED -- 11 attempts all reached auth logic (no rate limit active)")
