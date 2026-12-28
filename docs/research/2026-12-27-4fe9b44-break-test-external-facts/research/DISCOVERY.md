# Discovery Contract - Facts the break test of Aidal PR 31 at 4fe9b44 could not observe: how Python 3.13 writes a newline in a text file opened with no newline argument, and whether Path.write_text takes one

Started 2026-12-28. This file is the definition of "enough information to build".
`node "/home/user/Fetchproof/fetchproof/bin/preflight.mjs"` reads it and blocks the build until every unknown
below is either `CLOSED` with evidence or `KNOWN-UNKNOWN` with a verification step.

## Build intent

Nothing is built from this corpus. It holds the external facts that a fix of the break test of Aidal pull request #31 (head 4fe9b44) rests on beyond what its repro shows. H6: `build_v9_english.py` writes the corpus, counts.json, the lock, the arm and holdout files and arms.json in text mode with no `newline` argument; arms.json and the run file record those files' sha256, so a build on Windows, where the owner works, would hash to other bytes than the committed evidence and the gate would refuse the arm. The repro is a stand-in that writes `\r\n` for `\n` where no `newline` is given; whether that is what Python 3.13 does on Windows is U-1. The fix passes `newline="\n"` to `Path.write_text` and `Path.open`; that both take it at Python 3.13 is U-2. Done means both are cited from CPython's documentation at the v3.13.0 tag.

_What is being built, for whom, and what "done" means. One paragraph, concrete enough
that a builder who has never seen this project can tell whether the thing works._

## Unknowns

A fact belongs here when guessing it wrong changes the design: API limits and pricing,
auth model, data schemas, rate limits, licensing/ToS, platform behavior, current library
versions, competitor pricing, data availability.

Status is exactly one of:
- `CLOSED` - proven by an `E-##` row in `research/EVIDENCE.md` (which must point at cached raw text).
- `KNOWN-UNKNOWN` - unreachable now; the `Evidence` cell names the day-one verification step.

Anything else (`OPEN`, blank, "in progress") fails the gate.

| ID | Unknown | Why it blocks the build | Status | Evidence |
|---|---|---|---|---|
| U-1 | At Python 3.13, what does a text file opened for writing with `newline` not given (None) write for a `\n`, on a system whose `os.linesep` is `\r\n` (Windows)? | H6: the builder's outputs are hashed and compared; the fix and its stand-in assume `\n` becomes `os.linesep` | CLOSED | E-01 |
| U-2 | At Python 3.13, do `pathlib.Path.write_text` and `Path.open` take a `newline` argument, and how do they treat it? | H6's fix passes `newline="\n"` to both | CLOSED | E-02 |

## Questions for the human (maximum 3)

Intent questions only - things no document can answer. Facts never go here; they go in
the table above. If a question's answer is in public documentation, it is a research
task, not a question.

## Already decided

Locked decisions for this project. Do not revisit these without the human.
