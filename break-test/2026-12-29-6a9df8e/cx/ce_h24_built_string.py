"""H24: only a constant string is read as code that subprocess or exec can run; a string built at run time is not,
and SECURITY.md does not state that limit.

python3 -I ce_h24_built_string.py <tree root>
Runs loading_problems on planted Python files (as test_code_in_a_python_string_is_read_as_shell_text does), with the
same code as one constant as the control, and reads SECURITY.md's threat 5 for a statement of the limit.
"""
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

root = Path(os.path.abspath(sys.argv[1]))
sys.dont_write_bytecode = True
sys.path.insert(0, str(root / "model"))
import test_security as ts  # noqa: E402

code = "import torch; torch." + "load(p)"
cases = {
    "constant (control)": f"import subprocess, sys\nsubprocess.run([sys.executable, '-c', {code!r}])\n",
    "two constants joined by +": "import subprocess, sys\nsubprocess.run([sys.executable, '-c', "
                                 "'import torch; torch.' + 'load(p)'])\n",
    "str.join": "import subprocess, sys\nsubprocess.run([sys.executable, '-c', '.'.join(['import torch; torch', "
                "'load(p)'])])\n",
    "exec of a %-format": "exec('import torch; torch.%s(p)' % 'load')\n",
}
tmp = Path(tempfile.mkdtemp(prefix="ce_h24_"))
out = {}
try:
    for i, (case, src) in enumerate(cases.items()):
        p = tmp / f"m{i}.py"
        p.write_text(src, encoding="utf-8")
        out[case] = ts.loading_problems([p], tmp)
finally:
    shutil.rmtree(tmp)
assert out["constant (control)"], out  # the string reading ran and finds the constant

text = (root / "SECURITY.md").read_text(encoding="utf-8")
threat5 = text[text.index("### 5."):text.index("### 6.")]
mentions = bool(re.search(r"subprocess|\bexec\b|os\.system|Python string|built at run time", threat5))
missed = [c for c, v in out.items() if not v]
line = (f"missed: {missed}; control (one constant) -> {len(out['constant (control)'])} problem; threat 5 mentions "
        f"the Python-string reading or its limit: {mentions}")
if missed and not mentions:
    print("REPRODUCED: " + line)
    sys.exit(1)
print("NOT REPRODUCED: " + line)
sys.exit(0)
