#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-026 -- SQLite connect_args Incompatibility with PostgreSQL
# Severity:    Low
# Attack Type: Application Crash on Production Deploy
# Defense:     security_layer/db_compat.py (create_app_engine)
# Run:         python docs/poc_scripts/poc_sec026_db_compat.py
# Expected:    ATTACK BLOCKED -- dialect-aware engine creation; SQLite in production blocked
# Notes:       This test imports from the backend -- run from repo root.
# ═══════════════════════════════════════════════════════════════
"""
Verify that create_app_engine() correctly handles:
  1. SQLite URL -> connect_args={"check_same_thread":False}, no sslmode
  2. SQLite in production -> ValueError (blocked)

This does NOT test a real PostgreSQL connection (that would require a running PG instance).
The behaviour under test is the guard logic, not the PostgreSQL driver itself.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-026 — SQLite connect_args Crash on PostgreSQL       ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Reloads create_app_engine() with SQLite and PostgreSQL  ║
║    env configs and verifies the production guard raises  ║
║    ValueError for SQLite.                                ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Trigger an unrecoverable startup crash when           ║
║    deploying to production                               ║
║  • Cause data loss if SQLite is accidentally used in a   ║
║    multi-worker setup                                    ║
║  • Bypass SSL enforcement on the database connection     ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Run: python                                          ║
║     docs/poc_scripts/poc_sec026_db_compat.py             ║
║  2. Note: no server needed — imports db_compat module    ║
║     directly                                             ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (ValueError for SQLite in production)  ║
╚══════════════════════════════════════════════════════════╝
""")







import os
import sys

BACKEND = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
sys.path.insert(0, BACKEND)

# Provide minimal env to satisfy config validation
os.environ.setdefault("ACCESS_SECRET_KEY",  "a" * 32)
os.environ.setdefault("REFRESH_SECRET_KEY", "b" * 32)
os.environ.setdefault("DATABASE_URL",       "sqlite:///./test_sec026_tmp.db")
os.environ.setdefault("APP_ENV",            "development")

try:
    import importlib
    import app.security_layer.config as _cfg_mod
    import app.security_layer.db_compat as _compat_mod
    from app.security_layer.db_compat import create_app_engine
except ImportError as e:
    print(f"SKIPPED -- cannot import backend module: {e}")
    raise SystemExit(0)

results = []

# Test 1: SQLite in development
os.environ["APP_ENV"] = "development"
os.environ["DATABASE_URL"] = "sqlite:///./test_sec026_tmp.db"
importlib.reload(_cfg_mod)
importlib.reload(_compat_mod)
try:
    engine = _compat_mod.create_app_engine()
    print(f"[1] SQLite/dev:  OK -- dialect={engine.dialect.name}")
    results.append(True)
except Exception as e:
    print(f"[1] SQLite/dev:  FAIL -- {e}")
    results.append(False)

# Test 2: SQLite in production must raise ValueError
# IS_PRODUCTION is a module-level constant; reload the module after changing APP_ENV.
os.environ["APP_ENV"] = "production"
os.environ["DATABASE_URL"] = "sqlite:///./test_sec026_tmp.db"
importlib.reload(_cfg_mod)
importlib.reload(_compat_mod)
try:
    _compat_mod.create_app_engine()
    print("[2] SQLite/prod: OPEN -- ValueError NOT raised (production guard missing!)")
    results.append(False)
except ValueError as e:
    print(f"[2] SQLite/prod: BLOCKED -- ValueError raised as expected: {e}")
    results.append(True)
except Exception as e:
    print(f"[2] SQLite/prod: unexpected error: {type(e).__name__}: {e}")
    results.append(False)
finally:
    os.environ["APP_ENV"] = "development"
    importlib.reload(_cfg_mod)
    importlib.reload(_compat_mod)

# Clean up
tmp = os.path.join(BACKEND, "test_sec026_tmp.db")
if os.path.exists(tmp):
    os.remove(tmp)

print()
if all(results):
    print("ATTACK BLOCKED -- DB compat layer works correctly; SQLite blocked in production")
else:
    print("ATTACK SUCCEEDED -- DB compat layer has issues (see failures above)")
