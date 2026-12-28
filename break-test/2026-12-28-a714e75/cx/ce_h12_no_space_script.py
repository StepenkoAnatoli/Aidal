"""H12: a corpus string in a script written without spaces (Chinese, Japanese, Thai) is one whitespace token, so
record_windows gives it no window and the semantic layer never scores it; the Limits say only that text in another
script "can score lower". Usage: python3 -I ce_h12_no_space_script.py <tree root>"""
import shutil, sys, tempfile
sys.dont_write_bytecode = True  # nothing written into the tree under test
from pathlib import Path
tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree / "model"))
import benchmark_semantic as sem  # noqa: E402
from test_benchmark_fingerprints import records  # noqa: E402
from test_benchmark_semantic import embeddings  # noqa: E402

# made-up text: 300 CJK ideographs from a fixed range (no meaning intended), and 200 Thai letters
cjk = "".join(chr(0x4E00 + (i * 37) % 2000) for i in range(300)) + "。"
thai = "".join(chr(0x0E01 + (i * 7) % 46) for i in range(200))
spaced = " ".join(cjk[:300])  # control: the same characters with spaces between them


class Count:
    def __init__(self):
        self.texts = 0

    def best(self, texts):
        self.texts += len(texts)
        return [(0.5, 0) for _ in texts]


tmp = Path(tempfile.mkdtemp(prefix="cx-h12-"))
try:
    got = {name: len(sem.record_windows({"text": t})) for name, t in (("cjk", cjk), ("thai", thai), ("spaced", spaced))}
    corpus = records(tmp, [{"text": cjk}, {"text": thai}, {"text": spaced}])
    emb = embeddings(tmp)
    desc, _, sha = sem.load_embeddings(emb)
    c = Count()
    report = sem.scan(corpus, desc, sha, c, 0.0, desc["weights_sha256"])  # threshold 0: any scored record is flagged
    flagged = sorted(m["line"] for m in report["flagged"])
    limits = (tree / "model" / "BENCHMARK_FINGERPRINTS.md").read_text(encoding="utf-8").split("## Limits", 1)[1].split("\n## ", 1)[0]
    says = [w for w in ("not scored", "no window", "without spaces", "not embedded") if w in limits]
    print(f"windows: {got}; scan at threshold 0: records {report['records']}, windows scored {report['windows']}, "
          f"flagged lines {flagged}; Limits mention: {says or 'none of the terms'}; 'another script' in Limits: "
          f"{'another script' in limits}")
    assert got["spaced"] > 0 and 3 in flagged, "control: spaced text was not windowed and scored"
    if got["cjk"] == 0 and got["thai"] == 0 and 1 not in flagged and 2 not in flagged:
        print("REPRODUCED: 300 CJK / 200 Thai characters without spaces give 0 windows and are never scored "
              "(even at threshold 0); the Limits say only 'can score lower'")
        sys.exit(1)
    print("NOT REPRODUCED: text without spaces is windowed and scored")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
