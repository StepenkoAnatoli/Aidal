"""H3: an answer that comes after a filler turn from the asker is read with no ask.

python3 -I ce_h3_filler_turns.py <tree root>. Every input is made up. Runs the real module's taskmaster_dialogues.
"""
import json
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT / "model"))
import build_v9_english as b  # noqa: E402

ADDR = "77 Zibber Lane"
cases = {
    "filler-address": [("ASSISTANT", "Where should the driver pick you up?"), ("USER", "Hold on, let me check."),
                       ("ASSISTANT", "Sure, take your time."), ("USER", f"{ADDR}.")],
    "filler-phone": [("ASSISTANT", "What phone number should I use?"), ("USER", "One second."),
                     ("ASSISTANT", "No problem."), ("USER", "555-0142.")],
}
controls = {  # the same answers with the filler pair removed, and with only the customer's filler (the documented fix)
    "ctl-direct-address": ([("ASSISTANT", "Where should the driver pick you up?"), ("USER", f"{ADDR}.")], ["address"]),
    "ctl-direct-phone": ([("ASSISTANT", "What phone number should I use?"), ("USER", "555-0142.")], ["phone"]),
    "ctl-sure-address": ([("ASSISTANT", "Where should the driver pick you up?"), ("USER", "Sure."),
                          ("USER", f"{ADDR}.")], ["address"]),
    "ctl-second-agent-turn": ([("ASSISTANT", "What phone number should I use?"), ("ASSISTANT", "No rush."),
                               ("USER", "555-0142.")], ["phone"]),
}
dialogues = {**cases, **{k: v for k, (v, _) in controls.items()}}
tmp = Path(tempfile.mkdtemp(prefix="ce_h3_"))
try:
    path = tmp / "self-dialogs.json"
    path.write_text(json.dumps([{"conversation_id": k, "utterances": [{"speaker": s, "text": t} for s, t in v]}
                                for k, v in dialogues.items()]), encoding="utf-8")
    dropped = []
    kept = dict(b.taskmaster_dialogues(path, dropped=dropped))
finally:
    shutil.rmtree(tmp)
drop = dict(dropped)
assert len(kept) + len(drop) == len(dialogues), "taskmaster_dialogues did not read every dialogue"
bad = [k for k, (_, kinds) in controls.items() if drop.get(k) != kinds]
if bad:
    print(f"PROBE DEFECT: controls not dropped with their kind: {bad} {[drop.get(k) for k in bad]}")
    sys.exit(2)
missed = [k for k in cases if k in kept]
for k in missed:
    print(f"  kept: {k}")
if missed:
    print(f"REPRODUCED: {len(missed)} of {len(cases)} answers after an asker's filler turn are kept; with the filler "
          f"pair removed or only the customer's filler: {len(controls)} of {len(controls)} dropped")
    sys.exit(1)
print(f"NOT REPRODUCED: all {len(cases)} dropped")
sys.exit(0)
