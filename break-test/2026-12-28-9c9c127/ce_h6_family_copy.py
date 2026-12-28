"""H6: a numbered copy of a privacy-dropped dialogue is kept with the same phone, though the builder's own unit rule
treats both as one conversation. Usage: <script> <root>"""
import json, re, shutil, sys, tempfile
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

def dialogue(user):
    return {"conversation_id": "dlg-x", "utterances": [{"speaker": "USER", "text": user},
                                                        {"speaker": "ASSISTANT", "text": "Will do, see you soon."}]}
first, second = "Call me at 555-1234 when it's ready.", "555-1234 is my cell, ring when it's ready."
control_second = "My cell is 555-1234, ring when it's ready."
out = {}
for label, two in (("probe", second), ("control", control_second)):
    tmp = Path(tempfile.mkdtemp())
    try:
        p = tmp / "self-dialogs.json"
        p.write_text(json.dumps([dialogue(first), dialogue(two)]), encoding="utf-8")
        dropped = []
        kept = dict(b.taskmaster_dialogues(p, dropped=dropped))
        out[label] = (kept, dict(dropped))
    finally:
        shutil.rmtree(tmp)
assert calls["n"] > 0, "private_data never ran"
kept, dropped = out["probe"]
digits = lambda s: re.findall(r"\d{3}-\d{4}", s)
same_datum = "dlg-x#2" in kept and digits(kept["dlg-x#2"]) == digits(first)
rows = [dict(id=f"taskmaster1:self-dialogs:dlg-x#{k}", source="taskmaster1-v9", group=f"taskmaster1:self-dialogs:dlg-x#{k}",
             text=f"Customer: {t}\nAgent: Will do, see you soon.\n<|end|>") for k, t in ((1, first), (2, second))]
units = [len(u) for u in b._holdout_units(rows)]
ctrl_kept, ctrl_dropped = out["control"]
built = json.loads((root / "model/v9-english/counts-approved.json").read_text(encoding="utf-8"))["privacy_dropped"]
print(f"in the committed approved build, privacy-dropped records with a #n id: {sum('#' in x['id'] for x in built)} of {len(built)}")
print(f"#1 dropped as {dropped.get('dlg-x#1')}; #2 kept: {'dlg-x#2' in kept}; #2 holds #1's number: {same_datum}; "
      f"_holdout_units on both: {units}")
print(f"control (#2 with the cue before the number): dropped {sorted(ctrl_dropped)}")
if dropped.get("dlg-x#1") != ["phone"] or sorted(ctrl_dropped) != ["dlg-x#1", "dlg-x#2"]:
    print("PROBE DEFECT: the controls did not hold"); sys.exit(2)
if same_datum and units == [2]:
    print("REPRODUCED: dlg-x#1 is dropped for a phone, its numbered copy dlg-x#2 with the same number is kept, and the "
          "builder's unit rule makes them one conversation"); sys.exit(1)
print("NOT REPRODUCED"); sys.exit(0)
