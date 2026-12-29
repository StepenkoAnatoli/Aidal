"""H22: the check-then-act of H26 remains for the tokenizer: generate.load hashes tokenizer.model, then SentencePiece
opens the path again; and train.py --tokenizer-from hashes the source again after the gate and compares the copy
with that new hash, not with the run file's.

python3 -I ce_h22_tokenizer_swap.py <tree root>      (needs torch and sentencepiece: CI's second job)
Part 1: two toy tokenizers of one vocabulary size (trained here on made-up words); a toy checkpoint that records
tokenizer A's hash. generate.file_sha256, the symbol generate.load calls, is patched to swap in tokenizer B just
after it hashes A. Controls: no swap reads A; B in place from the start is refused.
Part 2: train.py --tokenizer-from with the source swapped after the gate (train.prepare patched, as
test_the_parent_loaded_is_the_parent_checked does for the parent); control: no swap trains with A.
REPRODUCED when either reads tokenizer bytes that no check compared with the expected hash.
Adapted copy (fixprep of the break test of 6a9df8e): generate.py is frozen with benchmark v1, so its half is a stated
limit, not a fix. REPRODUCED when train.py trains with bytes no check compared with the run file's hash, or when
generate.load reads the swapped tokenizer and SECURITY.md does not state that limit. The original is kept in
../ce_h22_tokenizer_swap.py.
"""
import contextlib
import hashlib
import io
import os
import random
import re
import shutil
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

root = Path(os.path.abspath(sys.argv[1]))
sys.dont_write_bytecode = True
sys.path.insert(0, str(root / "model"))
import sentencepiece as spm  # noqa: E402
import torch  # noqa: E402
import generate  # noqa: E402
import train  # noqa: E402
from test_policy_gate import approved_toy_run, write_records  # noqa: E402


@contextlib.contextmanager
def quiet():
    """SentencePiece's trainer and train.py write logs: kept out of the output (fd 1 and 2)."""
    saved = [os.dup(1), os.dup(2)]
    null = os.open(os.devnull, os.O_WRONLY)
    sys.stdout.flush()
    os.dup2(null, 1)
    os.dup2(null, 2)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            yield
    finally:
        sys.stdout.flush()
        os.dup2(saved[0], 1)
        os.dup2(saved[1], 2)
        for fd in saved + [null]:
            os.close(fd)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def toy_tokenizer(seed, vocab=300):
    rng = random.Random(seed)
    letters = "abcdefghijklmnopqrstuvwxyz"
    words = ["".join(rng.choice(letters) for _ in range(rng.randint(3, 8))) for _ in range(400)]
    lines = [" ".join(rng.choice(words) for _ in range(12)) for _ in range(800)]
    model = io.BytesIO()
    with quiet():
        spm.SentencePieceTrainer.train(sentence_iterator=iter(lines), model_writer=model, vocab_size=vocab,
                                       model_type="bpe", byte_fallback=True, user_defined_symbols=["<|end|>"],
                                       character_coverage=0.9995)
    return model.getvalue()


def proto(data):
    return spm.SentencePieceProcessor(model_proto=data).serialized_model_proto()


