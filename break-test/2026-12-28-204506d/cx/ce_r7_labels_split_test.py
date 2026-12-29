"""R7 (Aidal #35, 204506d): hebrew_router_baseline.py "refuses --split test" (its docstring, HEBREW_ROUTER.md and the
test name test_refuses_the_test_split). With --labels, is --split test refused too?

Made-up MASSIVE files (the test module's fake_massive), hf.FILES patched to their hashes, then hr.main() with
`--labels --split test`. --control: `--split test` without --labels.
Usage: python3 -I ce_r7_labels_split_test.py <tree root> [--control]
"""
import contextlib
import io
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
from test_hebrew_router_baseline import fake_massive  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    hashes = fake_massive(Path(tmp))
    argv = ["hebrew_router_baseline.py", "--massive", tmp] + ([] if control else ["--labels"]) + ["--split", "test"]
    buf = io.StringIO()
    with patch.dict(hf.FILES, hashes), patch.object(sys, "argv", argv), contextlib.redirect_stdout(buf):
        try:
            hr.main()
            outcome = f"exit 0, printed {len(buf.getvalue())} characters"
            refused = False
        except SystemExit as e:
            outcome = f"SystemExit: {str(e)[:80]}"
            refused = "held for the router's final evaluation" in str(e)
print(" ".join(argv[3:]) + ": " + outcome)
if not refused:
    print("REPRODUCED: --split test is not refused as held; the run went on" + ("" if outcome.startswith("exit 0") else
          " to the labels step, which stopped for the made-up data's intents"))
    sys.exit(1)
print("NOT REPRODUCED: --split test is refused")
