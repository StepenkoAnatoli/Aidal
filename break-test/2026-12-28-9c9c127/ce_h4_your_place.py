"""H4: YOUR_PLACE misses the agent's read-back "your delivery address is ...", "deliver it to <street>". Usage: <script> <root>"""
import json, shutil, sys, tempfile
from pathlib import Path
root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "model"))
import build_v9_english as b

calls = {"n": 0}
real = b.customer_address
def spy(*a, **k):
    calls["n"] += 1
    return real(*a, **k)
b.customer_address = spy

forms = ["Great, your delivery address is 77 Birch Lane.", "Your pickup address is 77 Birch Lane.",
         "Your pickup location is 77 Birch Lane.", "We'll deliver it to 77 Birch Lane.",
         "Delivering to 77 Birch Lane now.", "I'm sending the driver to 77 Birch Lane.",
         "Your driver will meet you at 77 Birch Lane."]
control = "We'll deliver it to your home at 77 Birch Lane."
missed = [f for f in forms if not b.customer_address(f, agent=True)]
ctrl = b.customer_address(control, agent=True)
tmp = Path(tempfile.mkdtemp())
try:
    p = tmp / "self-dialogs.json"
    p.write_text(json.dumps([{"conversation_id": "dlg-d1", "utterances": [
        {"speaker": "ASSISTANT", "text": "What's the delivery address?"}, {"speaker": "USER", "text": "77 Birch Lane."},
        {"speaker": "ASSISTANT", "text": forms[0]}]},
        {"conversation_id": "dlg-d2", "utterances": [
        {"speaker": "ASSISTANT", "text": "What's the delivery address?"}, {"speaker": "USER", "text": "77 Birch Lane."},
        {"speaker": "ASSISTANT", "text": control}]}]), encoding="utf-8")
    dropped = []
    kept = dict(b.taskmaster_dialogues(p, dropped=dropped))
finally:
    shutil.rmtree(tmp)
assert calls["n"] > len(forms) + 1, "the dialogue probe never reached customer_address"
print(f"agent read-back forms missed: {len(missed)}/{len(forms)}: {missed}")
print(f"control found: {ctrl}; dialogue dlg-d1 (address twice) kept: {'dlg-d1' in kept}; control dialogue: {dict(dropped).get('dlg-d2')}")
if not ctrl or dict(dropped).get("dlg-d2") != ["address"]:
    print("PROBE DEFECT: the control was not found"); sys.exit(2)
if missed and "dlg-d1" in kept:
    print(f"REPRODUCED: {len(missed)} of {len(forms)} agent read-back forms are not found; the H1+H4 dialogue with the "
          "address in the customer's and the agent's turn is kept"); sys.exit(1)
print("NOT REPRODUCED"); sys.exit(0)
