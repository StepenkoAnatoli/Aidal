"""H1: a domain in a config-tagged fence's value is found by private_data on the raw text, but oasst2_pairs passes
clean()ed text (line breaks gone), so the pair is kept. Usage: python3 -I ce_h1_config_in_pipeline.py MODEL_DIR.
Exit 1: reproduced (the pair is kept); exit 0: the pair is dropped."""
import gzip, json, sys, tempfile, pathlib
sys.path.insert(0, sys.argv[1]); import build_v9_english as b
fails = []
for i, reply in enumerate(["Put this in the config:\n```ini\nhost = db.acme.io\n```\nthen restart the service.",
                           "Use this file:\n```yaml\nhost: db.acme.io # prod\n```\nand reload it.",
                           "Set it up:\n```nginx\nserver_name localhost\n            db.acme.io;\n```\nand reload nginx."]):
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp) / "o.jsonl.gz"
        rows = [dict(message_id="q", parent_id=None, role="prompter", lang="en", synthetic=False, deleted=False,
                     review_result=True, text="How do I point my service at the database host?"),
                dict(message_id=f"a{i}", parent_id="q", role="assistant", lang="en", synthetic=False, deleted=False,
                     review_result=True, rank=0, text=reply)]
        with gzip.open(p, "wt", encoding="utf-8") as f:
            f.write("".join(json.dumps(r) + "\n" for r in rows))
        dropped = []
        kept = list(b.oasst2_pairs(p, dropped=dropped))
        raw = b.private_data(reply)
        print(f"case {i}: private_data(raw)={raw} kept={len(kept)} dropped={dropped}")
        if kept:
            fails.append(i)
print("REPRODUCED" if fails else "NOT REPRODUCED", fails); sys.exit(1 if fails else 0)
