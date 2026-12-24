"""H6: sample_arms' docstring says "The same seed gives the same holdout and arms, whatever the other mixes are".
With the default budget, the 80/20 arm changes when 60/40 is not passed. Exit 1: reproduced (docstring still says it
and the arm differs); exit 0: the arm is the same, or the docstring no longer claims it for the default budget."""
import sys; sys.path.insert(0, sys.argv[1]); import build_v9_english as b
recs = [dict(id=f"tm:{i}", source="taskmaster1-v9", group=f"tm:{i}", text=" ".join(f"w{i}x{j}" for j in range(20)))
        for i in range(50)]
recs += [dict(id=f"gb:{k}:{j}", source="gutenberg-v9", group=f"gb:{k}", text=" ".join(f"b{k}y{j}z{n}" for n in range(50)))
         for k in range(40) for j in range(40)]
count = lambda r: len(r["text"].split())
both = b.sample_arms(recs, count, mixes=((0.8, 0.2), (0.6, 0.4)))
alone = b.sample_arms(recs, count, mixes=((0.8, 0.2),))
same_hold = [r["id"] for r in both["holdout"]] == [r["id"] for r in alone["holdout"]]
same_arm = [r["id"] for r in both["arms"]["80-20"]] == [r["id"] for r in alone["arms"]["80-20"]]
claims = "whatever the other mixes are" in b.sample_arms.__doc__ and "budget" not in b.sample_arms.__doc__.split("whatever the other mixes are")[0][-80:]
print("holdout same:", same_hold, "80-20 arm same:", same_arm, "budgets:", both["report"]["budget_tokens"], alone["report"]["budget_tokens"], "docstring claims it:", claims)
bad = (not same_arm) and claims
print("REPRODUCED" if bad else "NOT REPRODUCED"); sys.exit(1 if bad else 0)
