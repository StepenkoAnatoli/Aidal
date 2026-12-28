"""H2: benchmark text found only in a rendered prompt (the exact layer fingerprints prompts) is outside the paraphrase
canaries (made of bank strings) and the semantic layer (the texts file holds kinds "string" and "item" only), so a
paraphrase of it passes every layer; the Limits section does not say so. Made-up texts and the tests' stand-in model.
Usage: python3 -I ce_h2_prompt_only_paraphrase.py <tree root>"""
import json, shutil, sys, tempfile
sys.dont_write_bytecode = True  # nothing written into the tree under test
from pathlib import Path
tree = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(tree / "model"))
import benchmark_attacks as attacks  # noqa: E402
import benchmark_fingerprints as bf  # noqa: E402
import benchmark_semantic as sem  # noqa: E402
from test_benchmark_fingerprints import CLEAN, LONG_TEXT, fingerprint_file, records  # noqa: E402
from test_benchmark_semantic import OTHER_BENCH, StandIn, embeddings  # noqa: E402

# a made-up "rendered prompt" text that no bank string holds (an environment episode's later turn, say)
PROMPT = "Tell the customer that the refund for order 4471 will be sent before Friday and confirm the delivery address today"
para = attacks.paraphrase(PROMPT)
assert not set(bf.runs(bf.words(para))) & set(bf.runs(bf.words(PROMPT))), "the paraphrase kept an 8-word run"


def layers(tmp, embedded):
    """(exact matches, short-review entries, semantic flagged lines) for a corpus: clean records, the paraphrased
    prompt (line 4) and a paraphrased bank string (line 5, the control)."""
    fp = bf.load(fingerprint_file(tmp, texts=(OTHER_BENCH, LONG_TEXT, PROMPT)))  # prompts are fingerprinted exactly
    emb = embeddings(tmp, texts=embedded)
    desc, _, sha = sem.load_embeddings(emb)
    corpus = records(tmp, [{"text": t} for t in CLEAN] + [{"text": para}, {"text": attacks.paraphrase(OTHER_BENCH)}])
    exact = bf.scan(corpus, fp)
    s = StandIn(emb)
    report = sem.scan(corpus, desc, sha, s, 0.5, desc["weights_sha256"])
    assert s.calls > 0 and report["windows"] > 0
    return ({m["line"] for m in exact["matches"]}, {m["line"] for m in exact["review"]},
            {m["line"] for m in report["flagged"]})


tmp = Path(tempfile.mkdtemp(prefix="cx-h2-"))
try:
    # 1. the texts file's format refuses a prompt
    t = tmp / "texts.json"
    t.write_text(json.dumps({"format": sem.TEXTS_FORMAT, "bank_sha256": "0" * 64, "texts": [
        {"id": "p", "kind": "prompt", "words": len(bf.words(PROMPT)), "text": PROMPT}]}), encoding="utf-8")
    try:
        sem.load_texts(t)
        fmt = "accepted"
    except SystemExit:
        fmt = "refused"
    # 2. every layer on the paraphrased prompt, with the bank strings embedded (what the texts file can hold)
    a = tmp / "a"; a.mkdir()
    got = layers(a, (OTHER_BENCH, LONG_TEXT))
    # control: the same prompt embedded as if it were a bank string -> the semantic layer flags its paraphrase
    b = tmp / "b"; b.mkdir()
    ctrl = layers(b, (OTHER_BENCH, LONG_TEXT, PROMPT))
    limits = (tree / "model" / "BENCHMARK_FINGERPRINTS.md").read_text(encoding="utf-8").split("## Limits", 1)[1].split("\n## ", 1)[0]
    print(f"texts file with kind 'prompt': {fmt}; paraphrased prompt (line 4): exact {4 in got[0]}, short {4 in got[1]}, "
          f"semantic {4 in got[2]}; paraphrased bank string (line 5): semantic {5 in got[2]}; control with the prompt "
          f"embedded: line 4 semantic {4 in ctrl[2]}; 'prompt' in the Limits section: {'prompt' in limits}")
    assert 5 in got[2] and 4 in ctrl[2], "control failed"
    if fmt == "refused" and not any(4 in x for x in got) and "prompt" not in limits:
        print("REPRODUCED: a paraphrase of prompt-only text passes the exact, short and semantic layers (prompts cannot "
              "be in the texts file), and the Limits section does not name rendered prompts")
        sys.exit(1)
    print("NOT REPRODUCED")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
