# Brief - Facts the break test of Aidal PR 35 at 11be2f7 could not observe: which C++ errors SentencePiece 0.2.1's Python binding turns into exceptions, whether CPython 3.14's pathlib opens files through io.open, open()'s newline translation in text and binary mode, and SWIG's swigvarlink DeprecationWarning

_Auto-drafted 2026-12-29 by `bin/brief.mjs` from the corpus. Sections marked **TODO**
require the reviewing agent's judgement; everything else is assembled from evidence already
in `research/`. While a **TODO** remains, this brief is **not reviewed** and the
handoff is **not approved** - a structurally valid corpus, a reviewed one, and an
approved handoff are three different states._

Reviewed by: agent

**This is the phase-1 to phase-2 handoff.** **Gate: PASS.** The configured research checks passed. Disclosed known unknowns
and gate warnings still apply; PASS does not establish that every claim is correct.

**Gate warnings from this evaluation: 24.**

These findings apply to the whole corpus at the time of this evaluation. Re-run
preflight after edits; this list is not a fresh evaluation of the resulting document.

- **transport-provenance/transport-not-metered** (E-01): E-01 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-02): E-02 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-03): E-03 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-04): E-04 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-05): E-05 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-06): E-06 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-07): E-07 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-08): E-08 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-09): E-09 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-10): E-10 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-11): E-11 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-12): E-12 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-13): E-13 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-14): E-14 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-15): E-15 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-16): E-16 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-17): E-17 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-18): E-18 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-19): E-19 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-20): E-20 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-21): E-21 was collected by "http-keyless", not the metered Firecrawl CLI
- **corroboration/one-voice** (U-1): U-1 cites 4 rows and all are githubusercontent.com - a second reading of one source, which catches a misreading and not a source that is wrong about itself
- **corroboration/one-voice** (U-3): U-3 cites 3 rows and all are githubusercontent.com - a second reading of one source, which catches a misreading and not a source that is wrong about itself
- **corroboration/one-voice** (U-4): U-4 cites 9 rows and all are githubusercontent.com - a second reading of one source, which catches a misreading and not a source that is wrong about itself

Whoever you are - another agent, a different model, or a person - read this file
first. You should not need to re-research anything to start work. If something
here is not enough to build from, say which fact is missing rather than guessing
it: that is a phase-1 gap to close, not a phase-2 judgment call.

## The prior, registered before anything was collected

_Ledger seq 1, chained: neither this text nor its place before the evidence
can be changed now. Read it against the findings below - it may well be wrong, and a wrong
prior that was recorded in advance is worth more than a right one remembered afterwards._

> I expect: U-1, sentencepiece.i at v0.2.1 to have one %exception handler whose try has a single catch, of const sentencepiece::util::Status &, raising SWIG_RuntimeError with the status text, and the generated wrapper to repeat that catch around each call with no catch (...); util.h's ThreadPool to keep a vector of std::thread and start one per Schedule call, in the calling thread, and trainer_interface.cc to schedule on it; that an uncaught exception ends in std::terminate and that std::thread's constructor throws std::system_error is C++ semantics, on none of these pages. U-2, 3.14.6's pathlib/__init__.py to define Path.open as a call to io.open(self, ...) and read_text, read_bytes, write_text and write_bytes to go through self.open, as 3.13.18's _local.py does; What's New in 3.14 to say nothing about how pathlib opens files. U-3, the 3.13 open() documentation to say that with newline None input is in universal newlines mode and output translates \n to os.linesep, and that binary mode returns bytes without decoding and newline applies to text mode only. U-4, SWIG's CHANGES or CHANGES.current to list a Python fix that gives swigvarlink a __module__ in a release after 4.3.0, the version the installed 0.2.1 wheel's module names; I am unsure whether it says which Python first warns (I guess 3.12 or 3.13) or names a CPython issue, and expect the CPython side may stay unanswered.

## Intent

Nothing is built from this corpus. It holds the external facts that the break test of Aidal pull request #35 (head 11be2f7) could not observe, one unknown each: F4 and contract probe T4 (which C++ errors SentencePiece 0.2.1's Python binding turns into Python exceptions), F9 and T8 (whether CPython 3.14's pathlib still opens files through `io.open`), the Windows line of Not probed behind F1 (newline translation of `open()` in text and binary mode), and remaining risk 7 (the `swigvarlink` DeprecationWarning in the torch job). Done means each is compared with the owner's own page: google/sentencepiece at tag v0.2.1, python/cpython at a 3.14 and a 3.13 tag, docs.python.org, and swig/swig, fetched keyless, or recorded as not established where no owner's page captured says it. No dataset or benchmark text is captured.

