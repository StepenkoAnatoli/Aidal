"""CE-H1-H3-H4 (break test of Aidal PR #31 at 4fe9b44): the Taskmaster-1 privacy filter on made-up dialogues (no dataset
text). H1: a customer's own street address given with the curly apostrophe, "we live", "staying at", a Circle, a house
number with a letter, given back by the agent, or in answer to "where should we pick you up?". H3: a 7-digit phone in
answer to a turn that asks for a phone. H4: a no-break space or a double space, which clean() makes one space in the
record that trains. Controls, kept on every tree: a business's address, a destination, a short number with no cue.

  python3 -I ce_h1_h3_h4_filter.py <tree>/model     (from an empty temporary directory)

Exit 1 and "REPRODUCED" when the filter keeps a dialogue the claim says it drops; exit 0 and "NOT REPRODUCED" when it
drops them all. Exit 2 when a control is dropped (the filter is wider than it says)."""
import importlib.util, json, os, shutil, sys, tempfile

model = os.path.abspath(sys.argv[1])
T = tempfile.mkdtemp()
try:
    shutil.copytree(model, os.path.join(T, "model"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
    sys.path.insert(0, os.path.join(T, "model"))
    spec = importlib.util.spec_from_file_location("b", os.path.join(T, "model", "build_v9_english.py"))
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    A, U = "ASSISTANT", "USER"
    cases = [
        ("h1-curly", [(A, "Anything else?"), (U, "I\u2019m at 412 Oak Ridge Road."), (A, "Booked.")], "drop"),
        ("h1-we-live", [(A, "Where to?"), (U, "We live at 412 Oak Ridge Road, so start there."), (A, "Booked.")], "drop"),
        ("h1-staying", [(A, "Where to?"), (U, "I'm staying at 412 Oak Ridge Road."), (A, "Booked.")], "drop"),
        ("h1-circle", [(A, "Where to?"), (U, "I live at 23 Maple Circle."), (A, "Booked.")], "drop"),
        ("h1-12b", [(A, "Anything else?"), (U, "Deliver to 12B Oak Road."), (A, "Booked.")], "drop"),
        ("h1-agent", [(U, "Book me a ride."), (A, "I'll have the car pick you up at 412 Oak Ridge Road."), (U, "Thanks.")], "drop"),
        ("h1-answer", [(A, "Where should the driver pick you up?"), (U, "412 Oak Ridge Road, please."), (A, "Booked.")], "drop"),
        ("h3-other-turn", [(A, "What phone number should I put the booking under?"), (U, "It's 555-1234."), (A, "Done.")], "drop"),
        ("h4-nbsp", [(A, "Anything else?"), (U, "Call me on 555\u00a0123\u00a04567 please"), (A, "Done.")], "drop"),
        ("h4-double", [(A, "Anything else?"), (U, "Hi, I'm  at 412 Oak Ridge Road."), (A, "Booked.")], "drop"),
        ("control-business", [(U, "Is the cafe open?"), (A, "Yes, it is at 412 Oak Ridge Road."), (U, "Thanks.")], "keep"),
        ("control-destination", [(A, "Where are you headed?"), (U, "To 412 Oak Ridge Road."), (A, "Booked.")], "keep"),
        ("control-count", [(A, "How many people?"), (U, "It's 555-1234."), (A, "Done.")], "keep"),
    ]
    missed, wide = [], []
    for cid, turns, want in cases:
        p = os.path.join(T, "self-dialogs.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump([{"conversation_id": cid, "utterances": [{"speaker": w, "text": t} for w, t in turns]}], f)
        gone = []
        list(b.taskmaster_dialogues(p, dropped=gone))
        got = "drop" if gone else "keep"
        print(f"{cid}: want {want}, got {got}{' ' + ','.join(gone[0][1]) if gone else ''}")
        if got != want:
            (missed if want == "drop" else wide).append(cid)
finally:
    shutil.rmtree(T, True)
if wide:
    print("CONTROL DROPPED:", ", ".join(wide))
    sys.exit(2)
print(f"REPRODUCED: kept {', '.join(missed)}" if missed else "NOT REPRODUCED")
sys.exit(1 if missed else 0)
