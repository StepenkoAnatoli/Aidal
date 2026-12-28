"""H14: if the model gives a NaN vector for a window, benchmark_embed.cjs's best() keeps top = -2, at = -1 (NaN > top is
false) and answers that as a score, and benchmark_semantic's scan reports the record as no match, silently. A stub
'@huggingface/transformers' package (a pipeline giving NaN, or a finite vector for the control) in a scratch folder
beside a copy of the tree's benchmark_embed.cjs; the real NodeModel runs it (subprocess.Popen patched to point at the
copy, the same keyword arguments). Usage: python3 -I ce_h14_nan_vector.py <tree root>"""
import array, base64, json, math, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
from pathlib import Path
from unittest.mock import patch
tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree / "model"))
import benchmark_semantic as sem  # noqa: E402
from test_benchmark_fingerprints import records  # noqa: E402
from test_benchmark_semantic import embeddings  # noqa: E402

STUB = """export const env = { version: '0.0.0-stub', backends: { onnx: { versions: { node: '0.0.0-stub' } } } };
const FILL = %s;
export async function pipeline() {
  return async (texts) => ({ dims: [texts.length, 64], data: new Float32Array(texts.length * 64).fill(FILL) });
}
"""
real_popen = subprocess.Popen


def run(fill):
    tmp = Path(tempfile.mkdtemp(prefix="cx-h14-"))
    try:
        pkg = tmp / "node_modules" / "@huggingface" / "transformers"
        pkg.mkdir(parents=True)
        (pkg / "package.json").write_text(json.dumps({"name": "@huggingface/transformers", "version": "0.0.0-stub",
                                                      "type": "module", "main": "index.js"}), encoding="utf-8")
        (pkg / "index.js").write_text(STUB % fill, encoding="utf-8")
        cjs = tmp / "benchmark_embed.cjs"
        shutil.copy(tree / "model" / "benchmark_embed.cjs", cjs)
        emb = embeddings(tmp)  # 64 dimensions, stand-in vectors of invented texts
        desc, _, sha = sem.load_embeddings(emb)
        started = []

        def popen(cmd, **kw):
            assert cmd[1].endswith("benchmark_embed.cjs") and "score" in cmd
            started.append(cmd)
            return real_popen([cmd[0], str(cjs)] + cmd[2:], **kw)

        corpus = records(tmp, [{"text": "one two three four five six seven eight nine ten eleven twelve"}])
        with patch.object(sem.subprocess, "Popen", popen):
            model = sem.NodeModel(tmp / "models", embeddings=emb, expect_sha256=sha)
            try:
                raw = model.best(["one two three four five six seven eight nine ten"])
                report = sem.scan(corpus, desc, sha, model, 0.0, desc["weights_sha256"])  # threshold 0
            finally:
                model.close()
        assert started, "the cjs copy was not started"
        return raw, report["windows"], len(report["flagged"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


nan = run("NaN")
fin = run(str(1 / math.sqrt(64)))  # control: a finite unit vector
print(f"NaN vectors: best() answered {nan[0]}, scan windows {nan[1]}, flagged at threshold 0: {nan[2]}; finite control: "
      f"best() {[(round(s, 4), i) for s, i in fin[0]]}, windows {fin[1]}, flagged {fin[2]}")
assert fin[1] >= 1 and fin[0][0][1] >= 0, "control: a finite vector was not scored"
if nan[0][0] == (-2, -1) and nan[1] >= 1 and nan[2] == 0:
    print("REPRODUCED: a NaN vector is answered as score -2 at index -1 and the record is reported as no match "
          "(not flagged even at threshold 0), with no error")
    sys.exit(1)
print("NOT REPRODUCED: a NaN vector stopped the scan")
