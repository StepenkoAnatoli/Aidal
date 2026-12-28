"""F16 (environment probe, random order): a fingerprint file the tests make with pinned=None ("None: not pinned")
is refused only if no earlier test in the process pinned the same bytes as approved: the tests' pin is one per
process and keyed by each file's hash. Runs two named tests in one process, in both orders.
Exit 1, REPRODUCED: the order that pins first fails and the other passes. Exit 0, NOT REPRODUCED: both pass.
Exit 2: anything else (a test missing, or failing in both orders), which says nothing about F16.
Usage: python3 -I ce_f16_pin_order.py <tree root>"""
import os, subprocess, sys
from pathlib import Path
tree = Path(sys.argv[1]).resolve()
victim = "test_benchmark_fingerprints.GptReviewOf7c8041e.test_an_export_the_pin_does_not_approve_is_refused"
pinner = "test_benchmark_fingerprints.GptReviewOf7c8041e.test_runs_changed_under_the_same_bank_hash_are_refused"
env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")  # nothing written into the tree under test


def run(*names):
    got = subprocess.run([sys.executable, "-m", "unittest", *names], cwd=tree / "model", env=env,
                         capture_output=True, text=True)
    last = [line for line in got.stderr.splitlines() if line.startswith(("OK", "FAILED"))]
    return got.returncode, (last or ["no result line"])[-1]


first = run(pinner, victim)
control = run(victim, pinner)
print(f"pinner first: rc={first[0]} {first[1]}; victim first: rc={control[0]} {control[1]}")
if first[0] != 0 and control[0] == 0:
    print("REPRODUCED: the unpinned file was approved by the earlier test's entry")
    sys.exit(1)
if first[0] == 0 and control[0] == 0:
    print("NOT REPRODUCED")
    sys.exit(0)
print("UNCLEAR: the control failed too")
sys.exit(2)
