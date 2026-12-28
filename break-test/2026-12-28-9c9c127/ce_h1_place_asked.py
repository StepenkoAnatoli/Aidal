"""H1: PLACE_ASKED misses common delivery-address asks, so a bare street address answering one is kept.
Made-up dialogue text only. Usage: python3 -I ce_h1_place_asked.py <tree root>"""
import json, shutil, sys, tempfile
from pathlib import Path
root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "model"))
import build_v9_english as b

calls = {"customer_address": 0}
real_ca = b.customer_address
def spy(*a, **k):
    calls["customer_address"] += 1
    return real_ca(*a, **k)
b.customer_address = spy  # the symbol taskmaster_dialogues calls

def run(dialogues):
    tmp = Path(tempfile.mkdtemp())
    try:
        p = tmp / "self-dialogs.json"
        p.write_text(json.dumps([{"conversation_id": cid, "utterances": [{"speaker": s, "text": t} for s, t in turns]}
                                 for cid, turns in dialogues]), encoding="utf-8")
        dropped = []
        kept = dict(b.taskmaster_dialogues(p, dropped=dropped))
        return kept, dict(dropped)
    finally:
        shutil.rmtree(tmp)

ANSWER = "77 Birch Lane, please."
asks = ["Where would you like it delivered?", "What's the delivery address?", "What address should we send it to?",
        "Where do you want it delivered?", "Where should it be delivered?"]
controls = ["Where should we deliver it?", "Where should the driver pick you up?"]
dl = [(f"dlg-a{i}", [("ASSISTANT", a), ("USER", ANSWER), ("ASSISTANT", "Great, it's on its way.")])
      for i, a in enumerate(asks + controls)]
kept, dropped = run(dl)
assert calls["customer_address"] > 0, "the address rule never ran"
assert b.STREET.search(ANSWER), "the answer must hold a STREET match"
no_match = [a for a in asks if not b.PLACE_ASKED.search(a)]
kept_asks = [a for i, a in enumerate(asks) if f"dlg-a{i}" in kept]
ctrl_ok = all(f"dlg-a{len(asks) + j}" in dropped and "address" in dropped[f"dlg-a{len(asks) + j}"] for j in range(len(controls)))
print(f"asks with no PLACE_ASKED match: {len(no_match)}/{len(asks)}: {no_match}")
print(f"dialogues kept with the bare address after the ask: {len(kept_asks)}/{len(asks)}; controls dropped: {ctrl_ok}")
if not ctrl_ok:
    print("PROBE DEFECT: the control asks were not dropped"); sys.exit(2)
if kept_asks:
    print(f"REPRODUCED: {len(kept_asks)} of {len(asks)} delivery-address asks are not read as asks, and a bare street address "
          f"answering them is kept (e.g. {kept_asks[0]!r})"); sys.exit(1)
print("NOT REPRODUCED: every ask was read and the dialogue dropped"); sys.exit(0)
