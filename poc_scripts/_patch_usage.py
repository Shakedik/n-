#!/usr/bin/env python3
"""
_patch_usage.py -- Insert a printed USAGE banner into each PoC script.
Run once from the repo root: python docs/poc_scripts/_patch_usage.py
"""
import os
import re
import textwrap

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))

# ─── Per-script metadata ──────────────────────────────────────────────────────
# Keys: filename, sec_id, title, tests, attacker_can, how_to_run, expected
METADATA = [
    {
        "file": "poc_sec001_forged_jwt.py",
        "sec_id": "SEC-001",
        "title": "Hardcoded JWT Secret Key",
        "tests": (
            "Forges a valid JWT access token using the original hardcoded "
            "secret 'your-secret-key-here' and attempts to access /auth/me."
        ),
        "attacker_can": [
            "Impersonate any user, including admin, without a password",
            "Issue unlimited tokens that bypass all authentication",
            "Persist access forever — no expiry matters once the key is known",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Run: python docs/poc_scripts/poc_sec001_forged_jwt.py",
        ],
        "expected": "ATTACK BLOCKED",
    },
    {
        "file": "poc_sec002_rate_limit.py",
        "sec_id": "SEC-002",
        "title": "No Rate Limiting on Login",
        "tests": (
            "Sends 11 rapid login attempts from the same IP and checks that HTTP 429 is returned starting at the 6th request."
        ),
        "attacker_can": [
            "Brute-force ~600 password guesses per minute despite bcrypt",
            "Run credential-stuffing attacks from a single IP undetected",
            "Enumerate valid usernames at high speed via response timing",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Run: python docs/poc_scripts/poc_sec002_rate_limit.py",
        ],
        "expected": "ATTACK BLOCKED (HTTP 429 at attempt 6)",
    },
    {
        "file": "poc_sec003_hash_timing.py",
        "sec_id": "SEC-003",
        "title": "Weak Password Hashing (sha256_crypt)",
        "tests": (
            "Measures average login response time. bcrypt takes ~100ms; sha256_crypt takes <1ms, making GPU cracking trivial."
        ),
        "attacker_can": [
            "Crack a leaked password DB at billions of guesses/second (GPU)",
            "Recover ALL user passwords within hours of a database breach",
            "Re-use cracked passwords across other services (credential stuffing)",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Run: python docs/poc_scripts/poc_sec003_hash_timing.py",
            "Note: needs working admin credentials (Admin123! or your password)",
        ],
        "expected": "ATTACK BLOCKED (avg >= 80ms confirms bcrypt)",
    },
    {
        "file": "poc_sec004_default_creds.py",
        "sec_id": "SEC-004",
        "title": "Default Admin Credentials in Init Script",
        "tests": (
            "Tries the hardcoded default password 'Admin123!' that was printed to stdout in the original init_db.py."
        ),
        "attacker_can": [
            "Gain full admin access with a publicly known password",
            "Access the password from any system that captures stdout/logs",
            "Exploit CI pipeline logs, Docker logs, or log aggregators",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Run: python docs/poc_scripts/poc_sec004_default_creds.py",
            "Note: BLOCKED only if admin password was changed from 'Admin123!'",
        ],
        "expected": "ATTACK BLOCKED (HTTP 401 if password was changed)",
    },
    {
        "file": "poc_sec005_logout_revocation.py",
        "sec_id": "SEC-005",
        "title": "Stateless Logout — Tokens Valid After Logout",
        "tests": (
            "Logs in, calls /auth/logout, then reuses the same access token. After the fix the JTI is blacklisted and the token is rejected."
        ),
        "attacker_can": [
            "Retain full API access for up to 30 minutes after the victim logs out",
            "Continue acting as the user even after password change",
            "Exploit stolen tokens from logs/cache with no server-side invalidation",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Run: python docs/poc_scripts/poc_sec005_logout_revocation.py",
            "Note: needs working admin credentials",
        ],
        "expected": "ATTACK BLOCKED (HTTP 401 after logout)",
    },
    {
        "file": "poc_sec006_refresh_rotation.py",
        "sec_id": "SEC-006",
        "title": "Refresh Token Not Rotated (Single-Use Enforcement)",
        "tests": (
            "Uses a refresh token once, then replays the exact same token. After the fix the consumed JTI is blacklisted; replay returns 401."
        ),
        "attacker_can": [
            "Reuse a stolen refresh token indefinitely to generate new access tokens",
            "Maintain persistent access even after the victim re-authenticates",
            "Intercept the token once (from a log or network sniff) and own the account",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Run: python docs/poc_scripts/poc_sec006_refresh_rotation.py",
        ],
        "expected": "ATTACK BLOCKED (HTTP 401 on replay)",
    },
    {
        "file": "poc_sec007_timing_enum.py",
        "sec_id": "SEC-007",
        "title": "Username Enumeration via Timing Side-Channel",
        "tests": (
            "Measures response time for existing vs. non-existing usernames. A >50ms gap reveals whether a username is valid."
        ),
        "attacker_can": [
            "Enumerate valid usernames silently using only timing measurements",
            "Build a target list for spear-phishing or brute-force campaigns",
            "Confirm whether a specific employee username exists in the system",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Run: python docs/poc_scripts/poc_sec007_timing_enum.py",
            "Note: runs 5 samples per username — takes ~20 seconds",
        ],
        "expected": "ATTACK BLOCKED (< 50ms timing gap)",
    },
    {
        "file": "poc_sec008_mass_assignment.py",
        "sec_id": "SEC-008",
        "title": "Mass Assignment on User Creation",
        "tests": (
            "Creates a user with 'role: admin' in the JSON body to check whether the schema accepts and stores the injected role."
        ),
        "attacker_can": [
            "Create admin-level accounts without any authorization check",
            "Activate disabled accounts by injecting is_active=true",
            "Bypass the intended role-assignment workflow entirely",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Run: python docs/poc_scripts/poc_sec008_mass_assignment.py",
            "Note: test user is deleted automatically at the end",
        ],
        "expected": "ATTACK BLOCKED (role assigned as 'secretary', not 'admin')",
    },
    {
        "file": "poc_sec009_bcrypt_dos.py",
        "sec_id": "SEC-009",
        "title": "No Input Length Bounds (bcrypt DoS)",
        "tests": (
            "Sends a 100KB password to /auth/login. Without a length cap, bcrypt spends several seconds processing it — a DoS vector."
        ),
        "attacker_can": [
            "Tie up a server worker for 3-4 seconds with a single HTTP request",
            "Exhaust all worker threads with ~10 concurrent oversized requests",
            "Cause a complete service outage with no authentication required",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Run: python docs/poc_scripts/poc_sec009_bcrypt_dos.py",
        ],
        "expected": "ATTACK BLOCKED (HTTP 422, < 50ms — schema rejects before bcrypt)",
    },
    {
        "file": "poc_sec010_sqli.py",
        "sec_id": "SEC-010",
        "title": "SQL Injection via ILIKE Wildcard Abuse",
        "tests": (
            "Sends SQL injection and wildcard payloads via the student search endpoint and checks whether the full table is returned."
        ),
        "attacker_can": [
            "Exfiltrate the entire students table with a single request",
            "Use UNION-based injection to read other tables (e.g., users, password hashes)",
            "Cause data corruption or deletion with destructive SQL statements",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Seed data: cd backend && python seed_data.py",
            "Run: python docs/poc_scripts/poc_sec010_sqli.py",
        ],
        "expected": "ATTACK BLOCKED (0 or normal-count rows for all payloads)",
    },
    {
        "file": "poc_sec011_no_stdout_creds.py",
        "sec_id": "SEC-011",
        "title": "Plaintext Credentials Printed to stdout",
        "tests": (
            "Runs init_db.py with a test password and checks whether the password appears anywhere in stdout or stderr output."
        ),
        "attacker_can": [
            "Read admin password from Docker logs, CI/CD logs, or log aggregators",
            "Find credentials in any system that captures process output",
            "Exploit the leak months later from archived log storage",
        ],
        "how_to_run": [
            "Run: python docs/poc_scripts/poc_sec011_no_stdout_creds.py",
            "Note: no server needed — tests init_db.py in isolation",
        ],
        "expected": "ATTACK BLOCKED (no credentials in stdout/stderr)",
    },
    {
        "file": "poc_sec012_inactive_user.py",
        "sec_id": "SEC-012",
        "title": "No is_active Check on Protected Routes",
        "tests": (
            "Creates a user, logs in, deactivates the account, then verifies the still-valid token is rejected by get_current_user()."
        ),
        "attacker_can": [
            "Retain API access even after an admin deactivates the account",
            "Continue operating for up to 30 minutes after account suspension",
            "Bypass emergency account lockout procedures",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Run: python docs/poc_scripts/poc_sec012_inactive_user.py",
            "Note: creates and deletes a test user automatically",
        ],
        "expected": "ATTACK BLOCKED (HTTP 401 after account deactivation)",
    },
    {
        "file": "poc_sec013_idor.py",
        "sec_id": "SEC-013",
        "title": "Insecure Direct Object Reference on Student Records",
        "tests": (
            "Verifies unauthenticated access is rejected and that secretaries cannot change student status (requires admin/manager permission)."
        ),
        "attacker_can": [
            "Access student records without authentication by guessing numeric IDs",
            "Modify any student's admission status regardless of assigned role",
            "Bypass role boundaries to approve candidates outside their authority",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Seed data: cd backend && python seed_data.py",
            "Run: python docs/poc_scripts/poc_sec013_idor.py",
        ],
        "expected": "ATTACK BLOCKED (401 for unauth, 403 for secretary status change)",
    },
    {
        "file": "poc_sec014_xss_photo_url.py",
        "sec_id": "SEC-014",
        "title": "Stored XSS / SSRF via photo_url Field",
        "tests": (
            "Attempts to store javascript:, data:, vbscript:, and private-IP URLs in the photo_url field via PATCH /users/me."
        ),
        "attacker_can": [
            "Execute JavaScript in any admin's browser when they view the profile",
            "Steal session cookies, exfiltrate data, or hijack the admin session",
            "Reach internal network services (AWS metadata, internal APIs) via SSRF",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Run: python docs/poc_scripts/poc_sec014_xss_photo_url.py",
        ],
        "expected": "ATTACK BLOCKED (HTTP 422 for all malicious URLs)",
    },
    {
        "file": "poc_sec015_role_escalation.py",
        "sec_id": "SEC-015",
        "title": "Role Escalation via PUT /users/{id}",
        "tests": (
            "A secretary-role user sends PUT /users/{id} with 'role: admin' in the body and checks whether the role is updated."
        ),
        "attacker_can": [
            "Promote themselves to admin with a single API call",
            "Gain access to all admin functions: manage users, view all data",
            "Create backdoor admin accounts that persist after the original exploit",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Seed data: cd backend && python seed_data.py",
            "Run: python docs/poc_scripts/poc_sec015_role_escalation.py",
        ],
        "expected": "ATTACK BLOCKED (HTTP 422 — role field not in UserUpdate schema)",
    },
    {
        "file": "poc_sec016_student_status_bypass.py",
        "sec_id": "SEC-016",
        "title": "Admission Workflow Bypass via status Field",
        "tests": (
            "Sends PUT /students/{id} with 'status: approved' to skip the entire testing and interview admission workflow."
        ),
        "attacker_can": [
            "Approve any candidate instantly without testing or interviews",
            "Set any student to 'approved' regardless of their actual scores",
            "Corrupt the integrity of the entire admission process",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Seed data: cd backend && python seed_data.py",
            "Run: python docs/poc_scripts/poc_sec016_student_status_bypass.py",
        ],
        "expected": "ATTACK BLOCKED (HTTP 422 — status field not in StudentUpdate)",
    },
    {
        "file": "poc_sec017_interview_auth.py",
        "sec_id": "SEC-017",
        "title": "Unauthorized Interview Report Submission",
        "tests": (
            "A secretary-role user attempts to PUT /interviews/1/report. Only admin, manager, and assigned interviewers may submit."
        ),
        "attacker_can": [
            "Submit fake interview reports for any candidate",
            "Approve or reject candidates without conducting an interview",
            "Forge a recommendation under another interviewer's identity",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Seed data: cd backend && python seed_data.py",
            "Run: python docs/poc_scripts/poc_sec017_interview_auth.py",
        ],
        "expected": "ATTACK BLOCKED (HTTP 403 — secretary not in allowed roles)",
    },
    {
        "file": "poc_sec018_security_headers.py",
        "sec_id": "SEC-018",
        "title": "Missing Security Headers",
        "tests": (
            "Fetches /api/health and checks for all OWASP-required headers. Also verifies the deprecated X-XSS-Protection is absent."
        ),
        "attacker_can": [
            "Execute XSS payloads without restriction (no Content-Security-Policy)",
            "Embed the app in an iframe for clickjacking attacks (no X-Frame-Options)",
            "Cause browser DoS via X-XSS-Protection: 1; mode=block on old browsers",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Run: python docs/poc_scripts/poc_sec018_security_headers.py",
        ],
        "expected": "ATTACK BLOCKED (all 5 headers present, X-XSS-Protection absent)",
    },
    {
        "file": "poc_sec019_api_docs_exposed.py",
        "sec_id": "SEC-019",
        "title": "API Documentation Exposed in Production",
        "tests": (
            "Checks whether /api/docs, /api/redoc, and /api/openapi.json return HTTP 200 when APP_ENV=production."
        ),
        "attacker_can": [
            "Browse a full interactive API explorer without authentication",
            "Discover all endpoints, parameters, and expected payloads instantly",
            "Use Swagger UI to craft and send attack requests via the browser",
        ],
        "how_to_run": [
            "Start server with production mode: APP_ENV=production uvicorn ...",
            "Run: APP_ENV=production python docs/poc_scripts/poc_sec019_api_docs_exposed.py",
            "Note: in development mode, /api/docs being open is expected",
        ],
        "expected": "ATTACK BLOCKED (HTTP 404 for all doc endpoints in production)",
    },
    {
        "file": "poc_sec020_score_bounds.py",
        "sec_id": "SEC-020",
        "title": "Score Fields Accept Out-of-Range Values",
        "tests": (
            "Submits scores of 9999, -1, and 101 to PUT /tests/{id}/grades and verifies all are rejected by BoundedScore validation."
        ),
        "attacker_can": [
            "Inflate scores to 9999 to force any student past admission thresholds",
            "Set negative scores to deliberately fail a candidate",
            "Corrupt threshold comparisons leading to unpredictable status transitions",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Seed data: cd backend && python seed_data.py",
            "Run: python docs/poc_scripts/poc_sec020_score_bounds.py",
        ],
        "expected": "ATTACK BLOCKED (HTTP 422 for all out-of-range scores)",
    },
    {
        "file": "poc_sec021_completed_at.py",
        "sec_id": "SEC-021",
        "title": "Client-Controlled completed_at Timestamp",
        "tests": (
            "Sends '2020-01-01T00:00:00Z' as completed_at in a grade entry request and checks whether it is accepted or rejected."
        ),
        "attacker_can": [
            "Backdate test records to any date, forging historical audit trails",
            "Make recently-entered grades appear to have occurred months ago",
            "Bypass time-based business rules or compliance date checks",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Seed data: cd backend && python seed_data.py",
            "Run: python docs/poc_scripts/poc_sec021_completed_at.py",
        ],
        "expected": "ATTACK BLOCKED (HTTP 422 — completed_at not in StudentTestUpdate)",
    },
    {
        "file": "poc_sec022_pagination.py",
        "sec_id": "SEC-022",
        "title": "Unbounded List Endpoints — Memory DoS",
        "tests": (
            "Requests limit=10000 and limit=201 on list endpoints and checks that the server enforces a hard cap of 200 rows."
        ),
        "attacker_can": [
            "Force the server to load and serialize the entire database into RAM",
            "Cause Out-of-Memory crashes on servers with limited memory",
            "Create a denial-of-service condition with a single unauthenticated request",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Run: python docs/poc_scripts/poc_sec022_pagination.py",
        ],
        "expected": "ATTACK BLOCKED (HTTP 422 for limit > 200)",
    },
    {
        "file": "poc_sec023_cors_wildcard.py",
        "sec_id": "SEC-023",
        "title": "CORS Wildcard (*) Allows Any Origin",
        "tests": (
            "Sends an OPTIONS preflight with Origin: https://evil-attacker.com and checks if the server reflects or wildcards the origin."
        ),
        "attacker_can": [
            "Host a malicious website that reads API responses via the victim's browser",
            "Steal authentication tokens or PII using cross-origin JavaScript",
            "Perform CSRF-like attacks with full read access to JSON responses",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Run: python docs/poc_scripts/poc_sec023_cors_wildcard.py",
        ],
        "expected": "ATTACK BLOCKED (evil origin not in Access-Control-Allow-Origin)",
    },
    {
        "file": "poc_sec024_stack_trace.py",
        "sec_id": "SEC-024",
        "title": "Error Responses Leak Python Stack Traces",
        "tests": (
            "Sends malformed input to trigger internal errors and checks whether Traceback or file paths appear in the response body."
        ),
        "attacker_can": [
            "Map internal file paths, module names, and library versions",
            "Identify ORM query structures to craft targeted SQL injection",
            "Find function signatures and variable names to guide exploit development",
        ],
        "how_to_run": [
            "Start server: cd backend && uvicorn app.main:app --reload",
            "Run: python docs/poc_scripts/poc_sec024_stack_trace.py",
        ],
        "expected": "ATTACK BLOCKED (generic error, no Traceback in response)",
    },
    {
        "file": "poc_sec025_audit_log.py",
        "sec_id": "SEC-025",
        "title": "No Audit Logging for Sensitive Operations",
        "tests": (
            "Calls log_event() directly for multiple AuditEvent types and verifies structured JSON entries are emitted to the logger."
        ),
        "attacker_can": [
            "Perform malicious actions (logins, data changes) with no audit trail",
            "Prevent incident investigation after a breach — no forensic evidence",
            "Violate GDPR/compliance requirements for access logging",
        ],
        "how_to_run": [
            "Run: python docs/poc_scripts/poc_sec025_audit_log.py",
            "Note: no server needed — imports audit_log module directly",
        ],
        "expected": "ATTACK BLOCKED (structured JSON events emitted for all types)",
    },
    {
        "file": "poc_sec026_db_compat.py",
        "sec_id": "SEC-026",
        "title": "SQLite connect_args Crash on PostgreSQL",
        "tests": (
            "Reloads create_app_engine() with SQLite and PostgreSQL env configs and verifies the production guard raises ValueError for SQLite."
        ),
        "attacker_can": [
            "Trigger an unrecoverable startup crash when deploying to production",
            "Cause data loss if SQLite is accidentally used in a multi-worker setup",
            "Bypass SSL enforcement on the database connection",
        ],
        "how_to_run": [
            "Run: python docs/poc_scripts/poc_sec026_db_compat.py",
            "Note: no server needed — imports db_compat module directly",
        ],
        "expected": "ATTACK BLOCKED (ValueError for SQLite in production)",
    },
    {
        "file": "poc_sec027_seed_guard.py",
        "sec_id": "SEC-027",
        "title": "seed_data.py Runnable in Production",
        "tests": (
            "Runs seed_data.py with APP_ENV=production and verifies it exits non-zero before touching the database."
        ),
        "attacker_can": [
            "Populate the live database with 30+ fake students and known credentials",
            "Log in as Secretary123!, Interviewer123! after seed runs in production",
            "Corrupt production data with test records that cannot be easily removed",
        ],
        "how_to_run": [
            "Run: python docs/poc_scripts/poc_sec027_seed_guard.py",
            "Note: no server needed — runs seed_data.py as a subprocess",
        ],
        "expected": "ATTACK BLOCKED (AssertionError, exit code 1)",
    },
]