tmp = Path(tempfile.mkdtemp(prefix="ce_h22_"))
try:
    # Part 1: generate.load
    tok_a, tok_b = toy_tokenizer(1), toy_tokenizer(2)
    assert sha(tok_a) != sha(tok_b) and len(proto(tok_a)) and proto(tok_a) != proto(tok_b)
    vocab = spm.SentencePieceProcessor(model_proto=tok_a).vocab_size()
    assert vocab == spm.SentencePieceProcessor(model_proto=tok_b).vocab_size()
    build = tmp / "build"
    build.mkdir()
    model = train.TinyLM(vocab, d=16, layers=1, ctx=8)
    torch.save({"tokenizer_sha256": sha(tok_a), "vocab": list(range(vocab)), "dim": 16, "layers": 1, "ctx": 8,
                "state": model.state_dict()}, build / "aidal.pt")
    tokenizer = build / "tokenizer.model"

    tokenizer.write_bytes(tok_a)  # control: no swap
    _, sp = generate.load(build / "aidal.pt")
    assert sp.serialized_model_proto() == proto(tok_a)
    tokenizer.write_bytes(tok_b)  # control: B from the start is refused
    try:
        generate.load(build / "aidal.pt")
        refused = False
    except ValueError:
        refused = True
    assert refused, "generate.load read a tokenizer whose hash differs from the checkpoint's"

    tokenizer.write_bytes(tok_a)
    real, calls = generate.file_sha256, []

    def hash_then_swap(path):
        h = real(path)
        calls.append(h)
        Path(path).write_bytes(tok_b)  # after the check hashed A, before SentencePiece opens the path
        return h
    with patch("generate.file_sha256", hash_then_swap):
        _, sp = generate.load(build / "aidal.pt")
    assert calls == [sha(tok_a)]  # the check ran, on A, and passed
    gen_read_b = sp.serialized_model_proto() == proto(tok_b)

    # Part 2: train.py --tokenizer-from
    corpus = write_records(tmp / "c1.jsonl")
    other_corpus = write_records(tmp / "c2.jsonl", text="Sample {i} describes moving heavy boxes between wooden "
                                                         "shelves in a quiet warehouse at night.")
    argv = lambda out, corpus, *extra: ["train.py", "--out", str(out), "--run", "test", "--name", "m", "--corpus",
                                        str(corpus), "--ctx", "8", "--layers", "1", "--dim", "16", "--vocab-size",
                                        "320", "--steps", "2", *extra]
    a, b, c, d = (tmp / n for n in "abcd")
    for out, corp in ((a, corpus), (b, other_corpus)):
        out.mkdir()
        with quiet(), approved_toy_run(out, corp), patch.object(sys, "argv", argv(out, corp)), \
                patch("train.os.cpu_count", return_value=1):
            train.main()
    ta, tb = (a / "tokenizer.model").read_bytes(), (b / "tokenizer.model").read_bytes()
    assert sha(ta) != sha(tb)
    source = tmp / "source"
    source.mkdir()

    def child(out, swap):
        out.mkdir()
        (source / "tokenizer.model").write_bytes(ta)
        prepare = train.prepare

        def prepare_then_swap(*args):
            result = prepare(*args)
            if swap:
                (source / "tokenizer.model").write_bytes(tb)  # after the gate hashed A
            return result
        with quiet(), approved_toy_run(out, corpus, tokenizer_from=source) as approved, \
                patch.object(sys, "argv", argv(out, corpus, "--tokenizer-from", str(source))), \
                patch("train.os.cpu_count", return_value=1), patch("train.prepare", prepare_then_swap):
            expected = __import__("json").loads(approved.run_path.read_text(encoding="utf-8"))["tokenizer_sha256"]
            try:
                train.main()
            except (SystemExit, ValueError) as e:
                return expected, f"stopped ({type(e).__name__})", None
        used = torch.load(out / "m.pt", map_location="cpu", weights_only=True).get("tokenizer_sha256")
        return expected, "trained", used
    expected, outcome, used = child(c, swap=False)  # control
    assert expected == sha(ta) and outcome == "trained" and used == sha(ta), (outcome,)
    expected, train_outcome, used = child(d, swap=True)
    train_used_b = train_outcome == "trained" and used == sha(tb) and used != expected
finally:
    shutil.rmtree(tmp)

security = " ".join((root / "SECURITY.md").read_text(encoding="utf-8").split())
stated = bool(re.search(r"`generate\.load` checks the tokenizer's SHA-256 against [^.]*SentencePiece then opens that "
                        r"path separately[^.]*\(break test of 6a9df8e, H22\)", security))
line = (f"generate.load: hash checked on A (1 call), SentencePiece read B: {gen_read_b}, SECURITY.md states it: {stated}; "
        f"train.py --tokenizer-from swapped after the gate: {train_outcome}, trained with B (not the run file's "
        f"tokenizer): {train_used_b}; controls: no swap reads A in both, B from the start refused by generate.load")
if (gen_read_b and not stated) or train_used_b:
    print("REPRODUCED: " + line)
    sys.exit(1)
print("NOT REPRODUCED: " + line)
sys.exit(0)
