"""H3: PHONE_ASKED misses "name and number" asks, and PHONE_CUE reads only before the number. Usage: <script> <root>"""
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

asks = ["What name and number should I put the table under?", "What number should I use?",
        "Can I get a number for the booking?", "Is there a number we can text you at?"]
control = "What phone number should I put it under?"
dl = [(f"dlg-p{i}", [("ASSISTANT", a), ("USER", "Dana, 555-1234."), ("ASSISTANT", "Booked.")])
      for i, a in enumerate(asks + [control])]
kept, dropped = run(dl)
assert calls["n"] > 0, "private_data never ran"
not_asks = [a for a in asks if not b.PHONE_ASKED.search(a)]
kept_asks = [a for i, a in enumerate(asks) if f"dlg-p{i}" in kept]
after = b.private_data("555-1234 is my cell.")
after_ctrl = b.private_data("My cell is 555-1234.")
ctrl_ok = dropped.get(f"dlg-p{len(asks)}") == ["phone"] and after_ctrl == ["phone"]
print(f"asks PHONE_ASKED does not read: {len(not_asks)}/{len(asks)}: {not_asks}")
print(f"dialogues kept with 'Dana, 555-1234.' after the ask: {len(kept_asks)}/{len(asks)}")
print(f"private_data('555-1234 is my cell.') = {after}; control 'My cell is 555-1234.' = {after_ctrl}; control dialogue dropped: {ctrl_ok}")
if not ctrl_ok:
    print("PROBE DEFECT: a control was not found"); sys.exit(2)
if kept_asks or after == []:
    print(f"REPRODUCED: {len(kept_asks)} of {len(asks)} phone asks without a phone word leave the answer kept, "
          f"and a cue after the number is not read (private_data gives {after})"); sys.exit(1)
print("NOT REPRODUCED"); sys.exit(0)
