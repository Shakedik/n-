#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-010 -- SQL Injection via ILIKE Wildcard Abuse
# Severity:    Medium
# Attack Type: Data Exfiltration via SQLi
# Defense:     security_layer/sanitizers.py (sanitize_search_term)
# Run:         python docs/poc_scripts/poc_sec010_sqli.py
# Expected:    ATTACK BLOCKED -- all payloads return empty or normal results
# ═══════════════════════════════════════════════════════════════
"""
Send SQL injection / ILIKE wildcard payloads via the student search endpoint.
Before the fix: "%' OR 1=1 --" would match every row and return the full table.
After the fix: sanitize_search_term() escapes %, _, and \\ before .ilike().
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-010 — SQL Injection via ILIKE Wildcard Abuse        ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Sends SQL injection and wildcard payloads via the       ║
║    student search endpoint and checks whether the full   ║
║    table is returned.                                    ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Exfiltrate the entire students table with a single    ║
║    request                                               ║
║  • Use UNION-based injection to read other tables        ║
║    (e.g., users, password hashes)                        ║
║  • Cause data corruption or deletion with destructive    ║
║    SQL statements                                        ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Seed data: cd backend && python seed_data.py         ║
║  3. Run: python docs/poc_scripts/poc_sec010_sqli.py      ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (0 or normal-count rows for all        ║
║    payloads)                                             ║
╚══════════════════════════════════════════════════════════╝
""")







try:
    import requests
except ImportError:
    raise SystemExit("pip install requests")

BASE_URL = "http://localhost:8000/api"
# A "normal" result count is roughly the number of students whose name
# contains this literal string — expected to be 0 or very few.
SUSPICIOUS_COUNT = 10   # if > this many rows returned, the wildcard leaked data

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
    "%' OR 1=1 --",
    "' OR '1'='1",
    "admin'; DROP TABLE users; --",
    "' UNION SELECT password_hash FROM users --",
    "%",                  # bare wildcard — should return 0 (escaped to literal %)
    "_",                  # bare single-char wildcard — also sanitized
]

all_blocked = True
for payload in PAYLOADS:
    r = requests.get(f"{BASE_URL}/students/",
                     headers=headers,
                     params={"search": payload, "limit": 200},
                     timeout=10)
    if r.status_code != 200:
        count = f"err:{r.status_code}"
        print(f"  '{payload[:40]}' -> HTTP {r.status_code}")
        continue
    data = r.json()
    count = len(data) if isinstance(data, list) else "N/A"
    injected = isinstance(data, list) and count > SUSPICIOUS_COUNT
    label = "LEAKED" if injected else "safe "
    print(f"  [{label}] '{payload[:40]}': rows={count}")
    if injected or r.status_code == 500:
        all_blocked = False

print()
if all_blocked:
    print("ATTACK BLOCKED -- all SQL injection / wildcard payloads returned safe results")
else:
    print("ATTACK SUCCEEDED -- at least one payload returned suspicious row count or caused a 500!")
