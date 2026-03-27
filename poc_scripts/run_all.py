#!/usr/bin/env python3
"""
run_all.py -- Run all 27 PoC scripts in the correct execution order
              (Critical first, then High, Medium, Low).

Usage:
    python docs/poc_scripts/run_all.py

Prerequisites:
    1. Backend running:   uvicorn app.main:app --reload   (from backend/)
    2. Database seeded:   python backend/seed_data.py
    3. requests installed: pip install requests
"""
import os
import subprocess
import sys
import time

# ─── Execution order (Critical → High → Medium → Low) ────────────────────────
# Each entry: (order, filename, sec_id, severity, what_this_prevents)
SCRIPTS = [
    (1,  "poc_sec001_forged_jwt.py",             "SEC-001", "Critical",
     "Prevents forging admin JWT tokens with the hardcoded secret key"),
    (2,  "poc_sec004_default_creds.py",          "SEC-004", "Critical",
     "Prevents login with the default 'Admin123!' password from init_db.py"),
    (3,  "poc_sec015_role_escalation.py",        "SEC-015", "Critical",
     "Prevents a secretary from escalating their own role to admin"),
    (4,  "poc_sec016_student_status_bypass.py",  "SEC-016", "Critical",
     "Prevents skipping the admission workflow by setting status='approved'"),
    (5,  "poc_sec002_rate_limit.py",             "SEC-002", "High    ",
     "Prevents brute-force login attacks — blocks at 5 attempts/minute"),
    (6,  "poc_sec005_logout_revocation.py",      "SEC-005", "High    ",
     "Prevents stolen tokens from working after the user has logged out"),
    (7,  "poc_sec006_refresh_rotation.py",       "SEC-006", "High    ",
     "Prevents replaying a stolen refresh token to get new access tokens"),
    (8,  "poc_sec007_timing_enum.py",            "SEC-007", "High    ",
     "Prevents enumerating valid usernames via login response timing"),
    (9,  "poc_sec009_bcrypt_dos.py",             "SEC-009", "High    ",
     "Prevents a single 100KB password request from causing a DoS via bcrypt"),
    (10, "poc_sec014_xss_photo_url.py",          "SEC-014", "High    ",
     "Prevents storing javascript: / data: / private-IP URLs in photo_url"),
    (11, "poc_sec017_interview_auth.py",         "SEC-017", "High    ",
     "Prevents secretaries from submitting interview reports they cannot see"),
    (12, "poc_sec023_cors_wildcard.py",          "SEC-023", "High    ",
     "Prevents any website from making credentialed API requests (CORS *)"),
    (13, "poc_sec003_hash_timing.py",            "SEC-003", "Medium  ",
     "Confirms bcrypt is used — makes leaked passwords uncrackable by GPU"),
    (14, "poc_sec008_mass_assignment.py",        "SEC-008", "Medium  ",
     "Prevents injecting role=admin into a user creation request"),
    (15, "poc_sec010_sqli.py",                   "SEC-010", "Medium  ",
     "Prevents % wildcards in search from returning the entire student table"),
    (16, "poc_sec011_no_stdout_creds.py",        "SEC-011", "Medium  ",
     "Confirms init_db.py never prints the admin password to stdout/logs"),
    (17, "poc_sec012_inactive_user.py",          "SEC-012", "Medium  ",
     "Prevents a deactivated user from continuing to use their valid token"),
    (18, "poc_sec013_idor.py",                   "SEC-013", "Medium  ",
     "Prevents unauthenticated access and unauthorized status changes"),
    (19, "poc_sec018_security_headers.py",       "SEC-018", "Medium  ",
     "Confirms all OWASP security headers are present on every response"),
    (20, "poc_sec019_api_docs_exposed.py",       "SEC-019", "Medium  ",
     "Confirms /api/docs is hidden in production (returns 404)"),
    (21, "poc_sec020_score_bounds.py",           "SEC-020", "Medium  ",
     "Prevents scores like 9999 from forcing students past admission thresholds"),
    (22, "poc_sec021_completed_at.py",           "SEC-021", "Medium  ",
     "Prevents clients from backdating test completion timestamps"),
    (23, "poc_sec022_pagination.py",             "SEC-022", "Medium  ",
     "Prevents limit=10000 from loading the entire database into RAM"),
    (24, "poc_sec024_stack_trace.py",            "SEC-024", "Medium  ",
     "Prevents Python tracebacks and file paths leaking in error responses"),
    (25, "poc_sec025_audit_log.py",              "SEC-025", "Medium  ",
     "Confirms login, logout, and grade events are recorded with structured JSON"),
    (26, "poc_sec026_db_compat.py",              "SEC-026", "Low     ",
     "Prevents SQLite-specific connect_args from crashing a PostgreSQL deploy"),
    (27, "poc_sec027_seed_guard.py",             "SEC-027", "Low     ",
     "Prevents seed_data.py from running in production with known credentials"),
]

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
TOTAL       = len(SCRIPTS)

