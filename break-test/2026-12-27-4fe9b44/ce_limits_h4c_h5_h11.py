"""CE-LIMITS (break test of Aidal PR #31 at 4fe9b44): forms of a phone number, an email or an address the Taskmaster-1
filter does not read, and whether model/v9-english/taskmaster1-privacy-check.md states each as a limit. H4(c): the
phone word on the line before the number. H5: digits in comma groups, spelled-out digits, a spelled-out email. H11: a
number grouped in thousands, a 4-4 pair that reads as years, or 8 digits that read as a date, after a phone word.
H1(f): a street with no house number. Made-up text only.

  python3 -I ce_limits_h4c_h5_h11.py <tree>/model     (from an empty temporary directory)

The filter keeps these on 4fe9b44 and on the fixed head alike: the fix states them, it does not drop them. Exit 1 and
"REPRODUCED" when a form is kept and the md does not name it; exit 0 and "NOT REPRODUCED (limits stated)" when every
kept form is named there, or when none is kept."""
import importlib.util, json, os, shutil, sys, tempfile

model = os.path.abspath(sys.argv[1])
T = tempfile.mkdtemp()
A, U = "ASSISTANT", "USER"
# (id, turns, the words the md must use for it)
cases = [
    ("h4c-cue-on-line-before", [(A, "Anything else?"), (U, "**Phone:**\n- 555-1234"), (A, "Done.")], "line before"),
    ("h5-comma-groups", [(A, "Anything else?"), (U, "My number is 555, 123, 4567."), (A, "Done.")], "commas"),
    ("h5-spelled-digits", [(A, "Anything else?"), (U, "It is five five five, one two three, four five six seven."),
                           (A, "Done.")], "spelled out"),
    ("h5-spelled-email", [(A, "Anything else?"), (U, "Email me at jane dot doe at gmail dot com."), (A, "Done.")],
     "spelled-out email"),
    ("h11-thousands", [(A, "Anything else?"), (U, "Call me on 12 345 678."), (A, "Done.")], "thousands"),
    ("h11-years", [(A, "Anything else?"), (U, "My mobile is 1987-2034."), (A, "Done.")], "years"),
    ("h11-date", [(A, "Anything else?"), (U, "My number is 20120315."), (A, "Done.")], "date"),
    ("h1f-no-house-number", [(A, "Anything else?"), (U, "I live on Oak Ridge Road."), (A, "Booked.")], "house number"),
]
try:
    shutil.copytree(model, os.path.join(T, "model"), ignore=shutil.ignore_patterns("*.pyc", "__pycache__"))
    sys.path.insert(0, os.path.join(T, "model"))
    spec = importlib.util.spec_from_file_location("b", os.path.join(T, "model", "build_v9_english.py"))
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    md = open(os.path.join(model, "v9-english", "taskmaster1-privacy-check.md"), encoding="utf-8").read()
    limits = md[md.find("## Not checked, and open"):] if "## Not checked, and open" in md else ""
    unstated = []
    for cid, turns, words in cases:
        p = os.path.join(T, "self-dialogs.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump([{"conversation_id": cid, "utterances": [{"speaker": w, "text": t} for w, t in turns]}], f)
        gone = []
        list(b.taskmaster_dialogues(p, dropped=gone))
        stated = words.lower() in limits.lower()
        print(f"{cid}: {'dropped' if gone else 'kept'}; the md's open list names it ({words!r}): {stated}")
        if not gone and not stated:
            unstated.append(cid)
finally:
    shutil.rmtree(T, True)
print(f"REPRODUCED: kept and not stated: {', '.join(unstated)}" if unstated else "NOT REPRODUCED (limits stated)")
sys.exit(1 if unstated else 0)
