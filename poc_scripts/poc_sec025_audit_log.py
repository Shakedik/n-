#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-025 -- No Audit Logging for Sensitive Operations
# Severity:    Medium
# Attack Type: Forensic Blind Spot (incident investigation impossible)
# Defense:     security_layer/audit_log.py
# Run:         python docs/poc_scripts/poc_sec025_audit_log.py
# Expected:    ATTACK BLOCKED -- audit log records sensitive operations
# Notes:       Imports backend modules directly (no server needed).
# ═══════════════════════════════════════════════════════════════
"""
Verify that the yeshiva.audit logger emits structured JSON events.
The test configures a temporary in-process FileHandler on the "yeshiva.audit"
logger, calls log_event() for several AuditEvent types, and checks that the
output contains valid JSON with the expected fields.

This tests the logging module in isolation — the same logger that is called
by routers/auth.py (LOGIN_SUCCESS, LOGIN_FAILURE, LOGOUT) and others.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-025 — No Audit Logging for Sensitive Operations     ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Calls log_event() directly for multiple AuditEvent types║
║    and verifies structured JSON entries are emitted to the║
║    logger.                                               ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Perform malicious actions (logins, data changes)      ║
║    with no audit trail                                   ║
║  • Prevent incident investigation after a breach — no    ║
║    forensic evidence                                     ║
║  • Violate GDPR/compliance requirements for access       ║
║    logging                                               ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Run: python                                          ║
║     docs/poc_scripts/poc_sec025_audit_log.py             ║
║  2. Note: no server needed — imports audit_log module    ║
║     directly                                             ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (structured JSON events emitted for all║
║    types)                                                ║
╚══════════════════════════════════════════════════════════╝
""")







import json
import logging
import os
import sys
import tempfile

BACKEND = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, BACKEND)

os.environ.setdefault("ACCESS_SECRET_KEY",  "a" * 32)
os.environ.setdefault("REFRESH_SECRET_KEY", "b" * 32)
os.environ.setdefault("DATABASE_URL",       "sqlite:///./test_sec025_tmp.db")
os.environ.setdefault("APP_ENV",            "development")

try:
    from app.security_layer.audit_log import log_event, AuditEvent
except ImportError as e:
    print(f"SKIPPED -- cannot import backend module: {e}")
    raise SystemExit(0)

# Attach a temporary file handler so we can capture the log output
audit_logger = logging.getLogger("yeshiva.audit")
audit_logger.setLevel(logging.INFO)

with tempfile.NamedTemporaryFile(mode="w", suffix=".audit.log",
                                  delete=False, dir=".") as tmp:
    tmp_path = tmp.name

file_handler = logging.FileHandler(tmp_path)
file_handler.setLevel(logging.INFO)
audit_logger.addHandler(file_handler)

# Emit several audit events
EVENTS_TO_TEST = [
    (AuditEvent.LOGIN_SUCCESS,  {"user_id": 1,    "user_role": "admin",     "result": "success"}),
    (AuditEvent.LOGIN_FAILURE,  {"user_id": None, "result": "failure",      "detail": "Wrong password"}),
    (AuditEvent.LOGOUT,         {"user_id": 1,    "user_role": "admin"}),
    (AuditEvent.GRADE_ENTERED,  {"user_id": 2,    "user_role": "secretary", "target_resource": "student_test", "target_id": 42}),
]

for event, kwargs in EVENTS_TO_TEST:
    log_event(event, **kwargs)

file_handler.flush()
file_handler.close()
audit_logger.removeHandler(file_handler)

# Read and verify the output
try:
    with open(tmp_path) as f:
        lines = [l.strip() for l in f if l.strip()]
finally:
    os.unlink(tmp_path)

print(f"Log lines emitted: {len(lines)}")

if not lines:
    print("\nATTACK SUCCEEDED -- no audit log entries emitted! Sensitive ops leave no trace.")
    raise SystemExit(0)

all_valid = True
for i, line in enumerate(lines):
    try:
        # The logger format is "LEVEL - JSON" or plain JSON
        json_part = line.split(" - ", maxsplit=1)[-1].strip()
        entry = json.loads(json_part)
        event_name = entry.get("event", "(missing)")
        user_id    = entry.get("user_id", "(missing)")
        timestamp  = entry.get("timestamp", "(missing)")
        print(f"  [OK] event={event_name}  user_id={user_id}  timestamp={timestamp[:19]}")
    except (json.JSONDecodeError, IndexError) as e:
        print(f"  [FAIL] line {i+1} is not valid JSON: {line[:80]}")
        all_valid = False

print()
required_events = {e.value for e, _ in EVENTS_TO_TEST}
found_events    = set()
for line in lines:
    try:
        json_part = line.split(" - ", maxsplit=1)[-1].strip()
        entry = json.loads(json_part)
        found_events.add(entry.get("event"))
    except Exception:
        pass

missing = required_events - found_events
if missing:
    print(f"ATTACK SUCCEEDED -- missing audit events: {missing}")
elif not all_valid:
    print("ATTACK SUCCEEDED -- audit log entries are malformed (not valid JSON)")
else:
    print("ATTACK BLOCKED -- audit log records sensitive operations with structured JSON events")
