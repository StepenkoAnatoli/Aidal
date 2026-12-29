"""T5: HEBREW_FERTILITY.md states the target he-IL share (the mix's name) as the share the mixes have.

Usage: python3 -I ce_t5_target_share_stated_as_measured.py TREE_ROOT

Reads model/HEBREW_FERTILITY.md and model/hebrew/fertility.json only (no MASSIVE file). For each sentence the
reviewer names it prints the line number and the shares the sentence states, against the hebrew_share that
fertility.json records for every mix-heS-* record, and the exact share from the record's character counts. It prints
no document text beyond the share figures, and no utterance (fertility.json holds none).

REPRODUCED (exit 1): a named sentence states a share S% as what the mix is, while the recorded share, printed to one
decimal as the report's tables print it, is not S.0%. NOT REPRODUCED (exit 0): every stated share matches.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
DOC = ROOT / "model" / "HEBREW_FERTILITY.md"
RESULT = ROOT / "model" / "hebrew" / "fertility.json"

# (the reviewer's line, a pattern that finds the sentence, the shares it states as the mix's share)
NAMED = [(16, r"he-IL's train split is 10%, 25% or 50% of the training characters", (10, 25, 50)),
         (75, r"he-IL utterances are S% of the training characters", (10, 25, 50)),  # S, for every mix
         (22, r"\+2\.9% to \+8\.0% at 50%", (50,))]


def main():
    lines = DOC.read_text(encoding="utf-8").splitlines()
    toks = json.loads(RESULT.read_text(encoding="utf-8"))["tokenizers"]
    recorded, exact = {}, {}
    for s in (10, 25, 50):
        mixes = {n: r for n, r in toks.items() if n.startswith(f"mix-he{s}-v")}
        assert len(mixes) == 4, f"{len(mixes)} mix-he{s} records"
        recorded[s] = sorted({r["hebrew_share"] for r in mixes.values()})
        exact[s] = sorted({round(r["hebrew_characters"] / (r["hebrew_characters"] + r["english_characters"]), 6)
                           for r in mixes.values()})
    wrong = []
    for want, pattern, shares in NAMED:
        found = [i + 1 for i, line in enumerate(lines) if re.search(pattern, line)]
        assert len(found) == 1, f"the sentence the reviewer gives for line {want} is found at {found}"
        no = found[0]
        for s in shares:
            ok = all(f"{100 * v:.1f}" == f"{s:.1f}" for v in recorded[s])
            print(f"line {no} (reviewer: {want}) states {s}%: recorded hebrew_share {recorded[s]}, exact {exact[s]},"
                  f" as the tables print it {sorted({f'{100 * v:.1f}%' for v in recorded[s]})}: "
                  f"{'matches' if ok else 'DIFFERS'}")
            if not ok:
                wrong.append(f"line {no} {s}%")
    table_rows = [i + 1 for i, line in enumerate(lines) if re.match(r"\| mix-he50-v\d+ \|", line)]
    print(f"mix-he50 table rows: {len(table_rows)}, printing 49.7%: "
          f"{sum('| 49.7% |' in lines[i - 1] for i in table_rows)}")
    if wrong:
        print(f"REPRODUCED: the report states a share the mix does not have at {', '.join(wrong)} "
              f"(recorded mix-he50 hebrew_share {recorded[50]})")
        return 1
    print("NOT REPRODUCED: every stated share matches the recorded one at the tables' precision")
    return 0


if __name__ == "__main__":
    sys.exit(main())
