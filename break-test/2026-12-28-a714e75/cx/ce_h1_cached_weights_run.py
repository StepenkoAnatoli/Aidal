"""H1: benchmark_embed.cjs sets localModelPath and allowRemoteModels = false but leaves Transformers.js's file cache on
(env.useFSCache, cacheDir <package>/.cache/), and the library looks in that cache before the local folder. So when the
cache holds Xenova/multilingual-e5-small (as general/bakeoff.cjs's download leaves it), the weights that run are the
cache's, while benchmark_semantic.py hashes --models DIR and records that hash.
Probe: DIR holds invented files (as the tests' models_folder makes them, not a model at all); the package's cache holds
the real model. `benchmark_semantic.py embed` (the tree's own CLI, on a scratch copy of the tree beside a scratch copy of
the package) is run three ways: cache + invented DIR; no cache + invented DIR (control: fails); no cache + real DIR
(control: the reference vectors). Needs the copied package (CX_PKG, default $S/cx-work/pkg/node_modules) and the copied
model (CX_MODEL, default $S/cx-work/realmodel). Usage: python3 -I ce_h1_cached_weights_run.py <tree root>"""
import base64, hashlib, json, os, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
from pathlib import Path
tree = Path(sys.argv[1]).resolve()
S = Path(os.environ.get("CX_S", Path(__file__).resolve().parent))  # kept copy: set CX_PKG and CX_MODEL
PKG = Path(os.environ.get("CX_PKG", S / "cx-work/pkg/node_modules"))
MODEL = Path(os.environ.get("CX_MODEL", S / "cx-work/realmodel"))
ID = "Xenova/multilingual-e5-small"
FILES = ("config.json", "tokenizer.json", "tokenizer_config.json", "onnx/model_quantized.onnx")
# made-up texts of 8 words or more
TEXTS = ["The lighthouse keeper painted the iron railings green every spring before the storms arrived",
         "A small bakery on the corner sells rye bread and poppy seed rolls until noon on Saturdays"]

tmp = Path(tempfile.mkdtemp(prefix="cx-h1-"))
try:
    os.environ.update(HOME=str(tmp / "home"), TMPDIR=str(tmp / "t"), XDG_CACHE_HOME=str(tmp / "home/.cache"))
    (tmp / "home").mkdir(); (tmp / "t").mkdir()
    model_dir = tmp / "tree" / "model"
    model_dir.mkdir(parents=True)
    for f in ("benchmark_semantic.py", "benchmark_fingerprints.py", "benchmark_embed.cjs",
              "benchmark-fingerprints.lock.json"):
        shutil.copy(tree / "model" / f, model_dir / f)
    nm = tmp / "tree" / "node_modules"
    nm.mkdir()
    for entry in PKG.iterdir():  # the package's dependencies by link; Transformers.js itself copied, so its cache is ours
        if entry.name != "@huggingface":
            os.symlink(entry, nm / entry.name)
    shutil.copytree(PKG / "@huggingface", nm / "@huggingface", symlinks=True)
    lib = nm / "@huggingface" / "transformers"
    cache = lib / ".cache" / ID
    probe = subprocess.run(["node", "-e", "import('@huggingface/transformers').then(l => console.log(l.env.cacheDir, "
                            "l.env.useFSCache))"], cwd=model_dir, capture_output=True, text=True, timeout=60)
    cache_dir = probe.stdout.split()[0] if probe.returncode == 0 else ""
    assert Path(cache_dir).resolve() == (lib / ".cache").resolve(), f"cacheDir is {probe.stdout!r} {probe.stderr[-300:]}"
    invented = tmp / "invented"
    for rel in FILES:
        p = invented / ID / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"invented stand-in for {rel}\n", encoding="utf-8")
    texts = tmp / "texts.json"
    texts.write_text(json.dumps({"format": "aidal-benchmark-texts/1", "bank_sha256": "0" * 64, "splits": ["dev"],
                                 "texts": [{"id": hashlib.sha256(t.encode()).hexdigest()[:16], "kind": "string",
                                            "words": len(t.split()), "text": t} for t in TEXTS]}), encoding="utf-8")

    def embed(models, name):
        out = tmp / "out" / f"{name}.json"
        out.parent.mkdir(exist_ok=True)
        # -E -s, not -I: run as a script is, with its own folder on sys.path (it imports benchmark_fingerprints)
        got = subprocess.run(["nice", "-n", "19", sys.executable, "-E", "-s", str(model_dir / "benchmark_semantic.py"), "embed",
                              "--texts", str(texts), "--models", str(models), "--out", str(out), "--threads", "1"],
                             capture_output=True, text=True, timeout=240)
        if got.returncode != 0:
            cjs = [l for l in got.stderr.splitlines() if l.startswith("benchmark_embed.cjs:")]
            return None, (cjs[-1][:160] if cjs else "no message from benchmark_embed.cjs: " + got.stderr.strip()[-160:])
        return json.loads(out.read_text(encoding="utf-8")), "ok"

    sys.path.insert(0, str(model_dir))
    import benchmark_semantic as sem
    invented_hash, real_hash = sem.weights_sha256(invented), sem.weights_sha256(MODEL)
    # control 1: no cache, invented DIR -> the invented files are read, and fail
    assert not (lib / ".cache").exists()
    c1, c1_msg = embed(invented, "c1")
    # control 2: no cache, the real model in DIR -> the reference vectors
    c2, c2_msg = embed(MODEL, "c2")
    assert c2 is not None, f"control 2 failed: {c2_msg}"
    # the condition: the real model in the package's cache (where a remote download is kept), invented files in DIR
    for rel in FILES:
        (cache / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(MODEL / ID / rel, cache / rel)
    got, msg = embed(invented, "cached")
    print(f"weights hash of DIR: invented {invented_hash[:12]}, real {real_hash[:12]}; control no cache + invented DIR: "
          f"{'vectors' if c1 else 'failed: ' + c1_msg}; control no cache + real DIR: weights recorded "
          f"{c2['weights_sha256'][:12]}, {c2['count']} vectors")
    if got is None:
        print(f"cache + invented DIR: failed: {msg}")
        print("NOT REPRODUCED: with the model only in the cache and invented files in DIR, embed failed (DIR was read)")
        sys.exit(0)
    same = got["vectors"] == c2["vectors"]
    print(f"cache + invented DIR: embed succeeded, weights recorded {got['weights_sha256'][:12]} (the invented files' "
          f"hash: {got['weights_sha256'] == invented_hash}), vectors identical to the real model's: {same}")
    assert c1 is None and c1_msg.startswith("benchmark_embed.cjs:"), f"control 1: not a failure of the cjs: {c1_msg}"
    if same and got["weights_sha256"] == invented_hash:
        print("REPRODUCED: the cached model ran while the embeddings file records the hash of DIR's files, which are "
              "not a model: the recorded weights are not the weights that ran")
        sys.exit(1)
    print("NOT REPRODUCED")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