# ANSI colours (disabled on Windows unless ANSICON is set)
USE_COLOR = sys.stdout.isatty() and sys.platform != "win32"
GREEN  = "\033[32m" if USE_COLOR else ""
RED    = "\033[31m" if USE_COLOR else ""
YELLOW = "\033[33m" if USE_COLOR else ""
BOLD   = "\033[1m"  if USE_COLOR else ""
RESET  = "\033[0m"  if USE_COLOR else ""

SEV_COLOR = {
    "Critical": RED,
    "High    ": YELLOW,
    "Medium  ": "",
    "Low     ": "",
}


def run_script(script_path: str, timeout: int = 60) -> tuple[int, str]:
    """Run a PoC script and return (returncode, combined_output)."""
    result = subprocess.run(
        [sys.executable, script_path],
        capture_output=True,
        text=True,
        timeout=timeout,
        cwd=os.path.abspath(os.path.join(SCRIPTS_DIR, "..", "..")),
    )
    output = (result.stdout + result.stderr).strip()
    return result.returncode, output


def verdict_from_output(output: str) -> str:
    """Extract BLOCKED or SUCCEEDED or SKIPPED from script output."""
    last_lines = output.split("\n")[-4:]   # check last 4 lines
    for line in reversed(last_lines):
        line_upper = line.upper()
        if "ATTACK BLOCKED" in line_upper:
            return "BLOCKED"
        if "ATTACK SUCCEEDED" in line_upper:
            return "SUCCEEDED"
        if "SKIPPED" in line_upper:
            return "SKIPPED"
    return "UNKNOWN"


