"""H3: an expression that reads the github context whole (toJSON(github), github.*) is not found by the secret rule,
which looks for github.token and github['token'] only. Checker half only; that the context's JSON holds the token is
an external fact, not observed here. Usage: python3 -I ce_h3_github_context_whole.py <tree root>."""
import os
import sys

sys.dont_write_bytecode = True
ROOT = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(ROOT, "model"))
import test_security as ts  # noqa: E402

assert os.path.samefile(ts.__file__, os.path.join(ROOT, "model", "test_security.py")), ts.__file__

CHECKOUT = "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n"


def dump(expression):
    return ts.WorkflowTests.workflow(steps=CHECKOUT + "      - name: Dump GitHub context\n        env:\n"
                                     f"          GITHUB_CONTEXT: {expression}\n"
                                     "        run: echo \"$GITHUB_CONTEXT\"\n")


FORMS = ["${{ toJson(github) }}", "${{ toJSON(github) }}", "${{ join(github.*, ',') }}",
         "${{ fromJSON(toJSON(github)).token }}"]
CONTROLS = ["${{ github.token }}", "${{ github['token'] }}", "${{ secrets.GITHUB_TOKEN }}"]

base = ts.workflow_problems("planted", dump("hello"))
ctl = {c: ts.workflow_problems("planted", dump(c)) for c in CONTROLS}
if base or not all("planted: uses a secret" in p for p in ctl.values()):
    print(f"PROBE INVALID: base workflow gave {base}; controls gave {ctl}")
    sys.exit(2)
got = {f: ts.workflow_problems("planted", dump(f)) for f in FORMS}
missed = [f for f, p in got.items() if "planted: uses a secret" not in p]
summary = "; ".join(f"{f}: {len(p)} problems" for f, p in got.items()) + \
    f"; controls github.token, github['token'], secrets.GITHUB_TOKEN: 'uses a secret' each"
if missed:
    print(f"REPRODUCED: {len(missed)}/{len(FORMS)} whole-context forms give no 'uses a secret'. {summary}")
    sys.exit(1)
print(f"NOT REPRODUCED: each whole-context form is a secret. {summary}")
