"""H2: OWN_PLACE misses ride-booking and passive forms, and a cue after the address. Usage: python3 -I <script> <root>"""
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

forms = ["I need a ride from 412 Oak Ridge Road to the airport.", "I'd like to be picked up at 412 Oak Ridge Road.",
         "Can I get picked up from 412 Oak Ridge Road?", "My pickup location is 412 Oak Ridge Road.",
         "I'm currently at 412 Oak Ridge Road.", "I'm located at 412 Oak Ridge Road.",
         "Please have it sent to 412 Oak Ridge Road.", "Please deliver the pizza to 412 Oak Ridge Road.",
         "412 Oak Ridge Road is my home address.", "412 Oak Ridge Road, that's where I live."]
control = "Please pick me up at 412 Oak Ridge Road."
assert all(b.STREET.search(f) for f in forms + [control]), "every form must hold a STREET match"
missed = [f for f in forms if not b.customer_address(f)]
ctrl = b.customer_address(control)
# the dialogue level: a ride booking opened by the customer, no ask before, the agent's reply with no read-back
tmp = Path(tempfile.mkdtemp())
try:
    p = tmp / "self-dialogs.json"
    p.write_text(json.dumps([{"conversation_id": "dlg-r1", "utterances": [
        {"speaker": "USER", "text": forms[0]}, {"speaker": "ASSISTANT", "text": "Sure, a car is on the way."}]},
        {"conversation_id": "dlg-r2", "utterances": [
        {"speaker": "USER", "text": control}, {"speaker": "ASSISTANT", "text": "Sure, a car is on the way."}]}]),
        encoding="utf-8")
    dropped = []
    kept = dict(b.taskmaster_dialogues(p, dropped=dropped))
finally:
    shutil.rmtree(tmp)
assert calls["n"] > len(forms), "the dialogue probe never reached customer_address"
print(f"forms customer_address misses: {len(missed)}/{len(forms)}: {missed}")
print(f"control found: {ctrl}; dialogue dlg-r1 kept: {'dlg-r1' in kept}; control dialogue dropped: {dict(dropped).get('dlg-r2')}")
if not ctrl or dict(dropped).get("dlg-r2") != ["address"]:
    print("PROBE DEFECT: the control was not found"); sys.exit(2)
if missed and "dlg-r1" in kept:
    print(f"REPRODUCED: {len(missed)} of {len(forms)} customer-address forms are not found, and a ride booking "
          "'I need a ride from <street> ...' is kept"); sys.exit(1)
print("NOT REPRODUCED"); sys.exit(0)
