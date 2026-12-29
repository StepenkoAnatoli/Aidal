# Discovery Contract - Facts the break test of Aidal PR 35 at 11be2f7 could not observe: which C++ errors SentencePiece 0.2.1's Python binding turns into exceptions, whether CPython 3.14's pathlib opens files through io.open, open()'s newline translation in text and binary mode, and SWIG's swigvarlink DeprecationWarning

Started 2026-12-29. This file is the definition of "enough information to build".
`node "/home/user/Fetchproof/fetchproof/bin/preflight.mjs"` reads it and blocks the build until every unknown
below is either `CLOSED` with evidence or `KNOWN-UNKNOWN` with a verification step.

## Build intent

Nothing is built from this corpus. It holds the external facts that the break test of Aidal pull request #35 (head 11be2f7) could not observe, one unknown each: F4 and contract probe T4 (which C++ errors SentencePiece 0.2.1's Python binding turns into Python exceptions), F9 and T8 (whether CPython 3.14's pathlib still opens files through `io.open`), the Windows line of Not probed behind F1 (newline translation of `open()` in text and binary mode), and remaining risk 7 (the `swigvarlink` DeprecationWarning in the torch job). Done means each is compared with the owner's own page: google/sentencepiece at tag v0.2.1, python/cpython at a 3.14 and a 3.13 tag, docs.python.org, and swig/swig, fetched keyless, or recorded as not established where no owner's page captured says it. No dataset or benchmark text is captured.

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
| U-1 | In SentencePiece's Python binding at v0.2.1, which C++ errors become Python exceptions? Does the SWIG wrapper's exception handler catch only `sentencepiece::util::Status` (raising RuntimeError), so that another C++ exception, such as `std::system_error` when the trainer cannot start a thread, leaves the wrapper uncaught and ends the process (std::terminate)? (F4, T4) | F4's cause and remaining risk 3's recommendation (train in a child process) rest on it | CLOSED | E-01, E-02, E-03, E-04. At v0.2.1 every wrapped call, the trainer's included, catches only sentencepiece::util::Status, raised as RuntimeError, or OSError, IndexError or SyntaxError for three codes; no catch (...). The trainer starts each thread in the calling thread, inside that call. That std::thread throws std::system_error when it cannot start a thread, and that an exception no handler catches ends in std::terminate, are C++ semantics, on none of these pages; T4 observed both here (terminate called after throwing an instance of std::system_error, SIGABRT) |
| U-2 | In CPython 3.14 (the latest v3.14 tag), do `pathlib.Path.open`, `read_text`, `read_bytes`, `write_text` and `write_bytes` still open the file through `io.open`, looked up on the `io` module at the call, as in 3.13? (F9, T8) | the seam tests patch `io.open` and `builtins.open`; if 3.14's pathlib opens another way they pass vacuously there (remaining risk 5) | CLOSED | E-05, E-10, E-06, E-11, E-07. At v3.14.6 and v3.14.11 (identical files) Path.open returns io.open(...) and read_bytes, read_text, write_bytes and write_text call self.open; in 3.13.18 the same chain runs through PathBase. 3.14 changed only read_bytes' buffering (unbuffered). Not run: the seam tests on CPython 3.14 |
| U-3 | Does Python's `open()` in text mode translate newlines (on writing, with newline None, `\n` becomes `os.linesep`; on reading, universal newlines), while binary mode does not? (Not probed: Windows; F1) | F1's fix writes the training text in binary; on Windows that could change its bytes and hash against text mode | CLOSED | E-12, E-18, E-19. Text mode, newline None: reading translates the three line endings to a newline character, writing translates each newline character to os.linesep, which on Windows is two characters; binary I/O does no newline translation. That F1's binary write gives other bytes than text mode did on Windows is inferred from these; not run on Windows |
| U-4 | When does Python print `DeprecationWarning: builtin type swigvarlink has no __module__ attribute`, and which SWIG release stops it? (remaining risk 7) | the torch job prints it after OK from 27e1e12 on; its cause is unverified | CLOSED | E-13, E-20, E-21, E-02, E-16 (E-14, E-15, E-17, E-09). CPython 3.13.18 raises it whenever a type is made from a spec whose name has no dot and no __module__; it is shown only where the filters show DeprecationWarning (ignored by default outside __main__; unittest's runner shows all while it runs tests). Sentencepiece 0.2.1's SWIG 4.3.0 wrapper names swigvarlink that way and first makes it at module teardown; <sys>:0 is a warning with no Python frame. SWIG 4.4.0 (20 Oct 2025) is the first release read that fixes it. Not established: since which CPython the warning exists, the CPython issue (SWIG names its own issues #2881, #3061, #3160; their pages answered HTTP 403 here), and why the torch job shows it from 27e1e12 on. The break-test report's own step settles the last: run the torch job's model tests on 0719173 and on 27e1e12 and compare their last lines |

## Questions for the human (maximum 3)

Intent questions only - things no document can answer. Facts never go here; they go in
the table above. If a question's answer is in public documentation, it is a research
task, not a question.

## Already decided

Locked decisions for this project. Do not revisit these without the human.
