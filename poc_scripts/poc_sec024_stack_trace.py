#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-024 -- Error Messages Leak Stack Traces
# Severity:    Medium
# Attack Type: Information Disclosure
# Defense:     app/main.py (global exception handler)
# Run:         python docs/poc_scripts/poc_sec024_stack_trace.py
# Expected:    ATTACK BLOCKED -- generic error returned, no internals in response
# ═══════════════════════════════════════════════════════════════
"""
Trigger various error conditions and inspect the HTTP response body.
Before the fix: Python tracebacks (file paths, line numbers, variable names)
appeared in 500 responses.
After the fix: the global handler returns {"detail":"Internal server error"}
and logs the full traceback server-side only.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-024 — Error Responses Leak Python Stack Traces      ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Sends malformed input to trigger internal errors and    ║
║    checks whether Traceback or file paths appear in the  ║
║    response body.                                        ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Map internal file paths, module names, and library    ║
║    versions                                              ║
║  • Identify ORM query structures to craft targeted SQL   ║
║    injection                                             ║
║  • Find function signatures and variable names to guide  ║
║    exploit development                                   ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Run: python                                          ║
║     docs/poc_scripts/poc_sec024_stack_trace.py           ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (generic error, no Traceback in        ║
║    response)                                             ║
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
    raise SystemExit(f"Login failed (HTTP {r.status_code}).")

headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

# Probe inputs designed to trigger unhandled paths
PROBES = [
    ("GET",  "/students/not-an-integer",       None),
    ("GET",  "/tests/days/not-an-integer",     None),
    ("POST", "/interviews/schedule",           {"student_id": None, "interview_day_id": None}),
]

LEAK_MARKERS = ["Traceback", 'File "', "line ", "sqlalchemy", "AttributeError", "KeyError"]

any_leak = False
for method, path, body in PROBES:
    if method == "GET":
        r = requests.get(f"{BASE_URL}{path}", headers=headers, timeout=10)
    else:
        r = requests.post(f"{BASE_URL}{path}", headers=headers, json=body, timeout=10)

    response_text = r.text
    leaked = [m for m in LEAK_MARKERS if m in response_text]
    print(f"  {method} {path}: HTTP {r.status_code}  "
          f"{'LEAKED: ' + str(leaked) if leaked else 'clean'}")
    if leaked:
        any_leak = True

print()
if any_leak:
    print("ATTACK SUCCEEDED -- stack trace / internal info leaked in response body!")
else:
    print("ATTACK BLOCKED -- all error responses are generic; no internals exposed")
