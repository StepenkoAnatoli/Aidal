"""H7: two near-identical dialogues whose shared 10-word runs are stock text (in more than COMMON records) are not
joined, while DATA_NOTICE.md says near-duplicates (at least half of the shorter one's 10-word runs shared) go to the
same side. Exit 1: reproduced (apart, and the notice states no exception); exit 0 otherwise."""
import sys, pathlib; sys.path.insert(0, sys.argv[1]); import build_v9_english as b
stock = [" ".join(f"s{k}w{j}" for j in range(10)) for k in range(6)]
rows = [dict(id="A", group="A", source="t", text=". ".join(stock) + ". alpha one two"),
        dict(id="B", group="B", source="t", text=". ".join(stock) + ". beta three four")]
rows += [dict(id=f"f{i}", group=f"f{i}", source="t", text=". ".join(stock) + ". " + " ".join(f"u{i}v{j}" for j in range(200)))
         for i in range(101)]
units = b._holdout_units(rows)
where = {r["id"]: n for n, u in enumerate(units) for r in u}
apart = where["A"] != where["B"]
notice = (pathlib.Path(sys.argv[1]) / "DATA_NOTICE.md").read_text(encoding="utf-8")
line = next(l for l in notice.splitlines() if "near-duplicates" in l)
states = str(b.COMMON) in line or "stock" in line
print("A and B apart:", apart, "| notice states the exception:", states)
bad = apart and not states
print("REPRODUCED" if bad else "NOT REPRODUCED"); sys.exit(1 if bad else 0)
