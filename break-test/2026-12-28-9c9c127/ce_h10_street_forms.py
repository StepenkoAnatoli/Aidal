"""H10: STREET misses common US street forms, so an OWN_PLACE cue before them does not help. Usage: <script> <root>"""
import sys
from pathlib import Path
root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "model"))
import build_v9_english as b

calls = {"n": 0}
real = b.STREET
class Spy:
    def finditer(self, text):
        calls["n"] += 1
        return real.finditer(text)
    def search(self, text):
        return real.search(text)
b.STREET = Spy()  # customer_address calls STREET.finditer through the module

groups = {"no street type": ["I live at 1500 Broadway."],
          "four words / Jr. before the type": ["I live at 400 Martin Luther King Jr Blvd."],
          "a type not in the list": ["My address is 12 Rose Walk.", "I live at 8 Elm Row.", "I'm at 3 Main Plaza.",
                                     "I live at 5 Oak Alley.", "My address is 9 Glen Park.", "I'm at 2 Cedar Point."]}
missed = {g: [t for t in ts if not b.customer_address(t) and not b.customer_address(t, asked=True)] for g, ts in groups.items()}
ctrl = b.customer_address("I live at 12 Rose Lane.")
b.STREET = real
assert calls["n"] > 0, "STREET was never scanned"
n = sum(len(v) for v in missed.values()); total = sum(len(v) for v in groups.values())
print(f"missed (even with asked=True): {n}/{total}: {missed}; control 'I live at 12 Rose Lane.': {ctrl}")
if not ctrl:
    print("PROBE DEFECT: the control was not found"); sys.exit(2)
if n:
    print(f"REPRODUCED: {n} of {total} street forms after an own-place cue are not found, even as an answer to a place ask"); sys.exit(1)
print("NOT REPRODUCED"); sys.exit(0)
