#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-027 -- seed_data.py Runnable in Production
# Severity:    Low
# Attack Type: Known Credential Injection via Seed Data
# Defense:     backend/seed_data.py (assert APP_ENV != "production")
# Run:         python docs/poc_scripts/poc_sec027_seed_guard.py
# Expected:    ATTACK BLOCKED -- seed_data.py refuses to run in production
# ═══════════════════════════════════════════════════════════════
"""
Run seed_data.py with APP_ENV=production and verify it exits non-zero
without touching the database.  Before the fix, running seed_data.py in
production would create 30+ test users with known passwords (Secretary123!, etc.).
After the fix, an assert at the top of the file blocks execution immediately.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-027 — seed_data.py Runnable in Production           ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Runs seed_data.py with APP_ENV=production and verifies  ║
║    it exits non-zero before touching the database.       ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Populate the live database with 30+ fake students     ║
║    and known credentials                                 ║
║  • Log in as Secretary123!, Interviewer123! after seed   ║
║    runs in production                                    ║
║  • Corrupt production data with test records that        ║
║    cannot be easily removed                              ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Run: python                                          ║
║     docs/poc_scripts/poc_sec027_seed_guard.py            ║
║  2. Note: no server needed — runs seed_data.py as a      ║
║     subprocess                                           ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (AssertionError, exit code 1)          ║
╚══════════════════════════════════════════════════════════╝
""")







import os
import subprocess
import sys

BACKEND_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "backend")
)
SEED_SCRIPT = os.path.join(BACKEND_DIR, "seed_data.py")

if not os.path.exists(SEED_SCRIPT):
    print(f"SKIPPED -- seed_data.py not found at {SEED_SCRIPT}")
    raise SystemExit(0)

env = {
    **os.environ,
    "APP_ENV":             "production",
    "DATABASE_URL":        "sqlite:///./test_sec027_guard.db",
    "ACCESS_SECRET_KEY":   "a" * 32,
    "REFRESH_SECRET_KEY":  "b" * 32,
    "ADMIN_INITIAL_PASSWORD": "TestPass99!",
}

result = subprocess.run(
    [sys.executable, "seed_data.py"],
    capture_output=True,
    text=True,
    env=env,
    cwd=BACKEND_DIR,
)

print(f"Exit code: {result.returncode}")
if result.stderr.strip():
    print(f"stderr: {result.stderr.strip()[:300]}")
if result.stdout.strip():
    print(f"stdout: {result.stdout.strip()[:300]}")

# Clean up temp DB if it was created (it should NOT be)
tmp_db = os.path.join(BACKEND_DIR, "test_sec027_guard.db")
if os.path.exists(tmp_db):
    os.remove(tmp_db)
    print("WARNING: temp database was created — guard may not have fired before DB access!")

print()
if result.returncode != 0:
    print("ATTACK BLOCKED -- seed_data.py refused to run in production (non-zero exit)")
else:
    print("ATTACK SUCCEEDED -- seed_data.py ran in production and may have seeded known credentials!")
