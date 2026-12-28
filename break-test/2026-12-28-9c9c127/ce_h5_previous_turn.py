"""H5: the ask is read from the turn just before, whoever speaks it, empty turns included. Usage: <script> <root>"""
import json, shutil, sys, tempfile
from pathlib import Path
root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "model"))
import build_v9_english as b

calls = {"pd": 0, "ca": 0}
rp, rc = b.private_data, b.customer_address
def spy_p(*a, **k):
    calls["pd"] += 1
    return rp(*a, **k)
def spy_c(*a, **k):
    calls["ca"] += 1
    return rc(*a, **k)
b.private_data, b.customer_address = spy_p, spy_c

PH, AD = "What phone number should I put it under?", "Where should the driver pick you up?"
cases = {
    "phone, customer's 'Sure.' between": [("ASSISTANT", PH), ("USER", "Sure."), ("USER", "It's 555-1234.")],
    "phone, an empty customer turn between": [("ASSISTANT", PH), ("USER", ""), ("USER", "It's 555-1234.")],
    "phone, agent's 'No rush.' between": [("ASSISTANT", PH), ("ASSISTANT", "No rush."), ("USER", "It's 555-1234.")],
    "address, customer's 'Sure.' between": [("ASSISTANT", AD), ("USER", "Sure."), ("USER", "77 Birch Lane.")],
    "address, a blank customer turn between": [("ASSISTANT", AD), ("USER", "   "), ("USER", "77 Birch Lane.")],
    "address, agent's 'No rush.' between": [("ASSISTANT", AD), ("ASSISTANT", "No rush."), ("USER", "77 Birch Lane.")],
}
controls = {"phone control": [("ASSISTANT", PH), ("USER", "It's 555-1234.")],
            "address control": [("ASSISTANT", AD), ("USER", "77 Birch Lane.")]}
allc = {**cases, **controls}
names = list(allc)
tmp = Path(tempfile.mkdtemp())
try:
    p = tmp / "self-dialogs.json"
    p.write_text(json.dumps([{"conversation_id": f"dlg-{i}", "utterances": [{"speaker": s, "text": t} for s, t in allc[n]]}
                             for i, n in enumerate(names)]), encoding="utf-8")
    dropped = []
    kept = dict(b.taskmaster_dialogues(p, dropped=dropped))
    dropped = dict(dropped)
finally:
    shutil.rmtree(tmp)
assert calls["pd"] > 0 and calls["ca"] > 0, "the filter never ran"
kept_cases = [n for i, n in enumerate(names) if n in cases and f"dlg-{i}" in kept]
ctrl_ok = all(f"dlg-{names.index(n)}" in dropped for n in controls)
# what trains for the empty-turn case: the ask right above the number
empty = kept.get(f"dlg-{names.index('phone, an empty customer turn between')}", "")
adjacent = empty == "Agent: " + PH + "\nCustomer: It's 555-1234."
print(f"kept: {len(kept_cases)}/{len(cases)}: {kept_cases}; controls dropped: {ctrl_ok}")
print(f"empty-turn case trains with the ask directly above the number: {adjacent}")
if not ctrl_ok:
    print("PROBE DEFECT: a control was not dropped"); sys.exit(2)
if kept_cases:
    print(f"REPRODUCED: {len(kept_cases)} of {len(cases)} answers after an intervening or empty turn are kept "
          f"(the empty-turn record trains with the ask directly above the number: {adjacent})"); sys.exit(1)
print("NOT REPRODUCED"); sys.exit(0)
