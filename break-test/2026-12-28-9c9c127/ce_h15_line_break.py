"""H15: a phone number split by a line break inside a turn is two short runs to the filter, but trains joined by a
space. Usage: <script> <root>"""
import json, shutil, sys, tempfile
from pathlib import Path
root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "model"))
import build_v9_english as b

calls = {"n": 0}
real = b.private_data
def spy(*a, **k):
    calls["n"] += 1
    return real(*a, **k)
b.private_data = spy

probe, control = "My number is 555\n1234 if needed.", "My number is 555 1234 if needed."
tmp = Path(tempfile.mkdtemp())
try:
    p = tmp / "self-dialogs.json"
    p.write_text(json.dumps([{"conversation_id": f"dlg-{i}", "utterances": [
        {"speaker": "USER", "text": t}, {"speaker": "ASSISTANT", "text": "Thanks, noted."}]}
        for i, t in enumerate((probe, control))]), encoding="utf-8")
    dropped = []
    kept = dict(b.taskmaster_dialogues(p, dropped=dropped))
    dropped = dict(dropped)
finally:
    shutil.rmtree(tmp)
assert calls["n"] > 0
trains_joined = "Customer: My number is 555 1234 if needed." in kept.get("dlg-0", "")
as_trained = b.private_data(b.clean(probe))
print(f"dlg-0 (number split by a line break) kept: {'dlg-0' in kept}; it trains as one line with '555 1234': "
      f"{trains_joined}; private_data(clean(turn)) = {as_trained}; control dialogue: {dropped.get('dlg-1')}")
if dropped.get("dlg-1") != ["phone"]:
    print("PROBE DEFECT: the control was not dropped"); sys.exit(2)
if "dlg-0" in kept and trains_joined and as_trained == ["phone"]:
    print("REPRODUCED: the turn is kept, though the text it trains on reads as a phone to the same filter"); sys.exit(1)
print("NOT REPRODUCED"); sys.exit(0)
