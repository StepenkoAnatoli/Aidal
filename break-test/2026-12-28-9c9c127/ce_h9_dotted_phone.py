"""H9: a 7-digit phone written 555.1234 is read as a decimal, even after a phone cue or in answer to an ask.
Usage: <script> <root>"""
import sys
from pathlib import Path
root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "model"))
import build_v9_english as b

calls = {"n": 0}
real = b._short_phone
def spy(*a, **k):
    calls["n"] += 1
    return real(*a, **k)
b._short_phone = spy

probe = {"Call me at 555.1234.": b.private_data("Call me at 555.1234."),
         "It's 555.1234. (asked)": b.private_data("It's 555.1234.", phone_asked=True),
         "My cell is 555.1234.": b.private_data("My cell is 555.1234.")}
before = calls["n"]
ctrl = {"Call me at 555-1234.": b.private_data("Call me at 555-1234."),
        "Call me at 555.123.4567.": b.private_data("Call me at 555.123.4567.")}
print(f"probe: {probe}; _short_phone calls during the probe: {before}")
print(f"controls: {ctrl}")
if ctrl != {"Call me at 555-1234.": ["phone"], "Call me at 555.123.4567.": ["phone"]} or calls["n"] == 0:
    print("PROBE DEFECT: a control was not found, or the phone path never ran"); sys.exit(2)
if all(v == [] for v in probe.values()):
    print("REPRODUCED: 555.1234 after 'Call me at', 'My cell is', or in answer to a phone ask gives no kind "
          "(skipped as a decimal before _short_phone is called)"); sys.exit(1)
print("NOT REPRODUCED"); sys.exit(0)
