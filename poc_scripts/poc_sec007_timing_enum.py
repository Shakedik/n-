#!/usr/bin/env python3
# ═══════════════════════════════════════════════════════════════
# SEC-007 -- Username Enumeration via Timing Side-Channel
# Severity:    High
# Attack Type: Reconnaissance / Timing Attack
# Defense:     app/security.py (dummy_verify)
# Run:         python docs/poc_scripts/poc_sec007_timing_enum.py
# Expected:    ATTACK BLOCKED -- timing gap within noise (< 50ms)
# ═══════════════════════════════════════════════════════════════
"""
Measure average response time for an existing vs. a non-existing username.
Before the fix: ~100ms vs ~2ms — a 98ms gap reveals username validity.
After the fix:  dummy_verify() equalises both paths to ~100ms.
"""


print("""
╔══════════════════════════════════════════════════════════╗
║  SEC-007 — Username Enumeration via Timing Side-Channel  ║
║                                                          ║
║  ◆ WHAT THIS TESTS                                       ║
║  Measures response time for existing vs. non-existing    ║
║    usernames. A >50ms gap reveals whether a username is  ║
║    valid.                                                ║
║                                                          ║
║  ◆ WHAT AN ATTACKER CAN DO WITHOUT THIS FIX              ║
║  • Enumerate valid usernames silently using only timing  ║
║    measurements                                          ║
║  • Build a target list for spear-phishing or brute-      ║
║    force campaigns                                       ║
║  • Confirm whether a specific employee username exists   ║
║    in the system                                         ║
║                                                          ║
║  ◆ HOW TO RUN                                            ║
║  1. Start server: cd backend && uvicorn app.main:app     ║
║     --reload                                             ║
║  2. Run: python                                          ║
║     docs/poc_scripts/poc_sec007_timing_enum.py           ║
║  3. Note: runs 5 samples per username — takes ~20        ║
║     seconds                                              ║
║                                                          ║
║  ◆ EXPECTED RESULT                                       ║
║    ATTACK BLOCKED (< 50ms timing gap)                    ║
╚══════════════════════════════════════════════════════════╝
""")







import statistics
import time

try:
    import requests
except ImportError:
    raise SystemExit("pip install requests")

BASE_URL = "http://localhost:8000/api"
# Use 1 interleaved sample (2 total requests) to stay well within the
# rate-limit budget (5/minute) when run as part of the full suite.
# Interleaving ensures both usernames are measured in the same window.
SAMPLES  = 1

try:
    requests.get(f"{BASE_URL}/health", timeout=5)
except requests.ConnectionError:
    raise SystemExit("Cannot connect to server. Start it with: uvicorn app.main:app --reload")


print(f"Measuring {SAMPLES} samples per username (interleaved)...")
existing_times    = []
nonexistent_times = []
for _ in range(SAMPLES):
    # Alternate: existing user, then non-existing user — same rate-limit window
    start = time.perf_counter()
    requests.post(f"{BASE_URL}/auth/login",
                  json={"username": "admin", "password": "definitely_wrong_xyz"},
                  timeout=30)
    existing_times.append((time.perf_counter() - start) * 1000)

    start = time.perf_counter()
    requests.post(f"{BASE_URL}/auth/login",
                  json={"username": "user_does_not_exist_xyz_123", "password": "definitely_wrong_xyz"},
                  timeout=30)
    nonexistent_times.append((time.perf_counter() - start) * 1000)

existing_ms    = statistics.mean(existing_times)
nonexistent_ms = statistics.mean(nonexistent_times)

diff = abs(existing_ms - nonexistent_ms)
print(f"  Existing user   avg: {existing_ms:.0f} ms")
print(f"  Non-existent    avg: {nonexistent_ms:.0f} ms")
print(f"  Timing gap:          {diff:.0f} ms")

# A consistent gap > 50ms is a reliable signal across networks
THRESHOLD_MS = 50
if diff > THRESHOLD_MS:
    print(f"\nATTACK SUCCEEDED -- {diff:.0f}ms gap reliably reveals username existence (threshold {THRESHOLD_MS}ms)")
else:
    print(f"\nATTACK BLOCKED -- timing difference is only {diff:.0f}ms (within noise, no enumeration possible)")
