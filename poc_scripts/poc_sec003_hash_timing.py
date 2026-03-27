#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-003 -- Weak Password Hashing Algorithm (sha256_crypt)
# Severity:    High
# Attack Type: Offline Password Cracking
# Defense:     app/security.py (bcrypt cost=12)
# Run:         python docs/poc_scripts/poc_sec003_hash_timing.py
# Expected:    ATTACK BLOCKED -- slow hash (bcrypt) >= 80ms average
# ═══════════════════════════════════════════════════════════════
"""
Measure average login time for a correct-credential login.
sha256_crypt (the old algorithm) returns in ~1ms — GPU-crackable at billions/s.
bcrypt (cost=12) takes ~100ms — infeasible to brute-force even with a leaked DB.
A threshold of 80ms is used to distinguish the two.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-003 — Weak Password Hashing (sha256_crypt)          ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Measures average login response time. bcrypt takes      ║
║    ~100ms; sha256_crypt takes <1ms, making GPU cracking  ║
║    trivial.                                              ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Crack a leaked password DB at billions of             ║
║    guesses/second (GPU)                                  ║
║  • Recover ALL user passwords within hours of a          ║
║    database breach                                       ║
║  • Re-use cracked passwords across other services        ║
║    (credential stuffing)                                 ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Run: python                                          ║
║     docs/poc_scripts/poc_sec003_hash_timing.py           ║
║  3. Note: needs working admin credentials (Admin123! or  ║
║     your password)                                       ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (avg >= 80ms confirms bcrypt)          ║
╚══════════════════════════════════════════════════════════╝
""")







import statistics
import time

try:
    import requests
except ImportError:
    raise SystemExit("pip install requests")

BASE_URL = "http://localhost:8000/api"
SAMPLES  = 1   # keep within rate-limit budget when run as part of the full suite
SLOW_THRESHOLD_MS = 80   # anything below this is a fast hash

try:
    r = requests.post(f"{BASE_URL}/auth/login",
                      json={"username": "menahel", "password": "Menahel1!"},
                      timeout=30)
except requests.ConnectionError:
    raise SystemExit("Cannot connect to server. Start it with: uvicorn app.main:app --reload")

if r.status_code not in (200, 401):
    raise SystemExit(f"Unexpected status {r.status_code} — is the server running?")

timings = []
print(f"Measuring {SAMPLES} login round-trips (with correct credentials)...")
for i in range(SAMPLES):
    start = time.perf_counter()
    requests.post(f"{BASE_URL}/auth/login",
                  json={"username": "menahel", "password": "Menahel1!"},
                  timeout=30)
    elapsed = (time.perf_counter() - start) * 1000
    timings.append(elapsed)
    print(f"  Sample {i+1}: {elapsed:.0f} ms")

avg_ms = statistics.mean(timings)
print(f"\nAverage: {avg_ms:.0f} ms")

if avg_ms >= SLOW_THRESHOLD_MS:
    print(f"ATTACK BLOCKED -- slow hash in use (bcrypt). "
          f"GPU brute-force of a leaked DB is not feasible.")
else:
    print(f"ATTACK SUCCEEDED -- hash is too fast ({avg_ms:.0f}ms < {SLOW_THRESHOLD_MS}ms threshold). "
          f"Fast hash detected; GPU brute-force trivial after DB leak.")
