#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-011 -- Plaintext Credentials Printed to stdout
# Severity:    Medium
# Attack Type: Credential Theft via Log Aggregation
# Defense:     backend/init_db.py (_require_admin_password)
# Run:         python docs/poc_scripts/poc_sec011_no_stdout_creds.py
# Expected:    ATTACK BLOCKED -- no credentials in stdout/stderr
# ═══════════════════════════════════════════════════════════════
"""
Run init_db.py with a known ADMIN_INITIAL_PASSWORD and capture all output.
Before the fix: the script printed "password=Admin123!" to stdout.
After the fix: the password is never printed; only "username=admin" appears.

This script must be run from the repository root (yeshiva-management/).
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-011 — Plaintext Credentials Printed to stdout       ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Runs init_db.py with a test password and checks whether ║
║    the password appears anywhere in stdout or stderr     ║
║    output.                                               ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Read admin password from Docker logs, CI/CD logs, or  ║
║    log aggregators                                       ║
║  • Find credentials in any system that captures process  ║
║    output                                                ║
║  • Exploit the leak months later from archived log       ║
║    storage                                               ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Run: python                                          ║
║     docs/poc_scripts/poc_sec011_no_stdout_creds.py       ║
║  2. Note: no server needed — tests init_db.py in         ║
║     isolation                                            ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (no credentials in stdout/stderr)      ║
╚══════════════════════════════════════════════════════════╝
""")







import os
import subprocess
import sys

BACKEND_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "backend")
BACKEND_DIR = os.path.abspath(BACKEND_DIR)

INIT_SCRIPT = os.path.join(BACKEND_DIR, "init_db.py")

if not os.path.exists(INIT_SCRIPT):
    print(f"SKIPPED -- init_db.py not found at {INIT_SCRIPT}")
    raise SystemExit(0)

TEST_PASSWORD = "TestInit99!"
env = {
    **os.environ,
    "ADMIN_INITIAL_PASSWORD": TEST_PASSWORD,
    "APP_ENV": "test",
    "DATABASE_URL": "sqlite:///./test_sec011_tmp.db",
    # Provide dummy secrets so config validation passes
    "ACCESS_SECRET_KEY":  "a" * 32,
    "REFRESH_SECRET_KEY": "b" * 32,
}

result = subprocess.run(
    [sys.executable, "init_db.py"],
    capture_output=True,
    text=True,
    env=env,
    cwd=BACKEND_DIR,
)

combined = result.stdout + result.stderr
print("=== Captured stdout + stderr ===")
print(combined.strip() or "(empty)")
print("================================")

# Clean up temp DB
tmp_db = os.path.join(BACKEND_DIR, "test_sec011_tmp.db")
if os.path.exists(tmp_db):
    os.remove(tmp_db)

SENSITIVE = [TEST_PASSWORD, "Admin123!", "password=", "Password="]
leaked = [s for s in SENSITIVE if s in combined]

if leaked:
    print(f"\nATTACK SUCCEEDED -- credentials found in output: {leaked}")
else:
    print("\nATTACK BLOCKED -- no credentials found in stdout/stderr")
