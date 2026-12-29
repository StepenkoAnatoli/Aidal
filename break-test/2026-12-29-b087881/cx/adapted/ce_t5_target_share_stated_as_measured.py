"""T5 (copy fitted to the fix): HEBREW_FERTILITY.md states the target he-IL share (the mix's name) as the share the
mixes have.

Usage: python3 -I ce_t5_target_share_stated_as_measured.py TREE_ROOT

Why a copy: the original finds each named sentence by its wording at b087881 and asserts it is there once, so any
rewording of those sentences, the fix included, makes it fail its own assertion (exit 1) rather than report. This copy
finds the three passages by anchors the fix leaves in place (the summary bullets "Every `mix` candidate" and "What
Hebrew costs English", and the `mix-heS-vN` item under "Tokenizers") and checks what they say about the shares. On
b087881 it gives the same verdict as the original, for the same three places.

Reads model/HEBREW_FERTILITY.md and model/hebrew/fertility.json only (no MASSIVE file). It prints line numbers, the
shares and what each passage was found to say, no other document text and no utterance (fertility.json holds none).

REPRODUCED (exit 1): a named passage still has its b087881 wording, or states the shares without calling them the
target; or, for the two passages that give the mixes' share of the training characters (the summary's "Every `mix`
candidate" and the `mix-heS-vN` item), does not also give every recorded mix share as the report's tables print it
(one decimal). NOT REPRODUCED (exit 0): each passage calls the shares the target, and the two give the recorded shares.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
DOC = ROOT / "model" / "HEBREW_FERTILITY.md"
RESULT = ROOT / "model" / "hebrew" / "fertility.json"

# (the reviewer's line at b087881, the passage's first line, the b087881 wording, whether the passage must also give
# the recorded shares)
NAMED = [(16, r"^- \*\*Every `mix` candidate\*\*",
          r"in which he-IL's train split is 10%, 25% or 50% of the training characters", True),
         (75, r"^   - `mix-heS-vN`:", r"he-IL utterances are S% of the training characters", True),
         (22, r"^- \*\*What Hebrew costs English\*\*", r"\+2\.9% to \+8\.0% at 50%\.", False)]


def passage(lines, start):
    """The lines of the list item that starts at index start: up to the next item of the same or a shallower level,
    or a blank line."""
    indent = len(lines[start]) - len(lines[start].lstrip())
    end = start + 1
    while end < len(lines) and lines[end].strip() and not (
            lines[end].lstrip().startswith("- ") and len(lines[end]) - len(lines[end].lstrip()) <= indent):
        end += 1
    return " ".join(line.strip() for line in lines[start:end])


def main():
    lines = DOC.read_text(encoding="utf-8").splitlines()
    toks = json.loads(RESULT.read_text(encoding="utf-8"))["tokenizers"]
    recorded = {}
    for s in (10, 25, 50):
        mixes = {n: r for n, r in toks.items() if n.startswith(f"mix-he{s}-v")}
        assert len(mixes) == 4, f"{len(mixes)} mix-he{s} records"
        recorded[s] = sorted({r["hebrew_share"] for r in mixes.values()})
    printed = {s: sorted({f"{100 * v:.1f}%" for v in recorded[s]}) for s in recorded}
    wrong = []
    for want, anchor, old, measured in NAMED:
        found = [i for i, line in enumerate(lines) if re.search(anchor, line)]
        assert len(found) == 1, f"the passage the reviewer gives for line {want} is found at {[i + 1 for i in found]}"
        text = passage(lines, found[0])
        has_old = bool(re.search(old, text))
        target = bool(re.search(r"\btarget", text, re.I))
        given = {p: p in text for s in sorted(printed) for p in printed[s]}
        ok = not has_old and target and (not measured or all(given.values()))
        print(f"line {found[0] + 1} (reviewer: {want}): b087881 wording {'present' if has_old else 'absent'}; "
              f"calls the shares the target: {target}"
              + (f"; recorded shares as the tables print them, given: {given}" if measured else "")
              + f": {'matches' if ok else 'DIFFERS'}")
        if not ok:
            wrong.append(f"line {found[0] + 1}")
    print(f"recorded mix hebrew_share: {recorded}")
    if wrong:
        print(f"REPRODUCED: the report states a share the mix does not have at {', '.join(wrong)} "
              f"(recorded mix-he50 hebrew_share {recorded[50]})")
        return 1
    print(f"NOT REPRODUCED: every named passage calls 10%, 25% and 50% the target, and the two that give the mixes' "
          f"share give the recorded {', '.join(p for s in sorted(printed) for p in printed[s])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