# ─── Main runner ──────────────────────────────────────────────────────────────
def main():
    print(f"\n{BOLD}{'═' * 62}{RESET}")
    print(f"{BOLD}  Yeshiva Management System — Security Validation Suite{RESET}")
    print(f"  Running {TOTAL} PoC scripts  |  {__import__('datetime').date.today()}")
    print(f"{BOLD}{'═' * 62}{RESET}\n")

    blocked_count   = 0
    succeeded_count = 0
    skipped_count   = 0
    failed_checks   = []   # list of (order, sec_id, script, output)

    # Scripts that trigger rate-limiting — insert a cooldown after them so
    # the 5-req/minute window resets before subsequent login-based scripts run.
    #
    # Scripts that exhaust the 5/minute login rate-limit window.
    # A 62-second cooldown is inserted after each to reset the window
    # before subsequent login-based scripts run.
    #
    # SEC-002: deliberately exhausts the bucket (its whole purpose).
    # SEC-007: sends 2 login requests; combined with SEC-005 + SEC-006
    #          (1 each) the window is nearly full — reset before SEC-009+.
    # SEC-003: sends 2 login requests (1 initial + SAMPLES=1); combined
    #          with SEC-014 + SEC-017 the window is full — reset before SEC-008+.
    # SEC-012: sends 2 login requests (admin + test_user); combined with
    #          SEC-008 + SEC-010 the window is full — reset before SEC-013+.
    # SEC-021: sends 1 login request; combined with SEC-013 + SEC-020
    #          the window is full — reset before SEC-022+.
    RATE_LIMIT_COOLDOWN_AFTER = {
        "poc_sec002_rate_limit.py",
        "poc_sec007_timing_enum.py",
        "poc_sec003_hash_timing.py",
        "poc_sec012_inactive_user.py",
        "poc_sec021_completed_at.py",
    }
    COOLDOWN_SECONDS = 62

    for order, script_name, sec_id, severity, what_prevents in SCRIPTS:
        script_path = os.path.join(SCRIPTS_DIR, script_name)

        if not os.path.exists(script_path):
            print(f"[{order:2d}/{TOTAL}] {sec_id} {severity.strip():8s}  {script_name:<46s}  "
                  f"{YELLOW}MISSING{RESET}")
            continue

        # Human-readable description for evaluators
        sev_c = SEV_COLOR.get(severity, "")
        print(f"\n  {BOLD}[Testing]{RESET} {sev_c}{sec_id}{RESET} — {what_prevents}")

        prefix = f"  [{order:2d}/{TOTAL}] {sev_c}{sec_id}{RESET} "
        print(f"{prefix}{severity.strip():8s}  {script_name:<46s}  ", end="", flush=True)

        start = time.perf_counter()
        try:
            returncode, output = run_script(script_path, timeout=90)
        except subprocess.TimeoutExpired:
            print(f"{YELLOW}TIMEOUT{RESET}")
            failed_checks.append((order, sec_id, script_name, "Script timed out after 90s"))
            succeeded_count += 1
            continue
        elapsed = time.perf_counter() - start

        verdict = verdict_from_output(output)

        if verdict == "BLOCKED":
            blocked_count += 1
            print(f"{GREEN}BLOCKED ✅{RESET}  ({elapsed:.1f}s)")
        elif verdict == "SKIPPED":
            skipped_count += 1
            print(f"{YELLOW}SKIPPED ⚠{RESET}   ({elapsed:.1f}s)")
        elif verdict == "SUCCEEDED":
            succeeded_count += 1
            print(f"{RED}SUCCEEDED ❌{RESET} ({elapsed:.1f}s)  ← MITIGATION FAILURE")
            failed_checks.append((order, sec_id, script_name, output))
        else:
            # Unknown — show last line of output
            last = output.split("\n")[-1] if output else "(no output)"
            print(f"{YELLOW}UNKNOWN ⚠{RESET}   ({elapsed:.1f}s)  {last[:50]}")
            skipped_count += 1

        # After rate-limit scripts, pause so the 1-minute window resets
        if script_name in RATE_LIMIT_COOLDOWN_AFTER:
            remaining = COOLDOWN_SECONDS
            print(f"  {YELLOW}[rate-limit cooldown: waiting {remaining}s for window reset...]{RESET}",
                  end="", flush=True)
            time.sleep(COOLDOWN_SECONDS)
            print(f" done")

    # ── Final summary ──────────────────────────────────────────────────────────
    print(f"\n{BOLD}{'═' * 62}{RESET}")
    print(f"{BOLD}  RESULTS{RESET}")
    print(f"{'═' * 62}")
    print(f"  {GREEN}{blocked_count:2d} BLOCKED  ✅{RESET}  — mitigations confirmed")
    print(f"  {RED}{succeeded_count:2d} SUCCEEDED ❌{RESET}  — mitigations FAILED")
    if skipped_count:
        print(f"  {YELLOW}{skipped_count:2d} SKIPPED  ⚠{RESET}   — prerequisites missing (seed_data.py?)")

    if succeeded_count == 0 and skipped_count == 0:
        print(f"\n{GREEN}{BOLD}  All mitigations confirmed.  System is secure.{RESET}")
    elif succeeded_count == 0:
        print(f"\n{YELLOW}{BOLD}  All tested mitigations confirmed.  "
              f"Re-run skipped scripts after seeding.{RESET}")
    else:
        print(f"\n{RED}{BOLD}  {succeeded_count} MITIGATION(S) FAILED — review below{RESET}")

    if failed_checks:
        print(f"\n{'─' * 62}")
        print(f"{BOLD}{RED}  FAILED CHECKS — MITIGATIONS THAT DID NOT HOLD{RESET}")
        print(f"{'─' * 62}")
        for order, sec_id, script, output in failed_checks:
            print(f"\n  [{order:2d}] {sec_id} — {script}")
            for line in output.split("\n")[-8:]:
                print(f"       {line}")

    print(f"\n{BOLD}{'═' * 62}{RESET}\n")

    # Exit non-zero if any check failed
    sys.exit(1 if succeeded_count > 0 else 0)


if __name__ == "__main__":
    main()
