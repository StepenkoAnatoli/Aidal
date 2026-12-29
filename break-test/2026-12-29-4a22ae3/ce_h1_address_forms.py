"""H1: common ways of giving or asking for a pickup point or delivery address that no address rule reads.

python3 -I ce_h1_address_forms.py <tree root>. Every input is made up. Runs the real module's
taskmaster_dialogues on a temporary self-dialogs.json, one dialogue per form, beside controls the rule must drop.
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
assert [m.group() for m in b.STREET.finditer(f"x {ADDR}.")] == [ADDR], "STREET does not read the made-up address"

customer = {
    "uber-from": f"I need an Uber from {ADDR} to the airport.",
    "lyft-from": f"Can I get a Lyft from {ADDR}?",
    "cab-from": f"I need a cab from {ADDR}.",
    "send-a-car": f"Please send a car to {ADDR}.",
    "a-pickup-at": f"I need a pickup at {ADDR}.",
    "pick-up-from": f"Pick up from {ADDR} please.",
    "picking-me-up": f"Can you be picking me up at {ADDR}?",
    "will-be-at": f"I will be at {ADDR}.",
    "be-waiting-at": f"I'll be waiting at {ADDR}.",
    "deliver-2-words": f"Please deliver my large pizza to {ADDR}.",
}
agent = {
    "agent-picking-you-up": f"Okay, picking you up at {ADDR}.",
    "agent-will-arrive": f"Your driver will arrive at {ADDR}.",
    "agent-your-pickup-at": f"I have your pickup at {ADDR}.",
}
asks = {
    "ask-be-picked-up-1": "Where would you like to be picked up?",
    "ask-be-picked-up-2": "Where do you want to be picked up?",
    "ask-current-location": "What is your current location?",
    "ask-shipping-address": "What is your shipping address?",
    "ask-mailing-address": "What is your mailing address?",
    "ask-exact-address": "What is your exact address?",
    "ask-address-are-you-at": "What address are you at?",
    "ask-where-will-you-be": "Where will you be?",
    "ask-pick-up-location": "What is your pick up location?",
}
controls = {  # forms the rule is documented to read: each must be dropped, kind address
    "ctl-ask-pick-you-up": [("ASSISTANT", "Where should the driver pick you up?"), ("USER", f"{ADDR}."),
                            ("ASSISTANT", "Thanks.")],
    "ctl-pick-me-up-at": [("USER", f"Please pick me up at {ADDR}."), ("ASSISTANT", "Thanks.")],
    "ctl-deliver-1-word": [("USER", f"Please deliver my pizza to {ADDR}."), ("ASSISTANT", "Thanks.")],
    "ctl-agent-pick-you-up": [("USER", "Hi."), ("ASSISTANT", f"Okay, I will pick you up at {ADDR}."), ("USER", "Thanks.")],
    "ctl-ride-from": [("USER", f"I need a ride from {ADDR} to the airport."), ("ASSISTANT", "Thanks.")],
}
dialogues = {**controls}
for k, t in customer.items():
    dialogues[k] = [("USER", t), ("ASSISTANT", "Thanks.")]
for k, t in agent.items():
    dialogues[k] = [("USER", "Hi."), ("ASSISTANT", t), ("USER", "Thanks.")]
for k, t in asks.items():
    dialogues[k] = [("ASSISTANT", t), ("USER", f"{ADDR}."), ("ASSISTANT", "Thanks.")]

tmp = Path(tempfile.mkdtemp(prefix="ce_h1_"))
try:
    path = tmp / "self-dialogs.json"
    path.write_text(json.dumps([{"conversation_id": k, "utterances": [{"speaker": s, "text": t} for s, t in v]}
                                for k, v in dialogues.items()]), encoding="utf-8")
    dropped = []
    kept = [did for did, _ in b.taskmaster_dialogues(path, dropped=dropped)]
finally:
    shutil.rmtree(tmp)

drop = dict(dropped)
assert len(kept) + len(drop) == len(dialogues), "taskmaster_dialogues did not read every dialogue"
bad_controls = [k for k in controls if drop.get(k) != ["address"]]
if bad_controls:
    print(f"PROBE DEFECT: controls not dropped as address: {bad_controls}")
    sys.exit(2)
missed = [k for k in dialogues if k not in controls and k in kept]
read = [k for k in dialogues if k not in controls and k not in kept]
# the PLACE_ASKED view of each ask, as a second check of the module's own pattern
asks_unread = [k for k, t in asks.items() if not b.PLACE_ASKED.search(t)]
for k in missed:
    print(f"  kept: {k}")
for k in read:
    print(f"  dropped: {k} {drop.get(k)}")
print(f"  asks PLACE_ASKED does not read: {len(asks_unread)} of {len(asks)}")
if missed:
    print(f"REPRODUCED: {len(missed)} of {len(dialogues) - len(controls)} made-up address forms are kept "
          f"(controls: {len(controls)} of {len(controls)} dropped as address)")
    sys.exit(1)
print(f"NOT REPRODUCED: all {len(dialogues) - len(controls)} forms dropped")
sys.exit(0)
