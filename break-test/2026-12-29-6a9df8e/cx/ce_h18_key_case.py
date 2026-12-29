"""H18 (checker half only): a uses or permissions key, or a trigger name, in another case is not read, while
the code counts a uses value in another case because whether GitHub ignores case "is not established".

python3 -I ce_h18_key_case.py <tree root>
Whether GitHub's workflow parser reads keys, event names and permission levels without regard to case is an
external fact this script cannot observe: REPRODUCED here means only that the checker passes these forms.
"""
import os
import sys

root = os.path.abspath(sys.argv[1])
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(root, "model"))
import test_security as ts  # noqa: E402


def workflow(on="  pull_request:\n", permissions="permissions:\n  contents: read\n", job="", steps=None):
    steps = steps or "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n"
    return (f"on:\n{on}{permissions}jobs:\n  checks:\n{job}    runs-on: ubuntu-latest\n"
            f"    steps:\n{steps}      - run: python3 -m unittest\n")


variants = {
    "Uses: (block step, no with)": workflow(steps="      - Uses: actions/checkout@v4\n"),
    "USES: (block step, no with)": workflow(steps="      - USES: actions/checkout@v4\n"),
    "{Uses: ...} (flow step)": workflow(steps="      - {Uses: actions/checkout@v4}\n"),
    "Pull_Request_Target trigger": workflow(on="  Pull_Request_Target:\n"),
    "PULL_REQUEST_TARGET trigger": workflow(on="  PULL_REQUEST_TARGET:\n"),
    "job Permissions: contents: WRITE": workflow(job="    Permissions:\n      contents: WRITE\n"),
}
controls = {  # the same shapes in the case the checker reads: each must be a problem
    "uses: (no with)": workflow(steps="      - uses: actions/checkout@v4\n"),
    "{uses: ...}": workflow(steps="      - {uses: actions/checkout@v4}\n"),
    "Actions/Checkout value (the code's own any-case rule)": workflow(steps="      - uses: Actions/Checkout@v4\n"),
    "pull_request_target trigger": workflow(on="  pull_request_target:\n"),
    "job permissions: contents: WRITE": workflow(job="    permissions:\n      contents: WRITE\n"),
    "job Permissions: contents: write": workflow(job="    Permissions:\n      contents: write\n"),
}
assert ts.workflow_problems("planted", workflow()) == []  # the base workflow passes
missed_controls = [k for k, text in controls.items() if not ts.workflow_problems("planted", text)]
assert not missed_controls, missed_controls  # the rules ran and read each lower-case form
passed = [k for k, text in variants.items() if not ts.workflow_problems("planted", text)]
if passed:
    print(f"REPRODUCED: checker half only: {len(passed)} of {len(variants)} other-case forms give no problem "
          f"({'; '.join(passed)}); every lower-case control is a problem ({len(controls)})")
    sys.exit(1)
print(f"NOT REPRODUCED: every other-case form is a problem ({len(variants)})")
sys.exit(0)