# ─── Box renderer ─────────────────────────────────────────────────────────────
BOX_WIDTH = 58   # inner width (between ║ and ║)

def make_banner(meta: dict) -> str:
    """Return a multi-line print(...) statement for the usage banner."""
    sec_id = meta["sec_id"]
    title  = meta["title"]
    tests  = meta["tests"]
    attacker_can = meta["attacker_can"]
    how_to_run   = meta["how_to_run"]
    expected     = meta["expected"]

    INNER = BOX_WIDTH   # characters between the two ║

    def row(text=""):
        """Return one or more box rows, word-wrapped at INNER chars."""
        if not text:
            return f"║{'':>{INNER}}║"
        # Word-wrap the text at (INNER - 2) to leave a 2-space left margin
        wrap_width = INNER - 2
        wrapped_lines = textwrap.wrap(text, wrap_width) or [""]
        result = []
        for i, wl in enumerate(wrapped_lines):
            # First segment: 2-space left margin; continuation: 4-space indent
            margin = "  " if i == 0 else "    "
            padded = f"{margin}{wl}"
            result.append(f"║{padded:<{INNER}}║")
        return "\n".join(result)

    def section_header(text):
        label = f"  ◆ {text}"
        return f"║{label:<{INNER}}║"

    lines = []
    lines.append(f"╔{'═'*INNER}╗")
    lines.append(row(f"{sec_id} — {title}"))
    lines.append(row())
    lines.append(section_header("WHAT THIS TESTS"))
    for part in tests.split("\n"):
        clean = part.strip()
        if clean:
            lines.append(row(clean))
    lines.append(row())
    lines.append(section_header("WHAT AN ATTACKER CAN DO WITHOUT THIS FIX"))
    for point in attacker_can:
        wrapped = textwrap.wrap(point, INNER - 6)
        for i, w in enumerate(wrapped):
            prefix = "  • " if i == 0 else "    "
            lines.append(f"║{prefix + w:<{INNER}}║")
    lines.append(row())
    lines.append(section_header("HOW TO RUN"))
    for i, step in enumerate(how_to_run, 1):
        wrapped = textwrap.wrap(step, INNER - 7)
        for j, w in enumerate(wrapped):
            prefix = f"  {i}. " if j == 0 else "     "
            lines.append(f"║{prefix + w:<{INNER}}║")
    lines.append(row())
    lines.append(section_header("EXPECTED RESULT"))
    lines.append(row(f"  {expected}"))
    lines.append(f"╚{'═'*INNER}╝")

    # Build the print statement
    inner = "\\n".join(lines)
    block = 'print("""\n'
    for line in lines:
        block += line + "\n"
    block += '""")\n'
    return block


