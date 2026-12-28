"""Apply H3's regressions A and B to scratch copies of <tree>/model and run the named tests in each, one process per
regression. Usage: python3 -I h3_regressions.py <tree root>"""
import shutil, subprocess, sys, tempfile
from pathlib import Path
tree = Path(sys.argv[1]).resolve()
A = ("model = NodeModel(models, embeddings=embeddings, threads=threads, expect_sha256=emb_sha256)",
     "model = NodeModel(models, embeddings=embeddings, threads=threads)")
B = ('+ (["--embeddings-sha256", expect_sha256] if expect_sha256 else [])', "+ []")
TESTS = ["test_benchmark_semantic.ReportAndPin.test_an_embeddings_file_swapped_after_its_check_is_not_scored_against",
         "test_benchmark_semantic.ReportAndPin.test_the_scan_gives_benchmark_embed_the_hash_it_checked",
         "test_benchmark_semantic.ReportAndPin.test_the_scan_gives_the_record_and_the_queue"]
work = Path(tempfile.mkdtemp(prefix="h3-reg-"))
bad = 0
try:
    for name, change in (("HEAD", None), ("A", A), ("B", B)):
        copy = work / name / "model"
        shutil.copytree(tree / "model", copy, ignore=shutil.ignore_patterns("__pycache__", "*.ipynb", "v9-english",
                                                                            "eval", "review"))
        if change:
            p = copy / "benchmark_semantic.py"
            s = p.read_text(encoding="utf-8")
            assert s.count(change[0]) == 1, name
            p.write_text(s.replace(change[0], change[1]), encoding="utf-8")
        for t in TESTS:
            got = subprocess.run([sys.executable, "-B", "-m", "unittest", t], cwd=copy, capture_output=True, text=True)
            last = got.stderr.strip().splitlines()[-1]
            print(f"{name:4} {t.split('.')[-1]}: {last}")
            if (name == "HEAD") != (got.returncode == 0):
                bad += 1 if name == "HEAD" else 0
finally:
    shutil.rmtree(work, ignore_errors=True)
