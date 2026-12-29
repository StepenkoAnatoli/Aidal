#!/usr/bin/env python3
"""T4 (break test of 11be2f7): "removed whether the training succeeds or fails, but not if the process is killed
(SIGKILL ..., or SIGTERM with no handler)": a SentencePiece failure that ends the process natively skips the
`finally` too.

Usage: python3 -I ce_t4_native_end.py TREE

Each trial is a child process that calls hf.train on made-up lines in its own temporary directory:
  - native: RLIMIT_AS set a few MB above the child's current address space, right before hf.train. This is real
    SentencePiece behaviour, not a stand-in: its trainer's allocation or thread start fails inside C++.
  - control-no-limit: the same lines and vocabulary, no limit.
  - control-runtimeerror: vocab=0, which SentencePiece refuses with a status error (RuntimeError);
  - check path: vocab -1, 1, 2 and no lines, the other free inputs of train() that reach a SentencePiece check
    (looking for a CHECK that exits the process instead of returning a status).
Observed: how the child ended, and whether x.input.txt is left. Then a next hf.train in the folder, which must stop
at the leftover (the fallback the comment names). REPRODUCED: SentencePiece itself ends the process with no Python
unwinding (a signal other than SIGKILL/SIGTERM, or a native exit) and the text is left.

Adapted for the fix of T4 (break test of 11be2f7), which states this limit in train()'s comment and changes no code:
the original tests the behaviour only, which a comment cannot change. As ce_r3 did for R3 (break test of 204506d),
this copy also reads the comments of train() in the tree: a native end that leaves the text is NOT REPRODUCED when
the comment names it (SentencePiece aborting), and REPRODUCED as before when it does not."""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
TREE = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(TREE, "model"))
import hebrew_fertility as hf  # noqa: E402

CHILD = r'''
import os, resource, sys
sys.path.insert(0, sys.argv[1])
import sentencepiece
import hebrew_fertility as hf
out, mode, headroom_mb = sys.argv[2], sys.argv[3], int(sys.argv[4])
lines = [f"word{i % 5000} alpha{i % 977} beta{i % 313} gamma{i} delta" for i in range(20000)]
vocab = 0 if mode == "control-runtimeerror" else 400
if mode.startswith("vocab="):  # the other free inputs that reach a SentencePiece check
    vocab = int(mode.split("=")[1])
if mode == "no-lines":
    lines = []
if mode == "native":
    with open("/proc/self/status") as f:
        vm_kb = int(next(l for l in f if l.startswith("VmSize")).split()[1])
    lim = vm_kb * 1024 + headroom_mb * (1 << 20)
    resource.setrlimit(resource.RLIMIT_AS, (lim, lim))
try:
    hf.train(lines, os.path.join(out, "x"), vocab)
    print("PY: returned", flush=True)
except BaseException as e:
    print("PY: raised", type(e).__name__, flush=True)
    raise
'''


def trial(mode, headroom_mb=0):
    d = tempfile.mkdtemp()
    try:
        script = Path(d) / "child.py"
        script.write_text(CHILD, encoding="utf-8")
        out = Path(d) / "out"
        out.mkdir()
        p = subprocess.run([sys.executable, "-I", "-B", str(script), os.path.join(TREE, "model"), str(out), mode,
                            str(headroom_mb)], capture_output=True, text=True, timeout=120, cwd=d)
        rc = p.returncode
        end = (f"signal {signal.Signals(-rc).name}" if rc < 0 else f"exit {rc}")
        py = [l for l in p.stdout.splitlines() if l.startswith("PY:")]
        native = [l.strip() for l in p.stderr.splitlines() if "terminate called" in l or "what():" in l
                  or "unrecoverable" in l]
        left = sorted(x.name for x in out.glob("*.input.txt"))
        next_stops = None
        if left:
            try:
                hf.train(["a b c"], out / "x", 400)
                next_stops = False
            except SystemExit as e:
                next_stops = "exists" in str(e)
        return {"mode": mode, "headroom_mb": headroom_mb, "end": end, "python_saw": py, "native": native,
                "text_left": left, "next_run_stops": next_stops}
    finally:
        shutil.rmtree(d, ignore_errors=True)


def main():
    results = [trial("control-no-limit"), trial("control-runtimeerror")]
    checks = [trial(m) for m in ("vocab=-1", "vocab=1", "vocab=2", "no-lines")]
    for mb in (8, 32, 64, 128, 256):
        results.append(trial("native", mb))
    for r in checks:
        print("check path:", json.dumps(r, ensure_ascii=False))
    if any(r["text_left"] or r["python_saw"] != ["PY: raised RuntimeError"] for r in checks):
        print("note: a check-path input did not end in a RuntimeError with the text removed (see above)")
    for r in results:
        print(json.dumps(r, ensure_ascii=False))
    c1, c2 = results[0], results[1]
    if not (c1["end"] == "exit 0" and not c1["text_left"] and c2["python_saw"] == ["PY: raised RuntimeError"]
            and not c2["text_left"]):
        print("PROBE DEFECT: the controls do not run, or leave the text")
        return 2
    hits = [r for r in results[2:] if r["text_left"] and not r["python_saw"]
            and r["end"] not in ("signal SIGKILL", "signal SIGTERM")]
    src = (Path(TREE) / "model" / "hebrew_fertility.py").read_text(encoding="utf-8")
    body = src.split("\ndef train(", 1)[1].split("\ndef ", 1)[0]
    comment = " ".join(l.split("#", 1)[1].strip() for l in body.splitlines() if "#" in l)
    states_limit = "abort" in comment.lower()
    print("train()'s comments name a native abort:", states_limit)
    if hits and states_limit:
        h = hits[0]
        print(f"NOT REPRODUCED: SentencePiece ended the process natively ({h['end']}) under RLIMIT_AS "
              f"+{h['headroom_mb']} MB and {h['text_left'][0]} was left, as the comment now says it can be; the next "
              f"run stops at it: {h['next_run_stops']} ({len(hits)} of {len(results) - 2} limits)")
        return 0
    if hits:
        h = hits[0]
        print(f"REPRODUCED: SentencePiece ended the process natively ({h['end']}; {' / '.join(h['native'])}) under "
              f"RLIMIT_AS +{h['headroom_mb']} MB; no Python exception was seen, {h['text_left'][0]} was left, and "
              f"the next run stops at it: {h['next_run_stops']} ({len(hits)} of {len(results) - 2} limits)")
        return 1
    print("NOT REPRODUCED: no native end with the text left; " + json.dumps([r["end"] for r in results[2:]]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
