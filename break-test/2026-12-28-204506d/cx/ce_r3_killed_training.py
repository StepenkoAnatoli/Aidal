"""R3 (Aidal #35, 204506d): "the training text holds MASSIVE text: it is removed whether the training succeeds or not".

A child process runs hf.train() on made-up lines with SentencePieceTrainer.train replaced by a stand-in that writes a
marker and waits. Once the marker and <out>/x.input.txt exist, the parent sends the child a signal and waits for it to
end. Is <out>/x.input.txt left? MODE: term (SIGTERM, no handler), kill (SIGKILL, as the OOM killer sends), or
--control int (SIGINT: KeyboardInterrupt, so the finally runs). Then a normal rerun of the same candidate with the real
trainer: is the file gone after it? Last, what the comment in the tree says about a killed process.
Usage: python3 -I ce_r3_killed_training.py <tree root> [term|kill|--control]   (needs sentencepiece)
"""
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
root = Path(sys.argv[1]).resolve()
mode = (sys.argv[2:] or ["term"])[0]
sig = {"term": signal.SIGTERM, "kill": signal.SIGKILL, "--control": signal.SIGINT}[mode]
CHILD = r'''
import sys, time
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import sentencepiece as spm
import hebrew_fertility as hf
out = Path(sys.argv[2])
def standin(**k):
    (out / "started").write_text("1")
    time.sleep(120)
spm.SentencePieceTrainer.train = standin
hf.train(["made up line %d" % i for i in range(20)], out / "x", 400)
'''
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp) / "out"
    out.mkdir()
    child = subprocess.Popen([sys.executable, "-B", "-I", "-c", CHILD, str(root / "model"), str(out)])
    deadline = time.monotonic() + 60
    while not ((out / "started").exists() and (out / "x.input.txt").exists()):
        if child.poll() is not None or time.monotonic() > deadline:
            child.kill()
            child.wait()
            print(f"PROBE DEFECT: the child ended or never started training (rc={child.returncode})")
            sys.exit(2)
        time.sleep(0.05)
    child.send_signal(sig)
    rc = child.wait(timeout=60)
    left = sorted(str(q.relative_to(out)) for q in out.rglob("*.input.txt"))
    print(f"signal {sig.name}: child rc={rc}; training text left: {left}")
    sys.path.insert(0, str(root / "model"))
    import hebrew_fertility as hf  # noqa: E402
    import test_hebrew_fertility as t  # noqa: E402  (made-up helpers only; no test is run)
    try:
        rec = hf.train(t.english_lines(300), out / "x", 400)
        rerun = f"ran, vocab {rec['vocab_size']}"
    except SystemExit as e:
        rerun = f"stopped: {str(e)[:110]}"
    print(f"rerun of the same candidate: {rerun}; training text left after it: "
          f"{sorted(str(q.relative_to(out)) for q in out.rglob('*.input.txt'))}")
src = (root / "model" / "hebrew_fertility.py").read_text(encoding="utf-8")
claim = [l.strip() for l in src.splitlines() if "removed whether" in l or "is killed" in l or "SIGKILL" in l]
print("comment: " + " | ".join(claim)[:400])
states_limit = any("kill" in l.lower() for l in claim)
if left and not states_limit and mode != "--control":
    print("REPRODUCED: the training text outlives a killed run, and the comment says it is removed whatever happens")
    sys.exit(1)
if left and states_limit:
    print("NOT REPRODUCED: the text is left, as the comment now says it can be")
    sys.exit(0)
print("NOT REPRODUCED: no training text left")
