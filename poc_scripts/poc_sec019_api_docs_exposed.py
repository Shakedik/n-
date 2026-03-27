#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-019 -- API Docs Exposed in Production
# Severity:    Medium
# Attack Type: Reconnaissance / API Enumeration
# Defense:     app/main.py (docs_url=None in production)
# Run:         APP_ENV=production python docs/poc_scripts/poc_sec019_api_docs_exposed.py
# Expected:    ATTACK BLOCKED -- docs return 404 when APP_ENV=production
# Notes:       In development (APP_ENV=development), /docs is expected to be open.
#              Set APP_ENV=production to test the production guard.
# ═══════════════════════════════════════════════════════════════
"""
Check whether Swagger UI (/docs), ReDoc (/redoc), and OpenAPI JSON (/openapi.json)
are accessible.  In production these must return 404 to prevent free API enumeration.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-019 — API Documentation Exposed in Production       ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Checks whether /api/docs, /api/redoc, and               ║
║    /api/openapi.json return HTTP 200 when                ║
║    APP_ENV=production.                                   ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Browse a full interactive API explorer without        ║
║    authentication                                        ║
║  • Discover all endpoints, parameters, and expected      ║
║    payloads instantly                                    ║
║  • Use Swagger UI to craft and send attack requests via  ║
║    the browser                                           ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server with production mode:                   ║
║     APP_ENV=production uvicorn ...                       ║
║  2. Run: APP_ENV=production python                       ║
║     docs/poc_scripts/poc_sec019_api_docs_exposed.py      ║
║  3. Note: in development mode, /api/docs being open is   ║
║     expected                                             ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (HTTP 404 for all doc endpoints in     ║
║    production)                                           ║
╚══════════════════════════════════════════════════════════╝
""")







import os

try:
    import requests
except ImportError:
    raise SystemExit("pip install requests")

BASE_URL = "http://localhost:8000/api"
APP_ENV  = os.getenv("APP_ENV", "development")

try:
    requests.get(f"{BASE_URL}/health", timeout=5)
except requests.ConnectionError:
    raise SystemExit("Cannot connect to server. Start it with: uvicorn app.main:app --reload")

print(f"Testing API docs visibility (APP_ENV={APP_ENV})")
endpoints = ["/api/docs", "/api/redoc", "/api/openapi.json"]
exposed = []
for ep in endpoints:
    r = requests.get(f"http://localhost:8000{ep}", allow_redirects=False, timeout=10)
    label = "EXPOSED" if r.status_code == 200 else f"HTTP {r.status_code}"
    print(f"  {ep}: {label}")
    if r.status_code == 200:
        exposed.append(ep)

print()
if APP_ENV == "production":
    if exposed:
        print(f"ATTACK SUCCEEDED -- API docs accessible in production: {exposed}")
    else:
        print("ATTACK BLOCKED -- API docs correctly hidden in production (HTTP 404)")
else:
    if exposed:
        print(f"ATTACK BLOCKED -- running in {APP_ENV}; docs being open is expected behaviour")
    else:
        print(f"NOTE: docs not accessible in {APP_ENV} either (unexpected; check server config)")
