"""H5: the q8 model quantizes activations dynamically (DynamicQuantizeLinear: one scale per input tensor, so per
batch, padding included), and benchmark_embed.cjs embeds a batch padded to its longest window. A window's score then
depends on the windows batched with it: the calibration scored planted records in the planted subset, run-file scores a
record among its corpus neighbours (64 windows a batch). Probe with the real model through the tree's NodeModel (one
thread): made-up windows scored against a made-up benchmark vector alone, in a batch of 64 ordinary windows, and in a
batch of 64 that holds one long window of rare tokens; control: the same batch twice must give the same bytes.
Needs CX_PKG (default $S/cx-work/pkg/node_modules) and CX_MODEL (default $S/cx-work/realmodel).
Usage: python3 -I ce_h5_batch_context.py <tree root>"""
import array, os, random, shutil, sys, tempfile
sys.dont_write_bytecode = True
from pathlib import Path
tree = Path(sys.argv[1]).resolve()
S = Path(os.environ.get("CX_S", Path(__file__).resolve().parent))  # kept copy: set CX_PKG and CX_MODEL
PKG = Path(os.environ.get("CX_PKG", S / "cx-work/pkg/node_modules"))
MODEL = Path(os.environ.get("CX_MODEL", S / "cx-work/realmodel"))

rng = random.Random(5)
VOCAB = ("harbour lantern orchard ledger parcel invoice ferry quarry meadow chapel bakery market window river shop "
         "street office valve clinic refund order delivery address friday morning evening customer team manager "
         "booking ticket seat price week month the a of to and in on for with at by from is was will can").split()


def window(n=32):
    return " ".join(rng.choice(VOCAB) for _ in range(n))


targets = [window() for _ in range(4)]  # the windows whose scores are compared
bench = window()  # a made-up "benchmark" window
ordinary = [window() for _ in range(60)]
rare = " ".join("x%08x%s" % (rng.getrandbits(32), chr(0x4E00 + rng.randrange(2000))) for _ in range(32))  # 32 words, many tokens

tmp = Path(tempfile.mkdtemp(prefix="cx-h5-"))
try:
    os.environ.update(HOME=str(tmp), TMPDIR=str(tmp))
    model_dir = tmp / "tree" / "model"
    model_dir.mkdir(parents=True)
    for f in ("benchmark_semantic.py", "benchmark_fingerprints.py", "benchmark_embed.cjs", "benchmark-fingerprints.lock.json"):
        shutil.copy(tree / "model" / f, model_dir / f)
    os.symlink(PKG, tmp / "tree" / "node_modules")
    sys.path.insert(0, str(model_dir))
    import benchmark_semantic as sem
    assert sem.HERE == model_dir.resolve()
    assert sem.weights_sha256(MODEL)[:12] == "3efc0b214012", "not the pinned model's files"
    m = sem.NodeModel(MODEL, threads=1)
    try:
        def vecs(texts):
            out = []
            for b in m.embed(texts):
                a = array.array("f"); a.frombytes(b); out.append(a)
            return out

        cos = lambda u, v: sum(x * y for x, y in zip(u, v))  # noqa: E731
        b = vecs([bench])[0]
        alone = [cos(vecs([t])[0], b) for t in targets]
        batch1 = targets + ordinary  # 64 windows
        v1 = vecs(batch1)
        v1_again = vecs(batch1)
        deterministic = all(x.tobytes() == y.tobytes() for x, y in zip(v1, v1_again))
        in_ordinary = [cos(v, b) for v in v1[:4]]
        batch2 = targets + ordinary[:59] + [rare]  # 64 windows, one of them long
        in_rare = [cos(v, b) for v in vecs(batch2)[:4]]
    finally:
        m.close()
    d1 = max(abs(x - y) for x, y in zip(alone, in_ordinary))
    d2 = max(abs(x - y) for x, y in zip(alone, in_rare))
    d3 = max(abs(x - y) for x, y in zip(in_ordinary, in_rare))
    print(f"same batch twice gives the same bytes: {deterministic}; scores alone {[round(x, 5) for x in alone]}; in 64 "
          f"ordinary {[round(x, 5) for x in in_ordinary]}; in 64 with one long window {[round(x, 5) for x in in_rare]}")
    print(f"largest change of a window's score: alone vs ordinary batch {d1:.6f}; alone vs batch with a long window "
          f"{d2:.6f}; ordinary vs long-window batch {d3:.6f}")
    assert deterministic, "PROBE DEFECT: the same batch does not give the same vectors"
    if max(d1, d2, d3) >= 5e-5:
        print(f"REPRODUCED: the same window scores up to {max(d1, d2, d3):.5f} apart in different batch contexts "
              "(the scores are reported to 4 decimals; a record that close to the threshold moves across it)")
        sys.exit(1)
    print(f"NOT REPRODUCED: batch context changes a score by at most {max(d1, d2, d3):.2e}")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
    assert not (PKG / "@huggingface/transformers/.cache").exists(), "the package copy gained a cache"
