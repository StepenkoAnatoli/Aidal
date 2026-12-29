"""H5: the copy rule joins dialogues within one Taskmaster-1 file only; a near-copy in the other file is kept.

python3 -I ce_h5_copy_across_files.py <tree root>. Made-up dialogues in the shape of the module's own test
(test_a_copy_of_a_dialogue_dropped_for_personal_data_is_dropped_with_it). Runs the real taskmaster_dialogues on
two temporary files and the real _holdout_units over their union.

Adapted copy (fix prep of the break test of 4a22ae3): the fix reads both Taskmaster-1 files in one call, as the build
now does (taskmaster_dialogues takes a list of files; ids are then <file stem>:<id>). The original calls it once per
file, which is not how the build reads them any more, so on a fixed tree it would still keep dlg-z. Here the two files
are read in one call where taskmaster_dialogues takes a list (else one by one, as that tree's build reads them); the
one-file control and the rest are unchanged.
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

story = lambda w: (f"I would like two {w}s with extra zib and a side of zab for the long ride home tonight, and "  # noqa: E731
                   f"the {w}s should be warm when they get to the zibber depot")
agent = lambda w: f"Will do, the {w}s are ready at four and the driver knows the way to the depot."  # noqa: E731
spelled = "five five five, oh one four two"


def dialogue(cid, w, tail):
    return {"conversation_id": cid, "utterances": [{"speaker": "USER", "text": f"{story(w)}. {tail}"},
                                                  {"speaker": "ASSISTANT", "text": agent(w)}]}


y = dialogue("dlg-y", "frindle", "My cell is 555-0142.")
z = dialogue("dlg-z", "frindle", f"Ring {spelled}, Zub.")
w = dialogue("dlg-w", "snarf", "Thanks.")
tmp = Path(tempfile.mkdtemp(prefix="ce_h5_"))
try:
    out = {}
    for name, rows in (("self-dialogs", [y, w]), ("woz-dialogs", [z]), ("one-file/self-dialogs", [y, z, w])):
        p = tmp / f"{name}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rows), encoding="utf-8")
        dropped = []
        kept = dict(b.taskmaster_dialogues(p, dropped=dropped))
        out[name] = (kept, dict(dropped))
    dropped = []  # the two files read together, as the fixed build reads them; a tree whose taskmaster_dialogues
    try:          # takes one file only (4a22ae3) reads them one by one, as above
        kept = dict(b.taskmaster_dialogues([tmp / "self-dialogs.json", tmp / "woz-dialogs.json"], dropped=dropped))
        for name in ("self-dialogs", "woz-dialogs"):
            out[name] = ({k.split(":", 1)[1]: v for k, v in kept.items() if k.startswith(f"{name}:")},
                         {k.split(":", 1)[1]: v for k, v in dropped if k.startswith(f"{name}:")})
    except TypeError:
        pass
finally:
    shutil.rmtree(tmp)

self_kept, self_drop = out["self-dialogs"]
woz_kept, woz_drop = out["woz-dialogs"]
one_kept, one_drop = out["one-file/self-dialogs"]
assert self_drop.get("dlg-y") == ["phone"], "the probe's dropped dialogue was not dropped for its phone"
# control (condition removed): both in one file, the near-copy is dropped as a copy
if one_drop.get("dlg-z") != ["copy"]:
    print(f"PROBE DEFECT: in one file the near-copy is not dropped as a copy: {one_drop}")
    sys.exit(2)
# the holdout's rule over both files' texts (the build's ids) joins them
rows = [dict(id=f"taskmaster1:self-dialogs:{d['conversation_id']}", group=f"taskmaster1:self-dialogs:{d['conversation_id']}",
             text=b._turns([(u["speaker"], u["text"]) for u in d["utterances"]])) for d in (y, w)]
rows += [dict(id="taskmaster1:woz-dialogs:dlg-z", group="taskmaster1:woz-dialogs:dlg-z",
              text=b._turns([(u["speaker"], u["text"]) for u in z["utterances"]]))]
units = b._holdout_units(rows)
joined = any({r["id"] for r in u} >= {"taskmaster1:self-dialogs:dlg-y", "taskmaster1:woz-dialogs:dlg-z"} for u in units)
if "dlg-z" in woz_kept and joined:
    print("REPRODUCED: dlg-y dropped (phone) in self-dialogs, its near-copy dlg-z kept in woz-dialogs, though "
          "_holdout_units over both files makes them one unit (control: in one file dlg-z is dropped as copy)")
    sys.exit(1)
print(f"NOT REPRODUCED: dlg-z kept={('dlg-z' in woz_kept)} joined={joined}")
sys.exit(0)
