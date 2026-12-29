"""H2: a cue and its value split across consecutive turns of one speaker are read by no rule, though the record
trains them on adjacent lines.

python3 -I ce_h2_split_turns.py <tree root>. Every input is made up. Runs the real module's taskmaster_dialogues.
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
    "split-live-at": [("USER", "I live at"), ("USER", f"{ADDR}."), ("ASSISTANT", "Thanks.")],
    "split-reach-me": [("USER", "You can reach me at"), ("USER", "555-0142."), ("ASSISTANT", "Thanks.")],
    "split-number-halves": [("USER", "My number is 555"), ("USER", "0142"), ("ASSISTANT", "Thanks.")],
}
controls = {  # the same statements in one turn (condition removed), and the reviewer's carried-ask control
    "ctl-joined-live-at": ([("USER", f"I live at {ADDR}."), ("ASSISTANT", "Thanks.")], ["address"]),
    "ctl-joined-reach-me": ([("USER", "You can reach me at 555-0142."), ("ASSISTANT", "Thanks.")], ["phone"]),
    "ctl-joined-number": ([("USER", "My number is 555 0142"), ("ASSISTANT", "Thanks.")], ["phone"]),
    "ctl-split-phone-word": ([("USER", "My phone number is"), ("USER", "555-0142."), ("ASSISTANT", "Thanks.")], ["phone"]),
}
dialogues = {**cases, **{k: v for k, (v, _) in controls.items()}}
tmp = Path(tempfile.mkdtemp(prefix="ce_h2_"))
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
# the record trains the split turns on adjacent lines: check the kept record holds both halves, one per line
adjacent = [k for k in cases if k in kept and len(kept[k].split("\n")) == 3]
missed = [k for k in cases if k in kept]
for k in missed:
    print(f"  kept: {k} (record lines: {len(kept[k].split(chr(10)))})")
if missed:
    print(f"REPRODUCED: {len(missed)} of {len(cases)} split cue/value dialogues are kept, their halves on adjacent "
          f"Customer lines in {len(adjacent)}; the same statements in one turn: {len(controls) - 1} of "
          f"{len(controls) - 1} dropped")
    sys.exit(1)
print(f"NOT REPRODUCED: all {len(cases)} split dialogues dropped")
sys.exit(0)
