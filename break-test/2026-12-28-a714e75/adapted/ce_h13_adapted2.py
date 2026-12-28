"""H13: a corpus record holding an escaped lone surrogate (which json.loads accepts) stops the semantic scan with
UnicodeEncodeError when NodeModel writes the window to the child's stdin (text mode, UTF-8, ensure_ascii=False); the
fingerprint layer reads the same corpus. The real NodeModel class runs, through check_corpus (run-file's path); only
the child process it starts is replaced by a small responder (subprocess.Popen patched, the same keyword arguments).
Usage: python3 -I ce_h13_lone_surrogate.py <tree root>"""
import json, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True  # nothing written into the tree under test
from pathlib import Path
from unittest.mock import patch
tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree / "model"))
import benchmark_fingerprints as bf  # noqa: E402
import benchmark_semantic as sem  # noqa: E402
from test_benchmark_fingerprints import BENCH_TEXT, fingerprint_file  # noqa: E402
from test_benchmark_semantic import embeddings  # noqa: E402

RESPONDER = ("import json, sys\n"  # adapted to H7: first the line that names the runtime the tests' files record
             "print(json.dumps({'runtime': {'transformers_js_version': '0.0.0-stand-in', "
             "'onnxruntime_node_version': '0.0.0-stand-in'}}), flush=True)\n"
             "for line in sys.stdin:\n"
             "    n = len(json.loads(line)['texts'])\n"
             "    print(json.dumps({'scores': [0.1] * n, 'index': [0] * n}), flush=True)\n")
real_popen = subprocess.Popen
started = []


def popen(cmd, **kw):  # the child NodeModel starts, with NodeModel's own stdin/stdout settings
    started.append(cmd)
    assert "benchmark_embed.cjs" in cmd[1] and kw.get("text") and kw.get("encoding") == "utf-8"
    return real_popen([sys.executable, "-I", "-c", RESPONDER], **kw)


def run(corpus_text, tmp):
    corpus = tmp / "corpus.records.jsonl"
    corpus.write_text(corpus_text, encoding="utf-8")
    emb = embeddings(tmp)
    fp = bf.load(fingerprint_file(tmp, texts=(BENCH_TEXT,)))
    exact = bf.scan(corpus, fp)  # the fingerprint layer on the same bytes
    with patch.object(sem.subprocess, "Popen", popen), patch.object(sem.shutil, "which", lambda n: "node"):
        try:
            record, _ = sem.check_corpus(corpus, emb, tmp / "models", bf.sha256_file(corpus), "0" * 64, benchmark_commit="0" * 40)
            return exact["records"], f"scanned {record['records']} records, {record['windows']} windows"
        except UnicodeEncodeError as e:
            return exact["records"], f"UnicodeEncodeError ({e.reason})"


words = " ".join(f"word{i}" for i in range(12))
outcomes = {}
for name, esc in (("lone", "\\ud83d"), ("pair", "\\ud83d\\ude00")):  # the control: a whole surrogate pair (an emoji)
    tmp = Path(tempfile.mkdtemp(prefix="cx-h13-"))
    try:
        line = '{"id": "x:1", "source": "test:toy", "text": "' + words + " end" + esc + '"}\n'
        assert isinstance(json.loads(line)["text"], str)
        outcomes[name] = run(line, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
print(f"fingerprint layer records read / semantic outcome: lone surrogate {outcomes['lone']}; pair {outcomes['pair']}; "
      f"children started {len(started)}")
assert outcomes["pair"][1].startswith("scanned") and len(started) == 2, "control: the pair was not scanned"
if outcomes["lone"][1].startswith("UnicodeEncodeError") and outcomes["lone"][0] == 1:
    print("REPRODUCED: one escaped lone surrogate stops run-file's semantic scan with UnicodeEncodeError (a traceback); "
          "the fingerprint layer read the same record")
    sys.exit(1)
print("NOT REPRODUCED: the lone surrogate was scanned")