# ─── Patcher ──────────────────────────────────────────────────────────────────
def patch_file(meta: dict):
    filepath = os.path.join(SCRIPTS_DIR, meta["file"])
    if not os.path.exists(filepath):
        print(f"  SKIP (not found): {meta['file']}")
        return

    with open(filepath) as f:
        content = f.read()

    # Don't patch twice
    if 'print("""' in content and "WHAT THIS TESTS" in content:
        print(f"  SKIP (already patched): {meta['file']}")
        return

    banner = make_banner(meta)

    # Insert after the module docstring (the triple-quoted block at the top)
    # Strategy: find the end of the module docstring, then insert after it.
    # The docstring starts after the shebang + header comment block.
    # Pattern: find the closing triple-quote of the module docstring.
    docstring_end = re.search(r'^"""', content, re.MULTILINE)
    # Find the SECOND occurrence of """ (closing quote of module docstring)
    first = content.find('"""')
    second = content.find('"""', first + 3)
    if second == -1:
        # No docstring — insert before the first import
        insert_pos = content.find("\ntry:\n")
        if insert_pos == -1:
            insert_pos = content.find("\nimport ")
        if insert_pos == -1:
            insert_pos = len(content)
        new_content = content[:insert_pos] + "\n\n" + banner + content[insert_pos:]
    else:
        insert_pos = second + 3   # right after closing """
        # Skip the immediately following newline
        if content[insert_pos:insert_pos+1] == "\n":
            insert_pos += 1
        new_content = content[:insert_pos] + "\n\n" + banner + "\n" + content[insert_pos:]

    with open(filepath, "w") as f:
        f.write(new_content)

    print(f"  PATCHED: {meta['file']}")


if __name__ == "__main__":
    print(f"Patching {len(METADATA)} PoC scripts in {SCRIPTS_DIR}/\n")
    for meta in METADATA:
        patch_file(meta)
    print("\nDone.")
