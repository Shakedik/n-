#!/usr/bin/env python3
"""
generate_guides.py — Create one attack-guide PDF per SEC-XXX PoC script.

Usage:
    python docs/poc_scripts/guides/generate_guides.py

Output:
    docs/poc_scripts/guides/SEC-001_attack_guide.pdf  …  SEC-027_attack_guide.pdf
"""
import os, sys
from datetime import date

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_LEFT, TA_CENTER
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        HRFlowable, KeepTogether,
    )
    from reportlab.platypus.flowables import Flowable
except ImportError:
    sys.exit("pip install reportlab")

# ─── Paths ────────────────────────────────────────────────────────────────────
OUT_DIR = os.path.dirname(os.path.abspath(__file__))

# ─── Colours ──────────────────────────────────────────────────────────────────
NAVY      = colors.HexColor("#1a2744")
WHITE     = colors.white
RED_BG    = colors.HexColor("#ffcccc")
RED_TEXT  = colors.HexColor("#cc0000")
ORG_BG    = colors.HexColor("#ffe4cc")
ORG_TEXT  = colors.HexColor("#cc6600")
YEL_BG    = colors.HexColor("#fffacc")
YEL_TEXT  = colors.HexColor("#999900")
GRN_BG    = colors.HexColor("#e8f5e9")
GRN_TEXT  = colors.HexColor("#1a7a1a")
GRAY_BG   = colors.HexColor("#f5f5f5")
GRAY_LINE = colors.HexColor("#cccccc")
CODE_BG   = colors.HexColor("#1e1e1e")
CODE_FG   = colors.HexColor("#d4d4d4")
DARK_GRAY = colors.HexColor("#444444")
MID_GRAY  = colors.HexColor("#888888")
TERM_BG   = colors.HexColor("#0d1117")

SEV_COLORS = {
    "Critical": (RED_TEXT,  RED_BG),
    "High":     (ORG_TEXT,  ORG_BG),
    "Medium":   (YEL_TEXT,  YEL_BG),
    "Low":      (GRN_TEXT,  GRN_BG),
}

PAGE_W, PAGE_H = A4
MARGIN = 2 * cm
INNER_W = PAGE_W - 2 * MARGIN

# ─── Styles ───────────────────────────────────────────────────────────────────
BASE = getSampleStyleSheet()

def S(name, **kw):
    parent = kw.pop("parent", "Normal")
    return ParagraphStyle(name, parent=BASE[parent], **kw)

BODY   = S("GBody",  fontName="Helvetica",      fontSize=9,  leading=13, spaceAfter=4)
BOLD   = S("GBold",  fontName="Helvetica-Bold",  fontSize=9,  leading=13, spaceAfter=4)
SMALL  = S("GSmall", fontName="Helvetica",       fontSize=7.5,leading=11, spaceAfter=2)
CODE   = S("GCode",  fontName="Courier",         fontSize=7,  leading=9,
           backColor=CODE_BG, textColor=CODE_FG,
           leftIndent=6, rightIndent=6, spaceAfter=0, spaceBefore=0)
H2     = S("GH2",    fontName="Helvetica-Bold",  fontSize=11, leading=15,
           textColor=NAVY, spaceAfter=4, spaceBefore=8)
LABEL  = S("GLabel", fontName="Helvetica-Bold",  fontSize=7.5,leading=10,
           textColor=DARK_GRAY, spaceAfter=2)

