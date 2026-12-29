"""H6: phone forms that no rule reads and that the privacy-check report's list of unread forms omits; and the
report's Rule and Address paragraphs do not describe the three newest rules.

python3 -I ce_h6_phone_forms.py <tree root>. Made-up numbers. Calls the real private_data and reads the report.
"""
import sys

sys.dont_write_bytecode = True
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT / "model"))
import build_v9_english as b  # noqa: E402

forms = {"slash-after-cue": "My number is 555/0142.", "unseparated-then-(cell)": "5550142 (cell)",
         "unseparated-then-cell": "5550142 cell", "Number:-unseparated": "Number: 5550142",
         "Contact:-unseparated": "Contact: 5550142"}
controls = {"dash-after-cue": "My number is 555-0142.", "named-after (c873b75)": "5550142 is my cell",
            "my-cell-in-brackets (c873b75)": "5550142 (my cell)", "phone-word-before": "Phone: 5550142"}
bad = [k for k, t in controls.items() if b.private_data(t) != ["phone"]]
if bad:
    print(f"PROBE DEFECT: controls not read as phone: {bad}")
    sys.exit(2)
unread = [k for k, t in forms.items() if b.private_data(t) == []]
report = (ROOT / "model" / "v9-english" / "taskmaster1-privacy-check.md").read_text(encoding="utf-8")
limits = next(line for line in report.split("\n") if line.startswith("- Forms that no rule reads"))
in_list = {"slash": "/" in limits or "slash" in limits.lower(),
           "phone word after an unseparated number": "after the number" in limits or "cell)" in limits,
           "Number:/Contact: before an unseparated number": "Number:" in limits or "Contact:" in limits}
newest = {"NAMED_PHONE_AFTER (c873b75)": any(s in report for s in ("named after", "is my phone number", "NAMED_PHONE_AFTER")),
          "deliver my/our <word> to (51a07cd)": "deliver my" in report or "my/our" in report,
          "your street/full address (429b705)": any(s in report.lower() for s in ("your street address", "full address", "4c24dda"))}
for k in unread:
    print(f"  private_data gives []: {k}")
print(f"  in the report's list of unread forms: {in_list}")
print(f"  the report names the newest rules: {newest}")
title = report.split("\n", 1)[0]
print(f"  report title ends: ...{title[-40:]}")
missing = [k for k, v in in_list.items() if not v]
if unread and missing:
    print(f"REPRODUCED: {len(unread)} of {len(forms)} made-up phone forms give private_data [] (controls: "
          f"{len(controls)} of {len(controls)} phone), none of the {len(missing)} groups in the report's list; "
          f"report names {sum(newest.values())} of 3 newest rules")
    sys.exit(1)
print(f"NOT REPRODUCED: unread={unread} missing_from_list={missing}")
sys.exit(0)