_What is being built, for whom, and what "done" means. One paragraph, concrete enough
that a builder who has never seen this project can tell whether the thing works._

## What we verified

| Claim | Source | Type |
|---|---|---|
| SentencePiece's SWIG interface at v0.2.1 has one exception handler, %exception (capture line 309), whose try has a single handler, [quote: catch (const sentencepiece::util::Status &status) {] (line 314), raising [quote: SWIG_exception(ToSwigError(status.code()), status.ToString().c_str());] (line 315); the word catch occurs nowhere else in the file. ToSwigError picks the Python exception by status code: [quote: case sentencepiece::util::StatusCode::kNotFound:] (line 80) returns SWIG_IOError (line 81), [quote: case sentencepiece::util::StatusCode::kOutOfRange:] (line 82) SWIG_IndexError (line 83), [quote: case sentencepiece::util::StatusCode::kInvalidArgument:] (line 84) SWIG_SyntaxError (line 85), and the default, every other code, SWIG_RuntimeError (lines 86-87). The trainer goes through it: Python's train ends in [quote: return SentencePieceTrainer._TrainFromMap(new_kwargs)] (line 1360), and _TrainFromMap runs [quote: const auto _status = sentencepiece::SentencePieceTrainer::Train(args);] (line 1291) and throws the status when it is not ok (line 1292). So a status error becomes RuntimeError, OSError, IndexError or SyntaxError by its code, and no other C++ exception is caught here. | E-01 `raw.githubusercontent.com` (U-1) | P |
| The generated wrapper at v0.2.1: [quote: This file was automatically generated by SWIG (https://www.swig.org).] (line 10), Version 4.3.0 (line 11). All 99 of its catch clauses read [quote: catch (const sentencepiece::util::Status &status) {], the trainer's among them (line 9294, after the call at line 9291), and it has no catch (...): another C++ exception leaves the wrapper function uncaught. Its error map sends SWIG_IOError to [quote: type = PyExc_IOError;] (line 947) and SWIG_SyntaxError to PyExc_SyntaxError (line 965). For U-4: built without -builtin it uses heap types, [quote: #if !defined(SWIGPYTHON_BUILTIN) && PY_VERSION_HEX >= 0x03030000] (line 214) then [quote: # define SWIG_HEAPTYPES] (line 215); the swigvarlink type's spec is named "swigvarlink" (line 1570), with no dot, and is made by [quote: return (PyTypeObject *)PyType_FromSpec(&spec);] (line 1576), as SwigPyObject (line 2207) and SwigPyPacked (line 2427) are. The varlink object is made at the first call of SWIG_globals(), [quote: Swig_Globals_global = SWIG_newvarlink();] (line 1613), and the only call of SWIG_globals() is in SWIG_Python_DestroyModule (line 2964), which calls SWIG_Py_DECREF(SWIG_globals()) (line 2981); that function is the destructor of the module's capsule, [quote: PyObject *pointer = PyCapsule_New((void *) swig_module, SWIGPY_CAPSULE_NAME, SWIG_Python_DestroyModule);] (line 2997). So this wrapper first makes the swigvarlink type when its module is torn down; that this happens at interpreter exit is inferred. | E-02 `raw.githubusercontent.com` (U-1, U-4) | P |
| util.h at v0.2.1: the trainer's ThreadPool keeps a std::vector of std::thread (line 462), and Schedule starts the thread at once, in the calling thread: [quote: void Schedule(std::function<void()> closure) { tasks_.emplace_back(closure); }] (line 458); StartWorkers does nothing (line 459) and the destructor joins every thread (lines 452-456). So a thread that cannot be started fails inside Schedule, inside the wrapper's call. That std::thread's constructor then throws std::system_error is C++ semantics, not on this page. | E-03 `raw.githubusercontent.com` (U-1) | P |
| trainer_interface.cc at v0.2.1: TrainerInterface::LoadSentences (line 333) normalizes the sentences on that pool, [quote: LOG(INFO) << "Normalizing sentences...";] (line 440), [quote: auto pool = std::make_unique<ThreadPool>(trainer_spec_.num_threads());] (line 443), and calls Schedule once per thread (lines 445-446); a second pool (lines 490-493) runs only when enable_differential_privacy is set (line 469). That the BPE trainer, which Aidal's hebrew_fertility.py uses, runs LoadSentences is inferred: its own file was not fetched. | E-04 `raw.githubusercontent.com` (U-1) | P |
| CPython's Lib/pathlib/__init__.py at v3.14.6 (the 3.14 on this machine) imports io at module level (line 16); Path.open (line 771) ends [quote: return io.open(self, mode, buffering, encoding, errors, newline)] (line 779), and the other four go through self.open: read_bytes [quote: with self.open(mode='rb', buffering=0) as f:] (line 785), read_text [quote: with self.open(mode='r', encoding=encoding, errors=errors, newline=newline) as f:] (line 795), write_bytes [quote: with self.open(mode='wb') as f:] (line 804), write_text [quote: with self.open(mode='w', encoding=encoding, errors=errors, newline=newline) as f:] (line 817). So each looks io.open up on the io module at the call. | E-05 `raw.githubusercontent.com` (U-2) | P |
| CPython's Lib/pathlib/__init__.py at v3.14.11, the 3.14 release docs.python.org/3.14 is built for (E-07): its 1,308 lines after the capture's front matter are the same as E-05's, line for line (compared with diff), so [quote: return io.open(self, mode, buffering, encoding, errors, newline)] stands at line 779 and read_bytes, read_text, write_bytes and write_text call self.open at lines 785, 795, 804 and 817, as at v3.14.6. | E-10 `raw.githubusercontent.com` (U-2) | P |
| CPython's Lib/pathlib/_local.py at v3.13.18: Path.open (line 537) ends [quote: return io.open(self, mode, buffering, encoding, errors, newline)] (line 545); read_text and write_text hand over to PathBase, [quote: return PathBase.read_text(self, encoding, errors, newline)] (line 554) and [quote: return PathBase.write_text(self, data, encoding, errors, newline)] (line 563); read_bytes and write_bytes are not defined here and come from PathBase (E-11). | E-06 `raw.githubusercontent.com` (U-2) | P |
| CPython's Lib/pathlib/_abc.py at v3.13.18: PathBase.open raises UnsupportedOperation (line 627), and the four methods call self.open, which for Path is E-06's io.open: read_bytes [quote: with self.open(mode='rb') as f:] (line 633), read_text (line 640), write_bytes [quote: with self.open(mode='wb') as f:] (line 649), write_text (line 659). So 3.13.18 and 3.14 reach io.open the same way; the one change is read_bytes' buffering=0 in 3.14 (E-05, E-07). | E-11 `raw.githubusercontent.com` (U-2) | P |
| What's New in Python 3.14, as served on 2026-12-29 for the 3.14.11 documentation (the capture's title), which says [quote: Python 3.14 was released on 7 October 2025.] (line 20). Its pathlib entries add copy, copy_into, move, move_into and the info attribute (lines 1756-1779) and remove extra arguments to Path and relative_to (lines 2640-2650); under Optimizations, Path.read_bytes [quote: now uses unbuffered mode] (line 2429), which E-05 shows as buffering=0 passed to self.open. No entry says pathlib stopped opening files through io.open, and io.open is not named in the capture. Partial capture: 2 sibling sections (about 118 words) outside the main content were left out. _(partial capture)_ | E-07 `docs.python.org` (U-2) | P |
| open() in CPython's Doc/builtins/functions.rst at v3.13.18 (line 1352), the source of the 3.13 page (E-08); the older path Doc/library/functions.rst answered HTTP 404 at that tag. Binary mode returns bytes: files opened with 'b' [quote: return contents as :class:`bytes` objects without any decoding.] (line 1398). On newline: [quote: When reading input from the stream, if *newline* is ``None``, universal] newlines mode is enabled, and the three line endings are translated into a single newline character (lines 1479-1481); when writing with newline None, newline characters [quote: characters written are translated to the system default line separator,] os.linesep (lines 1487-1489); with newline '' or a newline character, no translation (lines 1489-1490). | E-12 `raw.githubusercontent.com` (U-3) | P |
| CPython's Doc/library/io.rst at v3.13.18: text I/O decodes and encodes, with optional [quote: translation of platform-specific newline characters.] (line 65); of binary I/O, [quote: No encoding, decoding, or newline translation is performed.] (line 86), and a binary stream is what open() gives with 'b' in the mode (lines 90-91). | E-18 `raw.githubusercontent.com` (U-3) | P |
| CPython's Doc/library/os.rst at v3.13.18, os.linesep (line 5812): [quote: The string used to separate (or, rather, terminate) lines on the current] platform, a newline character on POSIX and carriage return plus newline on Windows (lines 5815-5816). So text mode on Windows writes each newline character as two bytes. | E-19 `raw.githubusercontent.com` (U-3) | P |
| CPython's Objects/typeobject.c at v3.13.18: PyType_FromSpec (line 4912) is [quote: return _PyType_FromMetaclass_impl(NULL, NULL, spec, NULL, 1);] (line 4914). There, under [quote: /* Set type.__module__ */] (line 4852), when the new type's dict has no __module__ it looks for a dot in the spec's name, [quote: s = strrchr(spec->name, '.');] (line 4858): a dotted name sets __module__, and a name with no dot calls [quote: if (PyErr_WarnFormat(PyExc_DeprecationWarning, 1,] (line 4872) with [quote: "builtin type %.200s has no __module__ attribute",] (line 4873). So 3.13.18 raises the warning each time a type is made from a spec whose name has no dot; whether it is shown is the warning filters' choice (E-20). Since which CPython version it does so is not on this page. | E-13 `raw.githubusercontent.com` (U-4) | P |
| CPython's Doc/library/warnings.rst at v3.13.18, the default warning filter: [quote: In regular release builds, the default warning filter has the following entries] (line 253), first default::DeprecationWarning:__main__ (line 256), then ignore::DeprecationWarning (line 257), so a DeprecationWarning is ignored unless raised from __main__, unless -W, PYTHONWARNINGS or filterwarnings change it (lines 249-251). Test runners: one [quote: will take care of implicitly enabling all warnings when running tests] (line 406), [quote: (the test runner provided by the :mod:`unittest` module does this).] (line 407). | E-20 `raw.githubusercontent.com` (U-4) | P |
| CPython's Python/_warnings.c at v3.13.18: when no Python frame is found for a warning, setup_context uses [quote: globals = interp->sysdict;] (line 905) and [quote: *filename = PyUnicode_FromString("<sys>");] (line 906) with lineno 0 (line 907). So a warning raised with no Python frame on the stack is reported as <sys>:0, the location the torch job's line has. | E-21 `raw.githubusercontent.com` (U-4) | P |
| SWIG's CHANGES.current at tag v4.4.0, [quote: Version 4.4.0 (20 Oct 2025)] (line 15). Entry [quote: 2025-05-10: jschueller, wsfulton] (line 188): [quote: #2881 #3061 #3160 DeprecationWarning fixes when using 'python -Walways'] (line 189), [quote: or if using one of the types being warned about:] (line 190), the third of the three warnings listed being [quote: DeprecationWarning: builtin type swigvarlink has no __module__ attribute] (line 194); [quote: The warning was present if code was generated without using -builtin in 4.3.x.] (line 196) and [quote: The warning was only present if using the Python limited API in 4.2.1 and earlier.] (line 197). The next day's entry (lines 180-183) moves the three types into SWIG's runtime module and renames swigvarlink: [quote: Move the SwigPyObject, SwigPyPacked, SwigVarLink (renamed from] (line 181). So 4.4.0 is the first release read whose changes list the fix (not in 4.3.0 or 4.3.1, E-14, E-15). The entry names SWIG's own issues only, no CPython issue; those issue pages were refused (HTTP 403, this session's GitHub proxy). | E-16 `raw.githubusercontent.com` (U-4) | P |
| SWIG's CHANGES.current at tag v4.3.0, [quote: Version 4.3.0 (20 Oct 2024)] (line 15): no entry names swigvarlink or __module__ (searched). 4.3.0 is the SWIG that generated sentencepiece 0.2.1's wrapper (E-02). | E-14 `raw.githubusercontent.com` (U-4) | P |
| SWIG's CHANGES.current at tag v4.3.1, [quote: Version 4.3.1 (15 Apr 2025)] (line 15): no entry names swigvarlink or __module__ (searched). | E-15 `raw.githubusercontent.com` (U-4) | P |
| SWIG's CHANGES.current at tag v4.5.0, [quote: Version 4.5.0 (06 Aug 2026)] (line 15): no entry names swigvarlink, SwigVarLink or __module__ (searched), so nothing there undoes the 4.4.0 fix. | E-17 `raw.githubusercontent.com` (U-4) | P |
| SWIG's CHANGES.current on master: [quote: Version 4.6.0 (in progress)] (line 15), the changes since the last release. No entry names swigvarlink, SwigVarLink or __module__ (searched). It shows nothing after 4.5.0 that changes the fix in E-16. SWIG's whole CHANGES on master was refused by the keyless transport (served as application/octet-stream), so the releases were read one by one (E-14 to E-17). | E-09 `raw.githubusercontent.com` (U-4) | P |

## Contradictions and how they were resolved

- The report (Overview, F4's cause) says the 0.2.1 binding "turns status errors into `RuntimeError`". E-01 and E-02
  show the type follows the status code (`ToSwigError`): kNotFound OSError, kOutOfRange IndexError, kInvalidArgument
  SyntaxError, any other RuntimeError. T4's controls all gave RuntimeError, so theirs were other codes (inferred).
  Trusted: the code. F4's conclusion, that no C++ exception but a Status is caught, holds.
- SWIG (E-16) says the warning showed with `-Walways` or when one of the types is used; CPython's default filters
  ignore a DeprecationWarning outside `__main__` (E-20). The torch job still prints it after `OK`, at `<sys>:0`, a
  warning with no Python frame (E-21), which matches the wrapper making swigvarlink at teardown (E-02). Open: which
  filter let it through, and why from 27e1e12 on. That diff (read in the fix clone, not a capture) changes no
  filter and starts no subprocess.
- Moved or refused pages: the functions page moved to `builtins/` and captured thin (E-08, not cited); its source at
  v3.13.18 is `Doc/builtins/functions.rst` (E-12; the `library/` path answered 404). SWIG's `CHANGES` was refused
  (served as octet-stream), so each release's `CHANGES.current` was read at its tag (E-14 to E-17, E-09). SWIG
  issues 2881, 3061 and 3160 answered HTTP 403 (this session's GitHub proxy). docs.python.org/3.14 is built for
  3.14.11, this machine has 3.14.6, and their pathlib files are identical.
- Corroboration: U-1, U-3 and U-4 each rest on one host, the owners' own files. Outside the corpus, the installed 0.2.1
  wheel's `sentencepiece.i` and wrapper equal E-01's and E-02's bodies but for one trailing blank line, and name SWIG
  4.3.0. U-2 adds docs.python.org.
- The prior was right except that every status becomes RuntimeError. It did not foresee the moves, and its guess of the
  first CPython to warn is unsettled.

## Known unknowns

None. No unknown is declared KNOWN-UNKNOWN.

## Decision

- F4 (U-1) holds on the code. Every wrapped call, the trainer's too, catches only `sentencepiece::util::Status`. The
  trainer starts its threads in the calling thread, so a failed start escapes the binding. Reword "turns status errors
  into RuntimeError" to "into Python exceptions by status code, and no other C++ exception". Not fetched:
  `std::system_error` from `std::thread` and `std::terminate` (C++ semantics; T4 saw both), and the process semantics
  that the child-process recommendation rests on.
- F9 (U-2): 3.14.6 and 3.14.11 open through `io.open`, looked up at each call, as 3.13.18 does, so a patch of `io.open`
  engages on 3.14 (inferred from the code). That the tests pass on 3.14 still needs a run (not done).
- Windows (U-3), now cited: with newline None, text mode writes each newline as `os.linesep` (CR LF on Windows), and
  binary I/O does no translation. So on Windows F1's binary text has LF where the old text-mode text had CR LF, and
  its hash differs (inferred; not run). Linux is unchanged.
- Remaining risk 7 (U-4): CPython 3.13.18 raises the warning for a `PyType_FromSpec` name with no dot. The 0.2.1
  wrapper (SWIG 4.3.0, no -builtin) names swigvarlink that way and first makes it at teardown, which fits `<sys>:0`
  after `OK` (inferred). SWIG 4.4.0 fixes it, so a wheel generated with 4.4.0 or later would not raise it. Exit codes
  and results are unchanged (the report's observation). Open: the first CPython that raises it, the CPython issue,
  and why from 27e1e12 on (the report's step settles that).
- Out of scope: the C++ standard (no host in the registry carries it), the BPE trainer's file, and 3.12's and 3.14's
  `typeobject.c`.

## Next steps

1. Review the **TODO** sections above (Contradictions, Decision) before handing off.
2. Hand this file to the builder (phase 2). Re-running `node "/home/user/Fetchproof/fetchproof/bin/brief.mjs"`
   redrafts this file while it is unedited; after any edit it refuses without `--force`,
   so your judgements are preserved.

<!-- fetchproof:brief-draft body=91c91f3204e13e21 inputs=1a2529e921fa0959 gate=pass -->
