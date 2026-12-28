"""H6, the data files (Aidal #35): are he-IL.jsonl (the router's loader) and product_map.json (--labels) hashed from
the bytes that are parsed?

Made-up MASSIVE folder (the test module's fake_massive) and a made-up product map. open() and io.open() are patched
so that the file holds one version when first opened and another at every later open: a writer that rewrites the
file between two reads, whatever the code's order. (1) A dev run through main(): are the dev rows scored those of
the file whose hash was checked? (2) A --labels run: is the reported product_map_sha256 that of the map used?
--control: every open sees one version. Extends ce_h6_check_then_read.py's he-IL half, which hooked check_files.
Usage: python3 -I ce_h6_data_files.py <tree root> [--control]
"""
import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
control = "--control" in sys.argv[2:]
sys.path.insert(0, str(root / "model"))
import hebrew_fertility as hf  # noqa: E402
import hebrew_router_baseline as hr  # noqa: E402
import test_hebrew_router_baseline as t  # noqa: E402  (fake_massive only; no test is run)

real_open = io.open


def versions(path, first, later):
    target, opened = os.path.realpath(path), []

    def fake(file, mode="r", buffering=-1, encoding=None, errors=None, newline=None, closefd=True, opener=None):
        if isinstance(file, (str, bytes, os.PathLike)) and os.path.realpath(os.fsdecode(file)) == target:
            data = io.BytesIO(later if opened else first)
            opened.append(mode)
            return data if "b" in mode else io.TextIOWrapper(data, encoding=encoding, errors=errors, newline=newline)
        return real_open(file, mode, buffering, encoding, errors, newline, closefd, opener)
    return fake, opened


def run(argv, fake):
    buf = io.StringIO()
    with patch("builtins.open", fake), patch("io.open", fake), patch.object(sys, "argv", argv), \
            contextlib.redirect_stdout(buf):
        hr.main()
    return json.loads(buf.getvalue())


found = []
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    (tmp / "m").mkdir()
    hashes = t.fake_massive(tmp / "m")
    he = tmp / "m" / "data" / "he-IL.jsonl"
    first = he.read_bytes()
    checked_dev = sum(json.loads(line)["partition"] == "dev" for line in first.decode("utf-8").splitlines())
    later = first if control else first + "".join(json.dumps(dict(
        id=str(100 + i), locale="he-IL", partition="dev", scenario="alarm", intent="alarm_set", utt="qq")) + "\n"
        for i in range(5)).encode()
    scored, real_eval = [], hr.evaluate

    def spy(rules, rows, train):
        scored.append(len(rows))
        return real_eval(rules, rows, train)
    fake, opened = versions(he, first, later)
    with patch.dict(hf.FILES, hashes), patch.object(hr, "evaluate", spy):
        out = run(["hebrew_router_baseline.py", "--massive", str(tmp / "m"), "--split", "dev"], fake)
    assert scored and opened, "the dev run did not score, or did not read he-IL.jsonl"
    one = f"(1) he-IL.jsonl opened {len(opened)} time(s); dev rows in the file checked {checked_dev}, scored {scored[0]}"
    if scored[0] != checked_dev:
        found.append(one)
    # (2) --labels and the product map
    pm = tmp / "product_map.json"
    a, b = (json.dumps({"products": ["a", "b"], "intents": {"alarm_set": p, "weather_query": p}}).encode()
            for p in ("a", "b"))
    pm.write_bytes(a)
    fake, opened = versions(pm, a, a if control else b)
    with patch.dict(hf.FILES, hashes), patch.object(hr, "PRODUCTS", pm):
        out = run(["hebrew_router_baseline.py", "--massive", str(tmp / "m"), "--labels"], fake)
    used = a if out["by_intent"]["alarm_set"]["product"] == "a" else b
    two = (f"(2) product_map.json opened {len(opened)} time(s); reported product_map_sha256 "
           f"{'matches' if out['product_map_sha256'] == hashlib.sha256(used).hexdigest() else 'does not match'} the map used")
    if out["product_map_sha256"] != hashlib.sha256(used).hexdigest():
        found.append(two)
if found:
    print("REPRODUCED: " + "; ".join(found))
    sys.exit(1)
print(f"NOT REPRODUCED: {one}; {two}")
sys.exit(0)
