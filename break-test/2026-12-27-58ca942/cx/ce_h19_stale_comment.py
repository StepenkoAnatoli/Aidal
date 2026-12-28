"""H19 (Aidal #35): the import comment says the router imports hebrew_fertility for load_massive, which it no longer calls.

Static: parses hebrew_router_baseline.py, lists the hf.* functions its code calls, and reads the import line's comment.
Usage: python3 -I ce_h19_stale_comment.py <tree root>
"""
import ast
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
src = (root / "model" / "hebrew_router_baseline.py").read_text(encoding="utf-8")
calls = sorted({n.func.attr for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id == "hf"})
m = re.search(r"^import hebrew_fertility as hf.*#(.*)$", src, re.M)
assert m and calls, "no hf import or no hf call: probe does not fit this tree"
comment = m.group(1)
if "load_massive" in comment and "load_massive" not in calls:
    print(f"REPRODUCED: import comment names load_massive; the code calls hf.{calls} only")
    sys.exit(1)
print(f"NOT REPRODUCED: comment {comment.strip()!r}; calls hf.{calls}")
sys.exit(0)
