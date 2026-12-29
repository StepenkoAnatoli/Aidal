"""H7: a SYSTEM turn trains as "Agent:" but the address rule does not read it.

python3 -I ce_h7_system_turn.py <tree root> [RAW]. Made-up dialogue through the real taskmaster_dialogues. With RAW
(the pinned raw folder), also counts the speaker values of the two pinned Taskmaster-1 files: counts only, no text.
"""
import collections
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
cases = {"system-gives-back": [("USER", "Hi."), ("SYSTEM", f"The car will pick you up at {ADDR}.")]}
controls = {"ctl-assistant-gives-back": [("USER", "Hi."), ("ASSISTANT", f"The car will pick you up at {ADDR}.")],
            "ctl-system-phone": [("USER", "Hi."), ("SYSTEM", "Call us at 555-0142.")]}
# each dialogue in a file of its own: the case and its ASSISTANT control are near-copies, so in one file the copy
# rule would drop the case with the control (a probe defect the first run of this script met)
tmp = Path(tempfile.mkdtemp(prefix="ce_h7_"))
kept, drop = {}, {}
try:
    for n, (k, v) in enumerate({**cases, **controls}.items()):
        path = tmp / str(n) / "self-dialogs.json"
        path.parent.mkdir()
        path.write_text(json.dumps([{"conversation_id": k, "utterances": [{"speaker": s, "text": t} for s, t in v]}]),
                        encoding="utf-8")
        dropped = []
        kept.update(b.taskmaster_dialogues(path, dropped=dropped))
        drop.update(dropped)
finally:
    shutil.rmtree(tmp)
if drop.get("ctl-assistant-gives-back") != ["address"] or drop.get("ctl-system-phone") != ["phone"]:
    print(f"PROBE DEFECT: controls {drop}")
    sys.exit(2)
trains_as_agent = "system-gives-back" in kept and kept["system-gives-back"].split("\n")[1].startswith("Agent: ")
speakers = None
if len(sys.argv) > 2:
    raw = Path(sys.argv[2]) / "taskmaster1" / "TM-1-2019"
    speakers = {}
    for name in ("self-dialogs.json", "woz-dialogs.json"):
        c = collections.Counter(u.get("speaker") for d in json.loads((raw / name).read_text(encoding="utf-8"))
                                for u in d["utterances"])
        speakers[name] = dict(c)
    print(f"  speaker values in the pinned files: {speakers}")
if trains_as_agent:
    n_sys = None if speakers is None else sum(s.get("SYSTEM", 0) for s in speakers.values())
    print(f"REPRODUCED: a SYSTEM turn giving the address back is kept and trains as 'Agent:' (controls: the same "
          f"turn as ASSISTANT is dropped as address; a SYSTEM phone is dropped); SYSTEM utterances in the pinned "
          f"files: {n_sys if n_sys is not None else 'not counted'}")
    sys.exit(1)
print(f"NOT REPRODUCED: the SYSTEM turn is dropped as {drop.get('system-gives-back')}")
sys.exit(0)