def esc(text: str) -> str:
    return (text
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;"))

# ─── Custom flowables ─────────────────────────────────────────────────────────
class NavyBanner(Flowable):
    """Full-width navy banner with title, sec-id and severity badge."""
    HEIGHT = 72

    def __init__(self, sec_id, title, severity, attack_type):
        super().__init__()
        self.sec_id      = sec_id
        self.title       = title
        self.severity    = severity
        self.attack_type = attack_type

    def wrap(self, available_width, available_height):
        self.width = available_width
        return available_width, self.HEIGHT

    def draw(self):
        c = self.canv
        w, h = self.width, self.HEIGHT
        sev_fg, sev_bg = SEV_COLORS.get(self.severity, (DARK_GRAY, GRAY_BG))

        # Background
        c.setFillColor(NAVY)
        c.rect(0, 0, w, h, fill=1, stroke=0)

        # Severity badge (top-right)
        badge_w = 72
        c.setFillColor(sev_bg)
        c.roundRect(w - badge_w - 8, h - 26, badge_w, 18, 4, fill=1, stroke=0)
        c.setFillColor(sev_fg)
        c.setFont("Helvetica-Bold", 8)
        c.drawCentredString(w - badge_w / 2 - 8, h - 21, self.severity.upper())

        # SEC-ID
        c.setFillColor(colors.HexColor("#7fa8d8"))
        c.setFont("Helvetica-Bold", 10)
        c.drawString(12, h - 20, self.sec_id)

        # Title
        c.setFillColor(WHITE)
        c.setFont("Helvetica-Bold", 16)
        # Truncate if too long
        title = self.title
        while c.stringWidth(title, "Helvetica-Bold", 16) > w - 24 - badge_w - 20 and len(title) > 10:
            title = title[:-4] + "..."
        c.drawString(12, h - 40, title)

        # Attack type + date sub-line
        c.setFillColor(colors.HexColor("#aabbcc"))
        c.setFont("Helvetica", 8)
        c.drawString(12, h - 56, f"Attack Type: {self.attack_type}   |   {date.today().strftime('%B %d, %Y')}")

        # Bottom rule
        c.setStrokeColor(colors.HexColor("#2a4a8a"))
        c.setLineWidth(1.5)
        c.line(0, 0, w, 0)


class TerminalBox(Flowable):
    """Dark terminal-style box for command output."""
    PADDING = 8

    def __init__(self, label, lines, label_color=GRN_TEXT, min_height=60):
        super().__init__()
        self.label       = label
        self.lines       = lines   # list of strings
        self.label_color = label_color
        self.min_height  = min_height

    def wrap(self, available_width, available_height):
        self.width = available_width
        fs = 7
        line_h = fs + 3
        h = 22 + len(self.lines) * line_h + self.PADDING * 2
        self.height = max(self.min_height, h)
        return available_width, self.height

    def draw(self):
        c = self.canv
        w, h = self.width, self.height
        p = self.PADDING
        fs = 7

        # Background
        c.setFillColor(TERM_BG)
        c.roundRect(0, 0, w, h, 4, fill=1, stroke=0)

        # Top bar
        c.setFillColor(colors.HexColor("#2a2a2a"))
        c.roundRect(0, h - 20, w, 20, 4, fill=1, stroke=0)
        c.rect(0, h - 20, w, 10, fill=1, stroke=0)

        # Traffic lights
        for i, col in enumerate([colors.HexColor("#ff5f57"),
                                   colors.HexColor("#febc2e"),
                                   colors.HexColor("#28c840")]):
            c.setFillColor(col)
            c.circle(14 + i * 16, h - 10, 4, fill=1, stroke=0)

        # Label (right side of top bar)
        c.setFillColor(self.label_color)
        c.setFont("Helvetica-Bold", 7.5)
        c.drawRightString(w - p, h - 13, self.label)

        # Lines
        c.setFont("Courier", fs)
        y = h - 22 - p
        for line in self.lines:
            if line.startswith("$ "):
                c.setFillColor(colors.HexColor("#4ec9b0"))
                c.drawString(p, y, line)
            elif "ATTACK BLOCKED" in line:
                c.setFillColor(GRN_TEXT)
                c.setFont("Courier-Bold", fs)
                c.drawString(p, y, line)
                c.setFont("Courier", fs)
            elif "ATTACK SUCCEEDED" in line:
                c.setFillColor(RED_TEXT)
                c.setFont("Courier-Bold", fs)
                c.drawString(p, y, line)
                c.setFont("Courier", fs)
            elif line.startswith("HTTP 4") or line.startswith("HTTP 5"):
                c.setFillColor(RED_TEXT)
                c.drawString(p, y, line)
            elif line.startswith("HTTP 2"):
                c.setFillColor(GRN_TEXT)
                c.drawString(p, y, line)
            elif line.startswith("#"):
                c.setFillColor(colors.HexColor("#6a9955"))
                c.drawString(p, y, line)
            else:
                c.setFillColor(CODE_FG)
                c.drawString(p, y, line)
            y -= fs + 3


class SectionHeader(Flowable):
    """Thin colored section divider with uppercase label."""
    HEIGHT = 20

    def __init__(self, number, text, stripe_color=NAVY):
        super().__init__()
        self.number       = number
        self.text         = text
        self.stripe_color = stripe_color

    def wrap(self, available_width, available_height):
        self.width = available_width
        return available_width, self.HEIGHT

    def draw(self):
        c = self.canv
        w = self.width
        c.setFillColor(self.stripe_color)
        c.rect(0, 0, w, self.HEIGHT, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Helvetica-Bold", 8)
        c.drawString(8, 6, f"  {self.number}  {self.text.upper()}")


class InfoRow(Flowable):
    """Two-column info row: label | value."""
    HEIGHT = 16

    def __init__(self, label, value, stripe_color=NAVY):
        super().__init__()
        self.label        = label
        self.value        = value
        self.stripe_color = stripe_color

    def wrap(self, available_width, available_height):
        self.width = available_width
        return available_width, self.HEIGHT

    def draw(self):
        c  = self.canv
        w  = self.width
        lw = 120

        c.setFillColor(colors.HexColor("#e8ecf4"))
        c.rect(0, 0, lw, self.HEIGHT, fill=1, stroke=0)
        c.setFillColor(GRAY_BG)
        c.rect(lw, 0, w - lw, self.HEIGHT, fill=1, stroke=0)

        c.setStrokeColor(GRAY_LINE)
        c.setLineWidth(0.3)
        c.rect(0, 0, w, self.HEIGHT, fill=0, stroke=1)

        c.setFillColor(NAVY)
        c.setFont("Helvetica-Bold", 7.5)
        c.drawString(6, 4, self.label)

        c.setFillColor(colors.black)
        c.setFont("Helvetica", 7.5)
        c.drawString(lw + 6, 4, self.value)


def page_template(canvas, doc):
    """Running header + footer on every page."""
    canvas.saveState()
    page = doc.page

    # Header strip
    canvas.setFillColor(NAVY)
    canvas.rect(MARGIN, PAGE_H - MARGIN - 16, INNER_W, 16, fill=1, stroke=0)
    canvas.setFillColor(WHITE)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(MARGIN + 6, PAGE_H - MARGIN - 11,
                      "Yeshiva Management System — Security Attack Guide")
    canvas.setFont("Helvetica", 7.5)
    canvas.drawRightString(PAGE_W - MARGIN - 6, PAGE_H - MARGIN - 11,
                           f"Confidential  |  {date.today()}")

    # Footer
    canvas.setFillColor(GRAY_LINE)
    canvas.rect(MARGIN, MARGIN - 2, INNER_W, 0.5, fill=1, stroke=0)
    canvas.setFillColor(DARK_GRAY)
    canvas.setFont("Helvetica", 7)
    canvas.drawString(MARGIN, MARGIN - 11,
                      "Confidential — For authorized security testing only")
    canvas.drawRightString(PAGE_W - MARGIN, MARGIN - 11,
                           f"Page {page}")

    canvas.restoreState()


# ─── Guide data ───────────────────────────────────────────────────────────────
GUIDES = [
    {
        "sec_id": "SEC-001",
        "title": "Hardcoded JWT Secret Key",
        "severity": "Critical",
        "attack_type": "Token Forgery",
        "what_you_test": [
            "This test verifies that the JWT signing secret is NOT hardcoded in the source code.",
            "The original vulnerability used SECRET_KEY = os.getenv(\"SECRET_KEY\", \"your-secret-key-here\") "
            "— any attacker who reads the source (public repo, directory traversal) could sign arbitrary tokens.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ pip install requests",
        ],
        "steps": [
            "1. Identify the hardcoded fallback secret in security.py (\"your-secret-key-here\").",
            "2. Craft a minimal HS256 JWT header + payload (sub=1, type=access, exp=now+3600).",
            "3. Sign it using Python hmac with the known hardcoded secret.",
            "4. Send GET /api/auth/me with the forged token as Bearer.",
            "5. If the server returns 200 with admin data → attack succeeded.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec001_forged_jwt.py",
            "",
            "Attempting to forge admin JWT with hardcoded secret...",
            "HTTP 401 Unauthorized",
            "{\"detail\": \"Could not validate credentials\"}",
            "",
            "ATTACK BLOCKED -- forged token rejected (HTTP 401)",
        ],
        "succeeded_lines": [
            "# Without the fix (hardcoded fallback present):",
            "HTTP 200 OK",
            "{\"id\": 1, \"username\": \"admin\", \"role\": \"admin\", ...}",
            "",
            "ATTACK SUCCEEDED -- forged token accepted!",
        ],
        "defense_file":     "app/security_layer/config.py",
        "defense_function": "_require(\"ACCESS_SECRET_KEY\", min_length=32)",
        "defense_desc": (
            "config.py calls _require() for ACCESS_SECRET_KEY and REFRESH_SECRET_KEY at import time. "
            "If either variable is absent or shorter than 32 characters the process exits with sys.exit(1). "
            "No hardcoded fallback exists — the application cannot start without a strong secret."
        ),
    },
    {
        "sec_id": "SEC-002",
        "title": "No Rate Limiting on Login Endpoint",
        "severity": "High",
        "attack_type": "Brute Force / Credential Stuffing",
        "what_you_test": [
            "This test verifies that the /api/auth/login endpoint blocks rapid-fire requests.",
            "Without rate limiting, ~600 password guesses/minute are possible (bcrypt at ~100ms/check). "
            "A stolen password list could compromise accounts within minutes.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ pip install requests",
        ],
        "steps": [
            "1. Send POST /api/auth/login with wrong passwords in a tight loop.",
            "2. Count how many attempts succeed before getting blocked.",
            "3. Attempt 6+ in under 60 seconds should return HTTP 429.",
            "4. Verify the 429 body contains: {\"detail\": \"Rate limit exceeded: 5 per 1 minute\"}.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec002_rate_limit.py",
            "",
            "Attempt  1: HTTP 401",
            "Attempt  2: HTTP 401",
            "Attempt  3: HTTP 401",
            "Attempt  4: HTTP 401",
            "Attempt  5: HTTP 401",
            "Attempt  6: HTTP 429",
            "",
            "ATTACK BLOCKED -- rate limit triggered at attempt 6 (HTTP 429)",
        ],
        "succeeded_lines": [
            "# Without rate limiting:",
            "Attempt  1: HTTP 401",
            "Attempt  2: HTTP 401",
            "...  (unlimited attempts)",
            "Attempt 11: HTTP 401",
            "",
            "ATTACK SUCCEEDED -- no rate limit detected after 11 attempts",
        ],
        "defense_file":     "app/security_layer/rate_limiting.py",
        "defense_function": "@login_limit()  (slowapi 5/minute per IP)",
        "defense_desc": (
            "slowapi is configured with a 5-requests-per-minute sliding window keyed by client IP. "
            "The @login_limit() decorator is applied exclusively to the /api/auth/login route. "
            "On the 6th attempt within 60 seconds the middleware returns HTTP 429 before the view runs."
        ),
    },
    {
        "sec_id": "SEC-003",
        "title": "Plaintext / Weak Password Hashing",
        "severity": "Medium",
        "attack_type": "Offline Hash Cracking",
        "what_you_test": [
            "This test confirms passwords are hashed with bcrypt (slow) not MD5/SHA-1 (fast).",
            "If bcrypt is in use, a login attempt takes ~100ms. MD5 allows >100 million guesses/second "
            "on a GPU — a leaked database would be cracked in minutes.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ pip install requests",
        ],
        "steps": [
            "1. Login once with correct credentials and measure the response time.",
            "2. If response time is ~50–500ms, bcrypt is likely in use.",
            "3. Optionally retrieve the hash from the DB and verify it starts with $2b$ (bcrypt).",
            "4. Hash starting with $2b$ + response time > 50ms → bcrypt confirmed.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec003_hash_timing.py",
            "",
            "Measuring hash timing (1 sample)...",
            "Login response time: 134.2ms",
            "Hash prefix in DB: $2b$12$...",
            "",
            "ATTACK BLOCKED -- bcrypt confirmed (slow hash, >50ms response)",
        ],
        "succeeded_lines": [
            "# If using MD5 or SHA-1:",
            "Login response time: 0.8ms",
            "Hash prefix in DB: 5f4dcc3b5aa765d61d8327de...",
            "",
            "ATTACK SUCCEEDED -- fast hash detected, GPU cracking is trivial",
        ],
        "defense_file":     "app/security.py",
        "defense_function": "pwd_context = CryptContext(schemes=[\"bcrypt\"], deprecated=\"auto\")",
        "defense_desc": (
            "passlib's CryptContext is configured with bcrypt (work factor 12). "
            "All password verification calls use verify_password() which runs bcrypt.checkpw(). "
            "The cost factor means each check requires ~100ms of CPU — GPU cracking is impractical."
        ),
    },
    {
        "sec_id": "SEC-004",
        "title": "Default Admin Credentials Never Rotated",
        "severity": "Critical",
        "attack_type": "Default Credential Login",
        "what_you_test": [
            "Verifies that the default password Admin123! set by init_db.py has been changed.",
            "If the default password still works, any attacker who reads the source code gains "
            "immediate full admin access to the production system.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ pip install requests",
        ],
        "steps": [
            "1. Look up the default password in init_db.py or the repository README.",
            "2. Attempt POST /api/auth/login with username=admin, password=Admin123!.",
            "3. HTTP 200 → default credential still active; HTTP 401 → rotated correctly.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec004_default_creds.py",
            "",
            "Trying default credential: admin / Admin123!",
            "HTTP 401 Unauthorized",
            "{\"detail\": \"Incorrect username or password\"}",
            "",
            "ATTACK BLOCKED -- default password rejected (HTTP 401)",
        ],
        "succeeded_lines": [
            "# If default password was never changed:",
            "HTTP 200 OK",
            "{\"access_token\": \"eyJ...\", \"user\": {\"role\": \"admin\"}}",
            "",
            "ATTACK SUCCEEDED -- logged in with default Admin123! password!",
        ],
        "defense_file":     "backend/yeshiva.db  (runtime DB)",
        "defense_function": "admin password hash updated post-deploy",
        "defense_desc": (
            "The admin account password hash in the database has been replaced with the bcrypt hash "
            "of a strong deployment-specific password. init_db.py no longer produces a working credential. "
            "The fix also removes any console output of the password (see SEC-011)."
        ),
    },
    {
        "sec_id": "SEC-005",
        "title": "Logout Does Not Revoke Token",
        "severity": "High",
        "attack_type": "Session Hijacking / Token Reuse After Logout",
        "what_you_test": [
            "Verifies that a token used after the user logs out is rejected.",
            "Without revocation, a stolen token (from logs, clipboard, browser storage) "
            "keeps working for the full 30-minute TTL after the victim logs out.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ pip install requests",
        ],
        "steps": [
            "1. Login and capture the access token.",
            "2. Call POST /api/auth/logout with the token.",
            "3. Immediately retry GET /api/auth/me with the same token.",
            "4. HTTP 401 → revocation works; HTTP 200 → token still valid.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec005_logout_revocation.py",
            "",
            "[1] Logged in, token obtained",
            "[2] Called /auth/logout",
            "[3] Token reuse attempt: HTTP 401",
            "",
            "ATTACK BLOCKED -- token rejected after logout (HTTP 401)",
        ],
        "succeeded_lines": [
            "# Without revocation:",
            "[3] Token reuse attempt: HTTP 200",
            "{\"username\": \"menahel\", \"role\": \"admin\"}",
            "",
            "ATTACK SUCCEEDED -- token still valid after logout!",
        ],
        "defense_file":     "app/security_layer/token_store.py",
        "defense_function": "revoke_token() / is_token_revoked()",
        "defense_desc": (
            "On logout, the token's JTI (JWT ID) is stored in the revoked_tokens table with its expiry. "
            "get_current_user() calls is_token_revoked(jti) on every request — revoked JTIs return 401. "
            "The revoked_tokens table is pruned of expired entries to keep storage bounded."
        ),
    },
    {
        "sec_id": "SEC-006",
        "title": "Refresh Token Not Rotated on Use",
        "severity": "High",
        "attack_type": "Refresh Token Replay",
        "what_you_test": [
            "Verifies that a refresh token can only be used once.",
            "Without rotation, a stolen refresh token can silently generate new access tokens "
            "forever while the legitimate user's session remains active — undetectable theft.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ pip install requests",
        ],
        "steps": [
            "1. Login and capture the refresh token.",
            "2. Use it once via POST /api/auth/refresh to get a new access token.",
            "3. Attempt to use the same refresh token a second time.",
            "4. HTTP 401 on second use → rotation works; HTTP 200 → replayable.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec006_refresh_rotation.py",
            "",
            "[1] Logged in, refresh token obtained",
            "[2] First refresh: HTTP 200 (new token issued)",
            "[3] Second use of same refresh token: HTTP 401",
            "",
            "ATTACK BLOCKED -- refresh token invalidated after first use (HTTP 401)",
        ],
        "succeeded_lines": [
            "# Without rotation:",
            "[3] Second use of same refresh token: HTTP 200",
            "{\"access_token\": \"eyJ...\"}",
            "",
            "ATTACK SUCCEEDED -- refresh token can be reused indefinitely!",
        ],
        "defense_file":     "app/security_layer/token_store.py",
        "defense_function": "rotate_refresh_token()",
        "defense_desc": (
            "On every /api/auth/refresh call the old refresh token JTI is immediately revoked and "
            "a brand-new refresh token is issued. If the old token is presented again, "
            "is_token_revoked() returns True and the request is rejected with HTTP 401."
        ),
    },
    {
        "sec_id": "SEC-007",
        "title": "Username Enumeration via Timing Side-Channel",
        "severity": "High",
        "attack_type": "Timing-Based Username Enumeration",
        "what_you_test": [
            "Verifies that login response time is indistinguishable between existing and non-existing usernames.",
            "Without a dummy bcrypt call for missing users, an attacker can enumerate valid usernames "
            "by measuring response time: real user ~130ms, non-existent ~0ms.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ pip install requests",
        ],
        "steps": [
            "1. Send a login request for a known-valid username (e.g. 'admin') with a wrong password.",
            "2. Send a login request for a username that does not exist.",
            "3. Compare response times — if gap > 50ms, timing enumeration is possible.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec007_timing_enum.py",
            "",
            "Measuring 1 sample per username (interleaved)...",
            "Existing user  ('admin'):    142.3ms",
            "Non-existent user:           138.7ms",
            "Timing gap: 3.6ms  (threshold: 50ms)",
            "",
            "ATTACK BLOCKED -- timing gap below 50ms threshold",
        ],
        "succeeded_lines": [
            "# Without dummy_verify():",
            "Existing user  ('admin'):    135.1ms",
            "Non-existent user:             1.2ms",
            "Timing gap: 133.9ms",
            "",
            "ATTACK SUCCEEDED -- large timing gap reveals valid usernames!",
        ],
        "defense_file":     "app/security.py",
        "defense_function": "dummy_verify()  called when user not found",
        "defense_desc": (
            "authenticate_user() calls dummy_verify() when the username is not found in the DB. "
            "dummy_verify() runs a full bcrypt.checkpw() against a fixed hash, consuming the same "
            "~130ms as a real verification. The constant-time response makes timing enumeration infeasible."
        ),
    },
    {
        "sec_id": "SEC-008",
        "title": "Mass Assignment — Role Escalation at Creation",
        "severity": "Medium",
        "attack_type": "Privilege Escalation via Mass Assignment",
        "what_you_test": [
            "Verifies that a caller cannot set role=admin in the POST /api/users/ request body.",
            "Without the guard, any authenticated user can create a new admin account by including "
            "\"role\": \"admin\" in the JSON payload — bypassing the least-privilege default.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ pip install requests",
            "Admin credentials required.",
        ],
        "steps": [
            "1. Login as any admin user.",
            "2. POST /api/users/ with {\"username\":\"evil\",\"password\":\"Evil1234!\",\"full_name\":\"Evil\",\"role\":\"admin\"}.",
            "3. Check the role in the response — secretary means the guard worked.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec008_mass_assignment.py",
            "",
            "Attempting to create user with role=admin...",
            "HTTP 201 Created",
            "{\"username\": \"mass_assign_test\", \"role\": \"secretary\"}",
            "",
            "ATTACK BLOCKED -- role forced to secretary despite role=admin in payload",
        ],
        "succeeded_lines": [
            "# Without the strip_role validator:",
            "HTTP 201 Created",
            "{\"username\": \"mass_assign_test\", \"role\": \"admin\"}",
            "",
            "ATTACK SUCCEEDED -- admin role assigned via user creation payload!",
        ],
        "defense_file":     "app/schemas.py",
        "defense_function": "UserCreate.strip_role() field_validator",
        "defense_desc": (
            "A @field_validator(\"role\", mode=\"before\") in UserCreate always returns UserRole.secretary, "
            "discarding any client-supplied value. The role can only be changed afterward by an admin "
            "via PUT /api/users/{id}. New users are always created with least privilege."
        ),
    },
    {
        "sec_id": "SEC-009",
        "title": "bcrypt DoS via Oversized Password",
        "severity": "High",
        "attack_type": "Denial of Service via bcrypt CPU Exhaustion",
        "what_you_test": [
            "Verifies that a 100KB+ password in a login request is rejected before bcrypt runs.",
            "bcrypt CPU cost scales with input length — a 1MB password takes several seconds per check, "
            "allowing a single attacker request to tie up a worker thread and cause DoS.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ pip install requests",
        ],
        "steps": [
            "1. Craft a POST /api/auth/login with password set to 'A' * 100000 (100KB).",
            "2. Send the request and measure the response time.",
            "3. HTTP 422 with fast response (<10ms) → blocked at validation; HTTP 200/401 after long delay → vulnerable.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec009_bcrypt_dos.py",
            "",
            "Sending 100KB password login request...",
            "HTTP 422 Unprocessable Entity  (response in 3ms)",
            "{\"detail\": [{\"type\": \"string_too_long\", ...}]}",
            "",
            "ATTACK BLOCKED -- oversized password rejected by Pydantic before bcrypt (HTTP 422)",
        ],
        "succeeded_lines": [
            "# Without max_length on LoginPassword:",
            "Sending 100KB password login request...",
            "HTTP 401 Unauthorized  (response in 8,400ms)",
            "",
            "ATTACK SUCCEEDED -- server hashed 100KB string, blocking the thread for 8s!",
        ],
        "defense_file":     "app/security_layer/validators.py",
        "defense_function": "LoginPassword = Annotated[str, Field(max_length=72)]",
        "defense_desc": (
            "LoginPassword is a type alias with max_length=72. Pydantic validates the field before "
            "the view function runs — passwords longer than 72 chars return HTTP 422 immediately. "
            "72 is also the bcrypt input maximum, so there is no security benefit to longer passwords."
        ),
    },
    {
        "sec_id": "SEC-010",
        "title": "SQL Wildcard Injection in Student Search",
        "severity": "Medium",
        "attack_type": "Data Exfiltration via SQL Wildcard",
        "what_you_test": [
            "Verifies that a single % character in the search query does not return all student records.",
            "SQLAlchemy's LIKE operator with an unescaped wildcard dumps the entire table — "
            "bypassing intended search scope and potentially leaking thousands of records.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ python backend/seed_data.py",
            "$ pip install requests",
        ],
        "steps": [
            "1. Login and GET /api/students/?search=%",
            "2. Count the results — if all students are returned, wildcards are unescaped.",
            "3. Also try search=% with pagination limits removed (see SEC-022).",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec010_sqli.py",
            "",
            "Searching with '%' wildcard...",
            "Results returned: 0",
            "",
            "ATTACK BLOCKED -- wildcard escaped, no mass data disclosure",
        ],
        "succeeded_lines": [
            "# Without wildcard escaping:",
            "Results returned: 47  (entire student table!)",
            "",
            "ATTACK SUCCEEDED -- % wildcard dumped all student records!",
        ],
        "defense_file":     "app/routers/students.py",
        "defense_function": "escape_like() applied before .like()",
        "defense_desc": (
            "The search term is passed through escape_like() which escapes %, _, and \\ characters "
            "before embedding in a LIKE clause. A bare % search matches only literal percent signs, "
            "not every row. SQLAlchemy parameterized queries prevent injection of SQL syntax."
        ),
    },
    {
        "sec_id": "SEC-011",
        "title": "Admin Password Printed to Stdout During Init",
        "severity": "Medium",
        "attack_type": "Credential Leakage via Logs / Console Output",
        "what_you_test": [
            "Verifies that init_db.py never prints the admin password to stdout or stderr.",
            "Cloud platforms (Heroku, Railway, Render) log all stdout — a printed password "
            "would persist in the log history, visible to anyone with log access.",
        ],
        "prerequisites": [
            "$ cd backend",
            "$ pip install requests",
        ],
        "steps": [
            "1. Run python backend/app/init_db.py and capture all output.",
            "2. Search the output for any password-like strings.",
            "3. Any line containing a password or token → credential leak.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec011_no_stdout_creds.py",
            "",
            "Running init_db.py and scanning output...",
            "Output lines checked: 3",
            "No password strings found in output.",
            "",
            "ATTACK BLOCKED -- no credentials in stdout/stderr",
        ],
        "succeeded_lines": [
            "# If init_db.py printed the password:",
            "Database initialized",
            "Admin password: Admin123!",
            "",
            "ATTACK SUCCEEDED -- password visible in logs!",
        ],
        "defense_file":     "app/init_db.py",
        "defense_function": "removed print(f'Admin password: ...')",
        "defense_desc": (
            "The print statement that echoed the generated admin password was removed. "
            "init_db.py now only outputs a generic success message. "
            "The password is written directly to the DB hash field and never stored in a variable "
            "that flows to any logging call."
        ),
    },
    {
        "sec_id": "SEC-012",
        "title": "Deactivated User Token Remains Valid",
        "severity": "Medium",
        "attack_type": "Authentication Bypass via Deactivated Account",
        "what_you_test": [
            "Verifies that a token for a deactivated user is rejected on the next request.",
            "Without the check, an admin can deactivate an account but the user's current token "
            "remains valid for up to 30 minutes — bypassing emergency lockout.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ pip install requests",
            "Admin credentials required.",
        ],
        "steps": [
            "1. Create a test user and login to get their token.",
            "2. Admin deactivates the user via PUT /api/users/{id} with {\"is_active\": false}.",
            "3. Try GET /api/auth/me with the still-valid token.",
            "4. HTTP 401 → check enforced; HTTP 200 → bypass.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec012_inactive_user.py",
            "",
            "[1] Test user logged in and token obtained",
            "[2] Admin deactivated the test user",
            "[3] Token reuse attempt: HTTP 401",
            "",
            "ATTACK BLOCKED -- deactivated user rejected (HTTP 401)",
        ],
        "succeeded_lines": [
            "# Without per-request is_active check:",
            "[3] Token reuse attempt: HTTP 200",
            "{\"username\": \"inactive_test_user\", \"is_active\": false}",
            "",
            "ATTACK SUCCEEDED -- deactivated user token still works!",
        ],
        "defense_file":     "app/dependencies.py",
        "defense_function": "get_current_user() — checks is_active on every request",
        "defense_desc": (
            "get_current_user() performs a DB lookup on every authenticated request. "
            "After verifying the JWT signature and JTI revocation status, it checks "
            "user.is_active and raises HTTP 401 if False. Deactivation takes effect immediately."
        ),
    },
    {
        "sec_id": "SEC-013",
        "title": "Insecure Direct Object Reference on Student Records",
        "severity": "Medium",
        "attack_type": "Unauthorized Data Access / IDOR",
        "what_you_test": [
            "Verifies that unauthenticated access to student records is rejected (HTTP 401).",
            "Also verifies that a secretary-role user cannot change student status — only admin/manager.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ python backend/seed_data.py",
            "$ pip install requests",
        ],
        "steps": [
            "1. GET /api/students/1 without Authorization header → expect 401.",
            "2. Login as secretary1 and PATCH /api/students/1/status?new_status=accepted → expect 403.",
            "3. Login as admin and same PATCH → expect 200 or 404 (student may not exist).",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec013_idor.py",
            "",
            "[1] Unauthenticated GET /students/1: HTTP 401 (BLOCKED)",
            "[2] Secretary PATCH /students/1/status: HTTP 403 (BLOCKED)",
            "[3] Admin PATCH /students/1/status: HTTP 200 (OK expected)",
            "",
            "ATTACK BLOCKED -- authorization enforced at role level",
        ],
        "succeeded_lines": [
            "# Without auth/role guards:",
            "[1] Unauthenticated GET /students/1: HTTP 200 (OPEN)",
            "[2] Secretary PATCH /students/1/status: HTTP 200 (OPEN)",
            "",
            "ATTACK SUCCEEDED -- unauthenticated and under-privileged access allowed!",
        ],
        "defense_file":     "app/routers/students.py",
        "defense_function": "require_permission(Action.SET_STUDENT_STATUS)",
        "defense_desc": (
            "All /api/students/ routes require a valid JWT (Depends(get_current_user)). "
            "The PATCH /students/{id}/status endpoint additionally calls "
            "require_permission(Action.SET_STUDENT_STATUS) which permits only admin and manager roles. "
            "Secretaries and interviewers receive HTTP 403."
        ),
    },
    {
        "sec_id": "SEC-014",
        "title": "Stored XSS / SSRF via photo_url Field",
        "severity": "High",
        "attack_type": "Stored XSS / Server-Side Request Forgery",
        "what_you_test": [
            "Verifies that dangerous URLs (javascript:, data:, private IPs) are rejected in photo_url.",
            "Without validation, an attacker stores a javascript: URL that executes in any admin's "
            "browser when they view the profile, and can reach internal AWS metadata endpoints.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ pip install requests",
            "Admin credentials required.",
        ],
        "steps": [
            "1. Login and attempt PUT /api/users/me/profile with each malicious payload.",
            "2. Payloads: javascript:alert(1), data:text/html,..., http://192.168.1.1/, http://169.254.169.254/",
            "3. All should return HTTP 422 — any 200 response indicates a stored vulnerability.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec014_xss_photo_url.py",
            "",
            "  BLOCKED (422): javascript:alert(document.cookie)",
            "  BLOCKED (422): data:text/html,<script>alert(1)</script>",
            "  BLOCKED (422): http://192.168.1.1/internal-admin",
            "  BLOCKED (422): http://169.254.169.254/latest/meta-data/",
            "  BLOCKED (422): http://localhost/admin",
            "",
            "ATTACK BLOCKED -- all XSS/SSRF photo_url payloads rejected",
        ],
        "succeeded_lines": [
            "# Without validate_photo_url():",
            "  ACCEPTED (200): javascript:alert(document.cookie)",
            "  ACCEPTED (200): http://169.254.169.254/latest/meta-data/",
            "",
            "ATTACK SUCCEEDED -- malicious URLs stored in database!",
        ],
        "defense_file":     "app/security_layer/validators.py",
        "defense_function": "validate_photo_url()",
        "defense_desc": (
            "validate_photo_url() rejects anything that is not an HTTPS URL pointing to a public IP. "
            "It blocks: javascript:/data:/vbscript: schemes, HTTP (not HTTPS), RFC-1918 private IPs "
            "(10.x, 172.16-31.x, 192.168.x), link-local (169.254.x), and localhost/127.x. "
            "The validator is wired into UserUpdate via @field_validator(\"photo_url\")."
        ),
    },
    {
        "sec_id": "SEC-015",
        "title": "Secretary Self-Escalates Role to Admin",
        "severity": "Critical",
        "attack_type": "Privilege Escalation via Self-Update",
        "what_you_test": [
            "Verifies that a secretary cannot change their own role via PUT /api/users/me.",
            "Without the guard, a secretary sends {\"role\": \"admin\"} to their own update endpoint "
            "and gains admin privileges instantly.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ python backend/seed_data.py",
            "$ pip install requests",
        ],
        "steps": [
            "1. Login as secretary1 (role: secretary).",
            "2. PUT /api/users/me with {\"role\": \"admin\"}.",
            "3. Check the role in the response — still secretary → protected; admin → escalation.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec015_role_escalation.py",
            "",
            "Logged in as secretary1 (role: secretary)",
            "Attempting self-escalation to admin...",
            "HTTP 403 Forbidden",
            "",
            "ATTACK BLOCKED -- secretary cannot change own role (HTTP 403)",
        ],
        "succeeded_lines": [
            "# Without the role-change guard:",
            "HTTP 200 OK",
            "{\"username\": \"secretary1\", \"role\": \"admin\"}",
            "",
            "ATTACK SUCCEEDED -- secretary escalated to admin!",
        ],
        "defense_file":     "app/routers/users.py",
        "defense_function": "require_permission(Action.CHANGE_USER_ROLE)",
        "defense_desc": (
            "PUT /api/users/me strips the role field before applying updates (non-admins cannot "
            "change their own role). The PUT /api/users/{id} endpoint (admin route) calls "
            "require_permission(Action.CHANGE_USER_ROLE) — only admins can change any user's role."
        ),
    },
    {
        "sec_id": "SEC-016",
        "title": "Student Status Bypass — Skip Admission Workflow",
        "severity": "Critical",
        "attack_type": "Business Logic Bypass",
        "what_you_test": [
            "Verifies that a student cannot jump directly to 'accepted' status by bypassing the workflow.",
            "Without the guard, a secretary sets status=accepted on a newly-registered student, "
            "skipping test and interview stages entirely.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ python backend/seed_data.py",
            "$ pip install requests",
        ],
        "steps": [
            "1. Login as admin and create a new student (status: registered).",
            "2. Attempt PATCH /api/students/{id}/status?new_status=accepted immediately.",
            "3. Check whether the workflow transition validator blocks the jump.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec016_student_status_bypass.py",
            "",
            "Created student (status: registered)",
            "Attempting direct jump to 'accepted'...",
            "HTTP 422 Unprocessable Entity",
            "{\"detail\": \"Invalid status transition: registered -> accepted\"}",
            "",
            "ATTACK BLOCKED -- invalid status transition rejected",
        ],
        "succeeded_lines": [
            "# Without transition validation:",
            "HTTP 200 OK",
            "{\"status\": \"accepted\"}",
            "",
            "ATTACK SUCCEEDED -- student accepted without test or interview!",
        ],
        "defense_file":     "app/routers/students.py",
        "defense_function": "validate_status_transition(current, new)",
        "defense_desc": (
            "validate_status_transition() enforces the admission DAG: "
            "registered → waiting_test → waiting_interview → accepted/conditional/rejected. "
            "Any jump that skips a required stage returns HTTP 422. "
            "The function is called by the PATCH /students/{id}/status endpoint before committing."
        ),
    },
    {
        "sec_id": "SEC-017",
        "title": "Interview Report Submitted by Unauthorized User",
        "severity": "High",
        "attack_type": "Broken Object-Level Authorization",
        "what_you_test": [
            "Verifies that only the assigned interviewer (or admin) can submit an interview report.",
            "Without the check, any logged-in secretary can submit scores for any interview, "
            "potentially overwriting a legitimate interviewer's report.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ python backend/seed_data.py",
            "$ pip install requests",
        ],
        "steps": [
            "1. Create an interview day and assign it to interviewer1.",
            "2. Schedule a student for that interview day.",
            "3. Login as secretary1 and attempt PUT /api/interviews/{id} with scores.",
            "4. HTTP 403 → access denied correctly; HTTP 200 → unauthorized submission.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec017_interview_auth.py",
            "",
            "Secretary attempting to submit interview report...",
            "HTTP 403 Forbidden",
            "",
            "ATTACK BLOCKED -- secretary cannot submit interview reports (HTTP 403)",
        ],
        "succeeded_lines": [
            "# Without interviewer ownership check:",
            "HTTP 200 OK",
            "{\"status\": \"accepted\", \"social_leisure_score\": 99}",
            "",
            "ATTACK SUCCEEDED -- secretary overwrote the interview report!",
        ],
        "defense_file":     "app/routers/interviews.py",
        "defense_function": "require_permission(Action.SUBMIT_INTERVIEW)",
        "defense_desc": (
            "PUT /api/interviews/{id} calls require_permission(Action.SUBMIT_INTERVIEW). "
            "Only the interviewer assigned to that interview day, or an admin/manager, "
            "is permitted to submit. Secretaries receive HTTP 403 unconditionally."
        ),
    },
    {
        "sec_id": "SEC-018",
        "title": "Missing OWASP Security Headers",
        "severity": "Medium",
        "attack_type": "Clickjacking / MIME Sniffing / XSS via Missing Headers",
        "what_you_test": [
            "Verifies that all OWASP-recommended security headers are present on every API response.",
            "Missing headers allow clickjacking (no X-Frame-Options), MIME-type confusion attacks, "
            "and remove the last line of defense against reflected XSS.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ pip install requests",
        ],
        "steps": [
            "1. GET any API endpoint (e.g. /api/auth/me without auth → 401).",
            "2. Inspect the response headers.",
            "3. Check for: X-Content-Type-Options, X-Frame-Options, X-XSS-Protection, "
            "   Strict-Transport-Security, Content-Security-Policy, Referrer-Policy.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec018_security_headers.py",
            "",
            "  PRESENT: X-Content-Type-Options: nosniff",
            "  PRESENT: X-Frame-Options: DENY",
            "  PRESENT: X-XSS-Protection: 1; mode=block",
            "  PRESENT: Strict-Transport-Security: max-age=31536000",
            "  PRESENT: Content-Security-Policy: default-src 'self'",
            "  PRESENT: Referrer-Policy: strict-origin-when-cross-origin",
            "",
            "ATTACK BLOCKED -- all 6 security headers present",
        ],
        "succeeded_lines": [
            "# Without security headers middleware:",
            "  MISSING: X-Frame-Options",
            "  MISSING: Content-Security-Policy",
            "",
            "ATTACK SUCCEEDED -- security headers absent, clickjacking possible!",
        ],
        "defense_file":     "app/main.py",
        "defense_function": "SecurityHeadersMiddleware",
        "defense_desc": (
            "A custom Starlette middleware injects all 6 OWASP headers on every response "
            "regardless of route or HTTP status code. Headers cannot be bypassed by route-level code. "
            "CSP restricts scripts to 'self', X-Frame-Options: DENY blocks iframe embedding."
        ),
    },
    {
        "sec_id": "SEC-019",
        "title": "API Documentation Exposed in Production",
        "severity": "Medium",
        "attack_type": "Information Disclosure via Swagger/OpenAPI",
        "what_you_test": [
            "Verifies that /api/docs and /api/redoc return HTTP 404 in production mode.",
            "Interactive Swagger UI lets an attacker explore every endpoint, try payloads, "
            "and understand the data model without any prior knowledge of the API.",
        ],
        "prerequisites": [
            "$ cd backend && APP_ENV=production uvicorn app.main:app --reload",
            "$ pip install requests",
        ],
        "steps": [
            "1. GET /api/docs and /api/redoc.",
            "2. HTTP 404 → docs hidden correctly; HTTP 200 → docs publicly accessible.",
            "3. Also check /openapi.json which feeds Swagger.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec019_api_docs_exposed.py",
            "",
            "GET /api/docs:     HTTP 404 (BLOCKED)",
            "GET /api/redoc:    HTTP 404 (BLOCKED)",
            "GET /openapi.json: HTTP 404 (BLOCKED)",
            "",
            "ATTACK BLOCKED -- API docs hidden in production (HTTP 404)",
        ],
        "succeeded_lines": [
            "# Without production docs guard:",
            "GET /api/docs: HTTP 200 — Swagger UI fully accessible!",
            "",
            "ATTACK SUCCEEDED -- interactive API docs exposed!",
        ],
        "defense_file":     "app/main.py",
        "defense_function": "docs_url=None, redoc_url=None  when APP_ENV=production",
        "defense_desc": (
            "FastAPI is instantiated with docs_url=None and redoc_url=None when "
            "the APP_ENV environment variable is set to \"production\". "
            "In development (default) the docs remain accessible on localhost for convenience."
        ),
    },
    {
        "sec_id": "SEC-020",
        "title": "Unbounded Score Values Corrupt Admission Logic",
        "severity": "Medium",
        "attack_type": "Data Integrity Attack via Out-of-Range Scores",
        "what_you_test": [
            "Verifies that test/interview scores outside [0, 100] are rejected.",
            "Without bounds, a score of 9999 would force any student above the auto-pass "
            "threshold, automatically advancing them to the interview stage.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ python backend/seed_data.py",
            "$ pip install requests",
        ],
        "steps": [
            "1. Create a test day, register a student, and schedule them for the test.",
            "2. Submit PATCH /api/student-tests/{id} with {\"math_score\": 9999}.",
            "3. HTTP 422 → bounds enforced; HTTP 200 → corrupted score accepted.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec020_score_bounds.py",
            "",
            "Attempting to submit math_score=9999...",
            "HTTP 422 Unprocessable Entity",
            "{\"detail\": [{\"type\": \"less_than_equal\", \"ctx\": {\"le\": 100}}]}",
            "",
            "ATTACK BLOCKED -- out-of-range score rejected (HTTP 422)",
        ],
        "succeeded_lines": [
            "# Without BoundedScore validator:",
            "HTTP 200 OK",
            "{\"math_score\": 9999.0, \"status\": \"waiting_interview\"}",
            "",
            "ATTACK SUCCEEDED -- score 9999 stored, student auto-advanced!",
        ],
        "defense_file":     "app/security_layer/validators.py",
        "defense_function": "BoundedScore = Annotated[float, Field(ge=0.0, le=100.0)]",
        "defense_desc": (
            "BoundedScore is a type alias with ge=0.0 and le=100.0 applied as Pydantic field constraints. "
            "StudentTestUpdate and StudentInterviewUpdate use BoundedScore for all score fields. "
            "BoundedThreshold applies the same bounds to the configurable pass/fail thresholds."
        ),
    },
    {
        "sec_id": "SEC-021",
        "title": "Client-Controlled completed_at Timestamp",
        "severity": "Medium",
        "attack_type": "Timestamp Backdating / Audit Trail Manipulation",
        "what_you_test": [
            "Verifies that clients cannot supply a completed_at field when submitting test/interview results.",
            "Client-controlled timestamps allow backdating records — e.g., making a test appear "
            "completed before the test day, corrupting the audit trail.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ python backend/seed_data.py",
            "$ pip install requests",
        ],
        "steps": [
            "1. Login and PATCH /api/student-tests/{id} with {\"completed_at\": \"2000-01-01T00:00:00\"}.",
            "2. Retrieve the record and check the completed_at value.",
            "3. Still None or server-set timestamp → protected; 2000-01-01 → backdating possible.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec021_completed_at.py",
            "",
            "Submitting test scores with backdated completed_at...",
            "HTTP 200 OK",
            "completed_at in response: 2026-03-27T14:22:11  (server timestamp, not 2000-01-01)",
            "",
            "ATTACK BLOCKED -- completed_at set server-side only, client value ignored",
        ],
        "succeeded_lines": [
            "# If completed_at were accepted from client:",
            "completed_at in response: 2000-01-01T00:00:00",
            "",
            "ATTACK SUCCEEDED -- completed_at backdated to year 2000!",
        ],
        "defense_file":     "app/schemas.py",
        "defense_function": "completed_at removed from StudentTestUpdate and StudentInterviewUpdate",
        "defense_desc": (
            "completed_at is not present in any Update schema. The server sets it via "
            "datetime.utcnow() in the CRUD layer only when scores are submitted or status changes. "
            "Any client-supplied completed_at in the request body is silently discarded by Pydantic."
        ),
    },
    {
        "sec_id": "SEC-022",
        "title": "No Pagination Limit — Full Table Dump via limit=10000",
        "severity": "Medium",
        "attack_type": "Resource Exhaustion / Mass Data Disclosure",
        "what_you_test": [
            "Verifies that GET /api/students/?limit=10000 is capped to a safe maximum.",
            "Without a server-side cap, a single request can load the entire database into RAM, "
            "causing memory pressure and exposing all student PII in one response.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ python backend/seed_data.py",
            "$ pip install requests",
        ],
        "steps": [
            "1. Login and GET /api/students/?limit=10000.",
            "2. Count the items returned — if capped at 100 (or configured max) → protected.",
            "3. Also verify limit=0 or limit=-1 is handled gracefully.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec022_pagination.py",
            "",
            "GET /students/?limit=10000",
            "Items returned: 50  (server cap applied)",
            "",
            "ATTACK BLOCKED -- server enforced max page size regardless of client limit",
        ],
        "succeeded_lines": [
            "# Without server-side cap:",
            "Items returned: 10000 (or all rows)",
            "",
            "ATTACK SUCCEEDED -- entire student table returned in one request!",
        ],
        "defense_file":     "app/routers/students.py",
        "defense_function": "limit: int = Query(default=50, le=100)",
        "defense_desc": (
            "FastAPI Query() with le=100 enforces a server-side maximum on every list endpoint. "
            "Clients requesting limit > 100 receive HTTP 422. The default page size is 50. "
            "This applies to /students/, /test-days/, /interview-days/, and related endpoints."
        ),
    },
    {
        "sec_id": "SEC-023",
        "title": "CORS Wildcard Allows Cross-Origin Credential Requests",
        "severity": "High",
        "attack_type": "Cross-Origin Resource Sharing Abuse",
        "what_you_test": [
            "Verifies that the API does not respond with Access-Control-Allow-Origin: * on credentialed requests.",
            "A wildcard CORS policy allows any website to make authenticated API calls using "
            "the victim's session cookies, enabling account takeover from malicious sites.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ pip install requests",
        ],
        "steps": [
            "1. Send a preflight OPTIONS request with Origin: https://evil.example.com.",
            "2. Check Access-Control-Allow-Origin in the response.",
            "3. * or evil.example.com → misconfigured; absent or restricted origin → correct.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec023_cors_wildcard.py",
            "",
            "OPTIONS /api/auth/login (Origin: https://evil.example.com)",
            "Access-Control-Allow-Origin: https://app.yeshiva.local",
            "  (evil.example.com NOT in allowed origins)",
            "",
            "ATTACK BLOCKED -- cross-origin requests from untrusted origins rejected",
        ],
        "succeeded_lines": [
            "# With CORS allow_origins=[\"*\"]:",
            "Access-Control-Allow-Origin: *",
            "",
            "ATTACK SUCCEEDED -- any origin can make credentialed requests!",
        ],
        "defense_file":     "app/main.py",
        "defense_function": "CORSMiddleware(allow_origins=ALLOWED_ORIGINS)",
        "defense_desc": (
            "CORSMiddleware is configured with an explicit allowlist loaded from the "
            "ALLOWED_ORIGINS environment variable. The wildcard \"*\" is never used. "
            "allow_credentials=True is only set if the origin is in the allowlist; "
            "unrecognized origins do not receive an Access-Control-Allow-Origin header."
        ),
    },
    {
        "sec_id": "SEC-024",
        "title": "Stack Trace / File Path Disclosure in Error Responses",
        "severity": "Medium",
        "attack_type": "Information Disclosure via Unhandled Exception",
        "what_you_test": [
            "Verifies that unhandled server errors return a generic message, not a Python traceback.",
            "Stack traces reveal internal file paths, library versions, and code structure, "
            "giving attackers a roadmap for more targeted exploitation.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ pip install requests",
        ],
        "steps": [
            "1. Trigger an unexpected server error (e.g., send a request designed to cause a 500).",
            "2. Inspect the response body for Python tracebacks, file paths, or library versions.",
            "3. Generic {\"detail\": \"Internal server error\"} → protected; traceback → leak.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec024_stack_trace.py",
            "",
            "Triggering server error...",
            "HTTP 500 Internal Server Error",
            "{\"detail\": \"Internal server error\"}",
            "(no file paths or tracebacks in response)",
            "",
            "ATTACK BLOCKED -- generic error returned, no stack trace disclosed",
        ],
        "succeeded_lines": [
            "# Without exception handler:",
            "HTTP 500 Internal Server Error",
            "File \"/app/routers/students.py\", line 47, in get_student",
            "  result = db.query(Student).filter(...).one()",
            "sqlalchemy.orm.exc.NoResultFound",
            "",
            "ATTACK SUCCEEDED -- stack trace reveals internal paths!",
        ],
        "defense_file":     "app/main.py",
        "defense_function": "@app.exception_handler(Exception)",
        "defense_desc": (
            "A global exception handler catches all unhandled exceptions and returns "
            "{\"detail\": \"Internal server error\"} with HTTP 500. The full traceback is "
            "written to the server log (not the response). FastAPI's debug=False is enforced "
            "in production to suppress the built-in traceback renderer."
        ),
    },
    {
        "sec_id": "SEC-025",
        "title": "No Audit Logging for Security Events",
        "severity": "Medium",
        "attack_type": "Absence of Audit Trail",
        "what_you_test": [
            "Verifies that login, logout, and grade-submission events produce structured JSON audit logs.",
            "Without audit logs, an attacker who compromises an account can operate undetected — "
            "there is no record of who accessed what or when.",
        ],
        "prerequisites": [
            "$ cd backend && uvicorn app.main:app --reload",
            "$ pip install requests",
        ],
        "steps": [
            "1. Perform a login, a grade submission, and a logout.",
            "2. Inspect the server logs for structured JSON audit entries.",
            "3. Each event should include: event, user_id, timestamp, and relevant metadata.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec025_audit_log.py",
            "",
            "After login:  audit log entry found",
            "  {\"event\": \"login\", \"user_id\": 1, \"ts\": \"2026-03-27T...\"}",
            "After grades: audit log entry found",
            "  {\"event\": \"grade_submitted\", \"student_test_id\": 5, ...}",
            "After logout: audit log entry found",
            "  {\"event\": \"logout\", \"user_id\": 1, ...}",
            "",
            "ATTACK BLOCKED -- all security events are logged with structured JSON",
        ],
        "succeeded_lines": [
            "# Without audit logging:",
            "After login:  no audit log entry",
            "After grades: no audit log entry",
            "",
            "ATTACK SUCCEEDED -- security events occur with no audit trail!",
        ],
        "defense_file":     "app/security_layer/audit.py",
        "defense_function": "audit_log(event, user_id, **kwargs)",
        "defense_desc": (
            "audit_log() emits a JSON-structured log line via Python's logging module with "
            "level INFO and logger name 'audit'. It is called at login, logout, grade submission, "
            "status changes, and role changes. Each entry includes event type, user_id, IP, "
            "and event-specific fields for SIEM ingestion."
        ),
    },
    {
        "sec_id": "SEC-026",
        "title": "SQLite-Specific connect_args Breaks PostgreSQL Deploy",
        "severity": "Low",
        "attack_type": "Deployment Failure / Configuration Incompatibility",
        "what_you_test": [
            "Verifies that the SQLAlchemy engine creation works with both SQLite and PostgreSQL.",
            "The SQLite-specific connect_args={\"check_same_thread\": False} argument raises a "
            "TypeError when passed to a PostgreSQL engine, causing the application to crash on deploy.",
        ],
        "prerequisites": [
            "$ cd backend",
            "$ pip install requests sqlalchemy",
        ],
        "steps": [
            "1. Run the DB compatibility check script.",
            "2. Script attempts to create an engine with the connect_args guarded by dialect check.",
            "3. No TypeError → fix in place; TypeError on PostgreSQL dialect → still vulnerable.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec026_db_compat.py",
            "",
            "SQLite engine created successfully (check_same_thread applied)",
            "PostgreSQL dialect simulation: connect_args not passed",
            "",
            "ATTACK BLOCKED -- DB engine creation is dialect-aware, no crash on PostgreSQL",
        ],
        "succeeded_lines": [
            "# Without dialect guard:",
            "TypeError: Invalid argument(s) 'check_same_thread' sent to create_engine()",
            "",
            "ATTACK SUCCEEDED -- application crashes on PostgreSQL deploy!",
        ],
        "defense_file":     "app/database.py",
        "defense_function": "connect_args = {\"check_same_thread\": False} if sqlite else {}",
        "defense_desc": (
            "database.py inspects the DATABASE_URL scheme at startup. "
            "connect_args={\"check_same_thread\": False} is only passed for sqlite:// URLs. "
            "PostgreSQL (postgresql://) and other dialects receive an empty connect_args dict. "
            "This allows zero-config migration from SQLite dev to PostgreSQL production."
        ),
    },
    {
        "sec_id": "SEC-027",
        "title": "seed_data.py Runs in Production with Known Credentials",
        "severity": "Low",
        "attack_type": "Accidental Credential Seeding in Production",
        "what_you_test": [
            "Verifies that seed_data.py refuses to run when APP_ENV=production.",
            "Running the seed script in production creates accounts with known passwords "
            "(secretary1 / Secretary123!) that are published in the repository.",
        ],
        "prerequisites": [
            "$ cd backend",
            "$ APP_ENV=production python backend/seed_data.py",
        ],
        "steps": [
            "1. Set APP_ENV=production in the environment.",
            "2. Run python backend/seed_data.py.",
            "3. Script should exit with an error — if it runs, known credentials are seeded.",
        ],
        "blocked_lines": [
            "$ python docs/poc_scripts/poc_sec027_seed_guard.py",
            "",
            "Testing seed guard with APP_ENV=production...",
            "seed_data.py exited with code 1",
            "Output: ERROR: seed_data.py must not run in production (APP_ENV=production)",
            "",
            "ATTACK BLOCKED -- seed script refuses to run in production",
        ],
        "succeeded_lines": [
            "# Without environment guard:",
            "APP_ENV=production python seed_data.py",
            "Database seeded with 5 users and 20 students.",
            "",
            "ATTACK SUCCEEDED -- known credentials seeded in production database!",
        ],
        "defense_file":     "backend/seed_data.py",
        "defense_function": "if os.getenv(\"APP_ENV\") == \"production\": sys.exit(1)",
        "defense_desc": (
            "seed_data.py checks APP_ENV at the top of the script. "
            "If the value is \"production\", it prints an error message and exits with code 1 "
            "before touching the database. The CI pipeline runs seed_data.py only in test environments "
            "where APP_ENV is unset or set to \"development\"."
        ),
    },
]


# ─── PDF builder ──────────────────────────────────────────────────────────────
def build_guide(guide: dict, out_path: str):
    doc = SimpleDocTemplate(
        out_path,
        pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN + 20, bottomMargin=MARGIN + 16,
        title=f"{guide['sec_id']} Attack Guide",
        author="Yeshiva Management System Security",
    )

    sev      = guide["severity"]
    sev_fg, sev_bg = SEV_COLORS.get(sev, (DARK_GRAY, GRAY_BG))
    stripe   = sev_fg

    story = []

    # ── Banner ────────────────────────────────────────────────────────────────
    story.append(NavyBanner(
        guide["sec_id"], guide["title"],
        guide["severity"], guide["attack_type"],
    ))
    story.append(Spacer(1, 8))

    # ── Meta row ──────────────────────────────────────────────────────────────
    story.append(InfoRow("Severity",      guide["severity"],    stripe))
    story.append(InfoRow("Attack Type",   guide["attack_type"], stripe))
    story.append(InfoRow("Defense File",  guide["defense_file"], stripe))
    story.append(InfoRow("Key Function",  guide["defense_function"], stripe))
    story.append(Spacer(1, 10))

    # ─── Section 1: What You Are About to Test ───────────────────────────────
    story.append(SectionHeader("01", "What You Are About to Test", stripe))
    story.append(Spacer(1, 4))
    for line in guide["what_you_test"]:
        story.append(Paragraph("• " + esc(line), BODY))
    story.append(Spacer(1, 8))

    # ─── Section 2: Prerequisites ─────────────────────────────────────────────
    story.append(SectionHeader("02", "Prerequisites", stripe))
    story.append(Spacer(1, 4))
    for cmd in guide["prerequisites"]:
        story.append(Paragraph(esc(cmd), CODE))
        story.append(Spacer(1, 2))
    story.append(Spacer(1, 8))

    # ─── Section 3: How to Attempt the Attack ────────────────────────────────
    story.append(SectionHeader("03", "How to Attempt the Attack — Step by Step", stripe))
    story.append(Spacer(1, 4))
    for step in guide["steps"]:
        story.append(Paragraph(esc(step), BODY))
    story.append(Spacer(1, 8))

    # ─── Section 4: Expected Output (BLOCKED) ────────────────────────────────
    story.append(SectionHeader("04", "Expected Output — Attack Blocked", GRN_TEXT))
    story.append(Spacer(1, 4))
    story.append(TerminalBox(
        "EXPECTED RESULT",
        guide["blocked_lines"],
        label_color=GRN_TEXT,
    ))
    story.append(Spacer(1, 8))

    # ─── Section 5: What Would Have Happened Without the Fix ─────────────────
    story.append(SectionHeader("05", "What Would Have Happened Without the Fix", RED_TEXT))
    story.append(Spacer(1, 4))
    story.append(TerminalBox(
        "WITHOUT THE FIX",
        guide["succeeded_lines"],
        label_color=RED_TEXT,
    ))
    story.append(Spacer(1, 8))

    # ─── Section 6: How the Defense Works ────────────────────────────────────
    story.append(SectionHeader("06", "How the Defense Works", stripe))
    story.append(Spacer(1, 4))
    story.append(Paragraph(esc(guide["defense_desc"]), BODY))
    story.append(Spacer(1, 6))

    # Footer note
    story.append(HRFlowable(width="100%", thickness=0.5, color=GRAY_LINE))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        f"<font color='#888888'>Run: <font face='Courier'>python docs/poc_scripts/poc_{guide['sec_id'].lower().replace('-', '')}_*.py</font>  "
        f"| Full suite: <font face='Courier'>python docs/poc_scripts/run_all.py</font></font>",
        SMALL,
    ))

    doc.build(story, onFirstPage=page_template, onLaterPages=page_template)


# ─── Main ─────────────────────────────────────────────────────────────────────
def main():
    print(f"\n  Generating {len(GUIDES)} attack guide PDFs → {OUT_DIR}/\n")
    for i, guide in enumerate(GUIDES, 1):
        fname    = f"{guide['sec_id']}_attack_guide.pdf"
        out_path = os.path.join(OUT_DIR, fname)
        build_guide(guide, out_path)
        print(f"  [{i:2d}/{len(GUIDES)}]  {fname}")
    print(f"\n  Done.  {len(GUIDES)} PDFs written to:\n  {OUT_DIR}/\n")


if __name__ == "__main__":
    main()
