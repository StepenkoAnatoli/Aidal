"""H10: README says train.py "refuses another configuration", but --dim, --layers and --vocab-size are not in the
bound configuration. Exit 1: reproduced (not bound and the README does not say so); exit 0 otherwise."""
import ast, sys, pathlib; d = pathlib.Path(sys.argv[1])
src = (d / "train.py").read_text(encoding="utf-8")
call = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "require_approved_config")
text = ast.unparse(call); unbound = [a for a in ("args.dim", "args.layers", "args.vocab_size") if a not in text]
readme = (d / "README.md").read_text(encoding="utf-8"); line = next(l for l in readme.splitlines() if "refuses another configuration" in l or "refuses any other" in l)
says = "--dim" in line or "model size" in line
print("unbound:", unbound, "| README line says so:", says)
bad = bool(unbound) and not says
print("REPRODUCED" if bad else "NOT REPRODUCED"); sys.exit(1 if bad else 0)
