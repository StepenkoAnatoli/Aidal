# Discovery Contract - Facts the break test of Aidal PR 35 at b087881 could not observe: whether CPython on Windows can remove a file the same process holds open, and what os.replace guarantees on Windows

Started 2026-12-29. This file is the definition of "enough information to build".
`node "/home/user/Fetchproof/fetchproof/bin/preflight.mjs"` reads it and blocks the build until every unknown
below is either `CLOSED` with evidence or `KNOWN-UNKNOWN` with a verification step.

## Build intent

Nothing is built from this corpus. It holds the external facts that the break test of Aidal pull request #35 (head b087881) could not observe on this Linux machine, one unknown each: finding T3 (on Windows, `train()` in `model/hebrew_fertility.py` cannot remove the training text it holds open, so it raises `PermissionError` and leaves the he-IL text on disk) and fix T2 (the trained `.model` and `.vocab` moved into place with `os.replace`). Done means each is compared with the owners' own pages: docs.python.org/3.13 and python/cpython at tag v3.13.18 on raw.githubusercontent.com, and Microsoft Learn (DeleteFileW, CreateFileW, MoveFileExW, the system error codes and the C runtime's _wopen and _wsopen), fetched keyless, or recorded as not established where no page captured says it. Nothing is run on Windows. No dataset text is captured.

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
| U-1 | On Windows, does removing a file that the same process holds open (CPython 3.13's `os.remove`, `os.unlink`, `pathlib.Path.unlink`) fail, and with which error (`PermissionError`, Windows error 32, a sharing violation)? Does CPython's `open()` on Windows open files without delete sharing (`FILE_SHARE_DELETE`)? (T3: at b087881 `train()` in `model/hebrew_fertility.py` opens the training text with `open(text, "xb")` and, inside `with f:`, calls `remove_own`, which ends in `path.unlink()` while `f` is still open) | T3 says that on Windows this removal fails, so `train()` raises `PermissionError`, the he-IL training text stays on disk and the next run of the candidate stops at it; unverified, this machine is Linux | CLOSED | E-02, E-01, E-03, E-05, E-07, E-08, E-15, E-13, E-06 (E-04, E-10, E-11, E-16, E-09). On Windows, removing a file that is in use raises an exception (the 3.13 os docs). Path.unlink is os.unlink, os.remove is os.unlink, and on Windows that is DeleteFileW. DeleteFileW fails while another handle to the file is open unless that handle was opened with FILE_SHARE_DELETE, and a handle's sharing counts whatever process holds it. The failure becomes an OSError with winerror from GetLastError. CPython maps error 5 and error 32 both to EACCES, which is PermissionError. So T3's PermissionError holds for either code. CPython's open() opens through _wopen, which takes no sharing argument. Not established: which code DeleteFileW gives here (32, ERROR_SHARING_VIOLATION, is inferred: CreateFileW names it only for the opposite conflict); and the share mode _wopen opens with (no page states it; that it lacks FILE_SHARE_DELETE is inferred from E-10, E-11 and E-07 together with E-02). Nothing was run on Windows. Day-one step: on Windows with CPython 3.13, open a file with open(p, "xb") and call os.remove(p) while it is open; read the exception's class and winerror |
| U-2 | What does CPython 3.13's `os.replace` guarantee: is it atomic, and on Windows does it fail when the destination file is open in another handle? (T2: fix 3ae8eb8 moves the run's own `{prefix}.run-<hex>.model` and `.vocab` to `{prefix}.model` and `.vocab` with `os.replace`) | T2's fix rests on the move: whether a reader can see a half-written model, and whether the move can fail on Windows while another run or process has the candidate's model open | CLOSED | E-02, E-01, E-05, E-12, E-14 (E-08, E-15). os.replace replaces an existing file silently if the user has permission, and may fail across filesystems. The docs promise that a successful rename is atomic as a POSIX requirement; nothing is said of Windows. On Windows os.replace is one MoveFileExW call with MOVEFILE_REPLACE_EXISTING and no other flag, and MoveFileExW's page promises no atomicity and says nothing of an open destination. Windows' kernel rename refuses to replace a file that has open handles unless the caller asks for POSIX semantics, and a rename needs DELETE access. Not established: atomicity on Windows; whether MoveFileExW asks for POSIX semantics, and on which Windows releases, so whether os.replace fails while the destination is open elsewhere; and the error code if it does (PermissionError for 5 or 32, E-06). Day-one step: on Windows with CPython 3.13, hold the destination open with open(dst, "rb") in another process and call os.replace(src, dst); read the result |

## Questions for the human (maximum 3)

Intent questions only - things no document can answer. Facts never go here; they go in
the table above. If a question's answer is in public documentation, it is a research
task, not a question.

## Already decided

Locked decisions for this project. Do not revisit these without the human.
