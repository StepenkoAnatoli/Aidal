# Brief - Facts the break test of Aidal PR 31 at 4fe9b44 could not observe: how Python 3.13 writes a newline in a text file opened with no newline argument, and whether Path.write_text takes one

_Auto-drafted 2026-12-28 by `bin/brief.mjs` from the corpus. Sections marked **TODO**
require the reviewing agent's judgement; everything else is assembled from evidence already
in `research/`. While a **TODO** remains, this brief is **not reviewed** and the
handoff is **not approved** - a structurally valid corpus, a reviewed one, and an
approved handoff are three different states._

Reviewed by: agent

**This is the phase-1 to phase-2 handoff.** **Gate: PASS.** The configured research checks passed. Disclosed known unknowns
and gate warnings still apply; PASS does not establish that every claim is correct.

**Gate warnings from this evaluation: 4.**

These findings apply to the whole corpus at the time of this evaluation. Re-run
preflight after edits; this list is not a fresh evaluation of the resulting document.

- **transport-provenance/transport-not-metered** (E-01): E-01 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-02): E-02 was collected by "http-keyless", not the metered Firecrawl CLI
- **corroboration/single-source** (U-1): U-1 rests on E-01 alone - one reading, so a correct source and a lucky one look the same
- **corroboration/single-source** (U-2): U-2 rests on E-02 alone - one reading, so a correct source and a lucky one look the same

Whoever you are - another agent, a different model, or a person - read this file
first. You should not need to re-research anything to start work. If something
here is not enough to build from, say which fact is missing rather than guessing
it: that is a phase-1 gap to close, not a phase-2 judgment call.

## The prior, registered before anything was collected

_Ledger seq 1, chained: neither this text nor its place before the evidence
can be changed now. Read it against the findings below - it may well be wrong, and a wrong
prior that was recorded in advance is worth more than a right one remembered afterwards._

> I expect functions.rst at v3.13.0 to say that on output, if newline is None, any '\n' written is translated to the system default line separator os.linesep, and pathlib.rst to say Path.write_text and Path.open take a newline parameter (write_text's added in 3.10) passed on as open() takes it. I cannot know from them what a given Windows build's os.linesep is; I take it as '\r\n'.

## Intent

Nothing is built from this corpus. It holds the external facts that a fix of the break test of Aidal pull request #31 (head 4fe9b44) rests on beyond what its repro shows. H6: `build_v9_english.py` writes the corpus, counts.json, the lock, the arm and holdout files and arms.json in text mode with no `newline` argument; arms.json and the run file record those files' sha256, so a build on Windows, where the owner works, would hash to other bytes than the committed evidence and the gate would refuse the arm. The repro is a stand-in that writes `\r\n` for `\n` where no `newline` is given; whether that is what Python 3.13 does on Windows is U-1. The fix passes `newline="\n"` to `Path.write_text` and `Path.open`; that both take it at Python 3.13 is U-2. Done means both are cited from CPython's documentation at the v3.13.0 tag.

_What is being built, for whom, and what "done" means. One paragraph, concrete enough
that a builder who has never seen this project can tell whether the thing works._

## What we verified

| Claim | Source | Type |
|---|---|---|
| Python 3.13's open() documentation, for the newline parameter: [quote: * When writing output to the stream, if *newline* is ``None``, any ``'\n'``] then [quote: characters written are translated to the system default line separator,] `os.linesep`, and [quote: :data:`os.linesep`.  If *newline* is ``''`` or ``'\n'``, no translation] (capture lines 1459 to 1461). So a text file opened for writing with no newline argument writes each `\n` as `\r\n` where `os.linesep` is `\r\n` (Windows), and with newline="\n" writes it as is. | E-01 `raw.githubusercontent.com` (U-1) | P |
| Python 3.13's pathlib documentation: [quote: .. method:: Path.write_text(data, encoding=None, errors=None, newline=None)], whose [quote: An existing file of the same name is overwritten. The optional parameters] [quote: have the same meaning as in :func:`open`.], the newline parameter added in 3.10 (capture lines 1219 to 1236); and [quote: .. method:: Path.open(mode='r', buffering=-1, encoding=None, errors=None, newline=None)], which opens the file [quote: like the built-in :func:`open`] (capture lines 1175 to 1178). | E-02 `raw.githubusercontent.com` (U-2) | P |

## Contradictions and how they were resolved

None found. Both facts come from one owner's source, CPython's own documentation at the v3.13.0 tag, and no
second source was fetched, so they are not independently corroborated (the gate's two single-source warnings).
The prior matched both captures. What a given Windows build's `os.linesep` is was not fetched: the break test
takes it as `\r\n`, and its repro (`ce_h6_crlf_writes.py`) stands in for that translation alone; it is not a run
on Windows.

## Known unknowns

None. No unknown is declared KNOWN-UNKNOWN.

## Decision

The H6 fix passes `newline="\n"` to every text write of `build_v9_english.py` and `check_v9_overlap.py` whose bytes
are hashed or committed (the lock, the corpus, counts.json, tokenizer-input.txt, the arm and holdout files,
arms.json and overlap.json): E-01 says that gives `\n` on every platform, and E-02 that `Path.write_text` and
`Path.open` take the argument at 3.13. Out of scope: reads (open() reads any line ending as `\n` by default),
files no hash records, and a run on Windows itself, which this break test could not make.

## Next steps

1. Review the **TODO** sections above (Contradictions, Decision) before handing off.
2. Hand this file to the builder (phase 2). Re-running `node "/home/user/Fetchproof/fetchproof/bin/brief.mjs"`
   redrafts this file while it is unedited; after any edit it refuses without `--force`,
   so your judgements are preserved.

<!-- fetchproof:brief-draft body=68255310b0cda457 inputs=32a77ffe5e4db41b gate=pass -->
