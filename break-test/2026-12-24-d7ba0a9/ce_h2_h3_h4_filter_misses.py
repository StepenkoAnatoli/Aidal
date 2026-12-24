"""H2 (phones touching a letter, underscores, Unicode dashes), H3 (a backtick used as an apostrophe hides prose),
H4 (internationalised domains and emails): private_data on the text oasst2_pairs passes finds nothing.
Prints one line per case; exit 1 if any case is missed."""
import sys; sys.path.insert(0, sys.argv[1]); import build_v9_english as b
cases = {"H2": ["Call me at (555) 123-4567x89", "my cell 555-123-4567ext.12", "phone 555_123_4567",
                "Call: 555\u2013123\u20134567", "Mob.0412345678"],
         "H3": ["it`s nice, visit acme.io, isn`t it", "a ``` b visit acme.io ok"],
         "H4": ["mail anna@m\u00fcnchen.de", "visit m\u00fcnchen.de", "visit caf\u00e9.fr", "visit example.\u0440\u0444"]}
missed = []
for h, texts in cases.items():
    for t in texts:
        got = b.private_data(b.clean(t)); print(h, repr(t), got)
        if not got: missed.append((h, t))
print("REPRODUCED" if missed else "NOT REPRODUCED", len(missed), "missed"); sys.exit(1 if missed else 0)
