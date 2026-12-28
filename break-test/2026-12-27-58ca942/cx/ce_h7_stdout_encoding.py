"""H7 (Aidal #35): `measure ... > fertility.json` under a stdout that is not UTF-8.

A child Python (this interpreter, not isolated, so that PYTHONIOENCODING applies) trains an English-only toy
tokenizer, then runs the real `measure` CLI (hf.main, hf.load_massive patched to the test module's made-up data),
with stdout redirected to a file as the Reproduce section does. Encoding: cp1252 (what Python uses on Windows for a
redirected stdout without PYTHONUTF8; emulated here, as this machine has no Windows and no non-UTF-8 locale).
Controls: utf-8, and LC_ALL=C (Python coerces the C locale to UTF-8).
Usage: python3 -I ce_h7_stdout_encoding.py <tree root> [cp1252|utf-8|C]   (needs sentencepiece)
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
mode = sys.argv[2] if len(sys.argv) > 2 else "cp1252"
DRIVER = r'''
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from unittest.mock import patch
import hebrew_fertility as hf, test_hebrew_fertility as t
data = t.massive(60)
rec = hf.train(t.english_lines(300), Path(sys.argv[2]) / "en", 400)
with patch.object(hf, "load_massive", lambda r, check=True: data), patch.object(sys, "argv", [
        "hebrew_fertility.py", "measure", "--massive", "unused", "--tokenizer", "en=" + str(Path(sys.argv[2]) / "en.model")]):
    hf.main()
'''
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    (tmp / "driver.py").write_text(DRIVER, encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "LC_", "LANG"))}
    if mode == "C":
        env["LC_ALL"] = "C"
    else:
        env["PYTHONIOENCODING"] = mode
    with open(tmp / "fertility.json", "wb") as out:
        p = subprocess.run([sys.executable, "-B", str(tmp / "driver.py"), str(root / "model"), str(tmp)],
                           stdout=out, stderr=subprocess.PIPE, env=env, cwd=tmp)
    size = (tmp / "fertility.json").stat().st_size
    err = p.stderr.decode("utf-8", "replace").strip().splitlines()
last = err[-1] if err else ""
if p.returncode != 0 and "UnicodeEncodeError" in last:
    print(f"REPRODUCED: measure under stdout {mode} exits {p.returncode}: {last[:120]}; {size} bytes written")
    sys.exit(1)
assert p.returncode == 0 and size > 1000, f"the child did not run measure: exit {p.returncode}, {last[:200]}"
print(f"NOT REPRODUCED: measure under stdout {mode} exits 0, {size} bytes written")
sys.exit(0)
