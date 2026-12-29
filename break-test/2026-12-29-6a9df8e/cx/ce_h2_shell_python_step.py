"""H2: a workflow run step with `shell: python` is Python, but the checker reads the YAML only as shell text, so an
alias or a loader used as a value there is not found. Checker half only; that GitHub Actions runs such a step with
python is an external fact, not observed here. Usage: python3 -I ce_h2_shell_python_step.py <tree root>."""
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(ROOT, "model"))
import test_security as ts  # noqa: E402

assert os.path.samefile(ts.__file__, os.path.join(ROOT, "model", "test_security.py")), ts.__file__

CHECKOUT = "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n"
BODIES = {
    "alias": ["import torch as t", "m = t.load('c.pt')"],
    "loader as a value": ["import torch", "f = torch.load", "m = f('c.pt')"],
}


def step(lines, shell="python"):
    return (f"      - shell: {shell}\n        run: |\n" + "".join(f"          {line}\n" for line in lines))


tmp = Path(tempfile.mkdtemp(prefix="ce_h2_"))
try:
    out, bad = {}, []
    for name, lines in BODIES.items():
        wf = tmp / f"{name.replace(' ', '_')}.yml"
        wf.write_text(ts.WorkflowTests.workflow(steps=CHECKOUT + step(lines)), encoding="utf-8")
        py = tmp / f"{name.replace(' ', '_')}.py"
        py.write_text("\n".join(lines) + "\n", encoding="utf-8")
        out[name] = (ts.loading_problems([wf], tmp), ts.workflow_problems(wf.name, wf.read_text(encoding="utf-8")),
                     ts.loading_problems([py], tmp))
        if not out[name][2]:  # control: the same lines as a Python file are found
            bad.append(f"the same {name} code as a .py file gave no problem")
    # control: a torch.load( in a run step's text is read (the YAML is reached and searched)
    ctl = tmp / "control.yml"
    ctl.write_text(ts.WorkflowTests.workflow(steps=CHECKOUT + step(["import torch", "m = torch.load('c.pt')"])),
                   encoding="utf-8")
    ctl_got = ts.loading_problems([ctl], tmp)
    if not ctl_got:
        bad.append("a run step naming torch.load( gave no problem")
    if bad:
        print("PROBE INVALID: " + "; ".join(bad))
        sys.exit(2)
    missed = [n for n, (lp, wp, _) in out.items() if not lp and not wp]
    summary = "; ".join(f"{n}: loading_problems={len(lp)} workflow_problems={len(wp)} same code as .py={len(py)}"
                        for n, (lp, wp, py) in out.items()) + f"; control torch.load( in the step: {len(ctl_got)}"
    if missed:
        print(f"REPRODUCED: {len(missed)}/{len(out)} shell: python steps give no problem. {summary}")
        sys.exit(1)
    print(f"NOT REPRODUCED: each shell: python step is reported. {summary}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
