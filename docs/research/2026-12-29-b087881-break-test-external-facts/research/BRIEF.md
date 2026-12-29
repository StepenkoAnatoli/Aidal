# Brief - Facts the break test of Aidal PR 35 at b087881 could not observe: whether CPython on Windows can remove a file the same process holds open, and what os.replace guarantees on Windows

_Auto-drafted 2026-12-29 by `bin/brief.mjs` from the corpus. Sections marked **TODO**
require the reviewing agent's judgement; everything else is assembled from evidence already
in `research/`. While a **TODO** remains, this brief is **not reviewed** and the
handoff is **not approved** - a structurally valid corpus, a reviewed one, and an
approved handoff are three different states._

Reviewed by: agent

**This is the phase-1 to phase-2 handoff.** **Gate: PASS.** The configured research checks passed. Disclosed known unknowns
and gate warnings still apply; PASS does not establish that every claim is correct.

**Gate warnings from this evaluation: 17.**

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
- **hygiene/brief-stale**: research/BRIEF.md was drafted before the contract or evidence last changed - redraft with node /home/user/Fetchproof/fetchproof/bin/brief.mjs

Whoever you are - another agent, a different model, or a person - read this file
first. You should not need to re-research anything to start work. If something
here is not enough to build from, say which fact is missing rather than guessing
it: that is a phase-1 gap to close, not a phase-2 judgment call.

## The prior, registered before anything was collected

_Ledger seq 1, chained: neither this text nor its place before the evidence
can be changed now. Read it against the findings below - it may well be wrong, and a wrong
prior that was recorded in advance is worth more than a right one remembered afterwards._

> I expect: U-1, os.rst at v3.13.18 and docs.python.org/3.13's os page to say that on Windows removing a file that is in use raises an exception, while on Unix the directory entry is removed; Path.unlink at v3.13.18 to call os.unlink; posixmodule.c's unlink on Windows to call DeleteFileW (through a helper for links to directories) and raise OSError from the Windows error; PC/errmap.h to map ERROR_SHARING_VIOLATION (32) to EACCES, and exceptions.rst to say that winerror sets errno on Windows and that EACCES gives PermissionError; fileio.c to open with _wopen on Windows, passing no share flags of its own; Microsoft Learn's DeleteFileW page to say it fails for a file with other handles open for normal I/O, CreateFileW's to say that without FILE_SHARE_DELETE no later open may request delete access and that a conflicting open fails with ERROR_SHARING_VIOLATION, and the error code page to name 32 ERROR_SHARING_VIOLATION, used by another process. I am unsure whether any Learn page says which share mode _wopen uses (I guess read and write, no delete), and expect that part to rest on inference. U-2, os.rst to say os.replace replaces an existing file silently, may fail across filesystems, and that a successful rename is atomic as a POSIX requirement, with nothing said of atomicity on Windows; posixmodule.c to call MoveFileExW with MOVEFILE_REPLACE_EXISTING for replace; MoveFileExW's page to describe the flag and promise no atomicity; I expect no page to say outright that the move fails when the destination is open without delete sharing, so that part may be inferred from CreateFileW's share modes.

## Intent

Nothing is built from this corpus. It holds the external facts that the break test of Aidal pull request #35 (head b087881) could not observe on this Linux machine, one unknown each: finding T3 (on Windows, `train()` in `model/hebrew_fertility.py` cannot remove the training text it holds open, so it raises `PermissionError` and leaves the he-IL text on disk) and fix T2 (the trained `.model` and `.vocab` moved into place with `os.replace`). Done means each is compared with the owners' own pages: docs.python.org/3.13 and python/cpython at tag v3.13.18 on raw.githubusercontent.com, and Microsoft Learn (DeleteFileW, CreateFileW, MoveFileExW, the system error codes and the C runtime's _wopen and _wsopen), fetched keyless, or recorded as not established where no page captured says it. Nothing is run on Windows. No dataset text is captured.

_What is being built, for whom, and what "done" means. One paragraph, concrete enough
that a builder who has never seen this project can tell whether the thing works._

## What we verified

| Claim | Source | Type |
|---|---|---|
| CPython's Doc/library/os.rst at v3.13.18. os.remove (line 2669): [quote: On Windows, attempting to remove a file that is in use causes an exception to] (line 2678), [quote: be raised; on Unix, the directory entry is removed but the storage allocated] (line 2679), and [quote: This function is semantically identical to :func:`unlink`.] (line 2682). os.unlink (line 3679) is the same function under its Unix name (lines 3681-3683). The page names no exception class and no Windows error code. os.replace (line 2762): an existing file at dst [quote: be replaced silently if the user has permission.  The operation may fail] (line 2766) if src and dst are on different filesystems, and [quote: the renaming will be an atomic operation (this is a POSIX requirement).] (line 2768). The atomicity is stated as POSIX's requirement. Nothing is said of atomicity on Windows, or of a destination that is open. For comparison, os.rename: [quote: On Windows, if *dst* exists a :exc:`FileExistsError` is always raised.] (line 2717). | E-02 `raw.githubusercontent.com` (U-1, U-2) | P |
| The rendered os page for 3.13.18 (the capture's title: Python 3.13.18 documentation) says what E-02's source says. os.remove: [quote: On Windows, attempting to remove a file that is in use causes an exception to] (line 3272). On Unix the directory entry is removed and the storage stays until the file is no longer in use (lines 3273-3274). os.replace: [quote: be replaced silently if the user has permission. The operation may fail] (line 3367) across filesystems, and [quote: the renaming will be an atomic operation (this is a POSIX requirement).] (line 3369). Partial capture: 2 sibling sections (about 370 words) were left out; the os.remove and os.replace entries are whole. _(partial capture)_ | E-01 `docs.python.org` (U-1, U-2) | P |
| CPython's Lib/pathlib/_local.py at v3.13.18: Path.unlink is [quote: def unlink(self, missing_ok=False): ... os.unlink(self)] (lines 748-754). It passes on FileNotFoundError only when missing_ok is set (lines 755-757), so every other error of os.unlink reaches the caller unchanged. remove_own's path.unlink() is therefore os.unlink. | E-03 `raw.githubusercontent.com` (U-1) | P |
| CPython's Modules/posixmodule.c at v3.13.18. os.remove is os.unlink (line 6201). On Windows os.unlink does [quote: Windows, success=1, UNIX, success=0 ... result = !Py_DeleteFileW(path->wide);] (lines 6153-6154). Py_DeleteFileW (line 6084) uses RemoveDirectoryW only for a link to a directory, and otherwise calls DeleteFileW: [quote: if (is_directory && is_link) ... return DeleteFileW(lpFileName);] (lines 6111-6114). On failure, path_error(path) (line 6179) does [quote: return PyErr_SetExcFromWindowsErrWithFilenameObject(] (line 1797) with PyExc_OSError and an error code of 0 (line 1798), which is GetLastError's code (E-15). os.replace is [quote: return internal_rename(src, dst, src_dir_fd, dst_dir_fd, 1);] (line 5935). There [quote: int flags = is_replace ? MOVEFILE_REPLACE_EXISTING : 0;] (line 5826) and [quote: result = MoveFileExW(src->wide, dst->wide, flags);] (line 5848). A failure goes to path_error2 (line 5852), the two-filename form of the same call (lines 1808-1809). So os.replace on Windows is one MoveFileExW call with MOVEFILE_REPLACE_EXISTING only: no MOVEFILE_COPY_ALLOWED and no MOVEFILE_WRITE_THROUGH. | E-05 `raw.githubusercontent.com` (U-1, U-2) | P |
| Microsoft Learn, DeleteFileW. Remarks: The DeleteFile [quote: function fails if an application attempts to delete a file that has other handles open for normal I/O or as a memory-mapped file] (line 265), and the same line adds that FILE_SHARE_DELETE [quote: must have been specified when other handles were opened] (line 265). It also [quote: function marks a file for deletion on close. Therefore, the file deletion does not occur until the last handle to the file is closed.] (line 267). And [quote: The use of POSIX delete causes the file to be deleted while handles remain open.] (line 269). The page names the error codes for a missing file and a read-only file (line 245), but not for a file with other handles open. Partial capture: 3 sibling sections (about 68 words) outside the main content were left out. _(partial capture)_ | E-07 `learn.microsoft.com` (U-1) | P |
| Microsoft Learn, CreateFileW, dwShareMode. FILE_SHARE_DELETE (line 307) [quote: Enables subsequent open operations on a file or device to request delete access.] (line 308), [quote: Otherwise, no process can open the file or device if it requests delete access.] (line 309). [quote: Delete access allows both delete and rename operations.] (line 312). A sharing mode that conflicts with an open handle's access makes CreateFile fail and GetLastError return ERROR_SHARING_VIOLATION (lines 285-288). [quote: The sharing options for each open handle remain in effect until that handle is closed, regardless of] (line 295) process context (line 296). So the same process's own handle counts as much as another process's. The page names ERROR_SHARING_VIOLATION for the conflict in this direction. For the other direction, an access request (such as delete) that conflicts with an open handle's sharing mode, it says only [quote: You cannot request an access mode that conflicts with the sharing mode that is specified by the] (line 269), with no error code. Partial capture: 3 sibling sections (about 68 words) were left out. _(partial capture)_ | E-08 `learn.microsoft.com` (U-1, U-2) | P |
| CPython's Doc/c-api/exceptions.rst at v3.13.18. PyErr_SetFromWindowsErr: [quote: *ierr* of ``0``, the error code returned by a call to :c:func:`!GetLastError`] (line 248) is used instead. Then [quote: then it constructs a :exc:`OSError` object with the :attr:`~OSError.winerror`] (line 251) attribute set to the error code (line 252). The Exc and WithFilenameObject forms that posixmodule.c calls (E-05) add the exception type (lines 260-263) and the filename (lines 279-284), and WithFilenameObjects a second one (lines 289-292). | E-15 `raw.githubusercontent.com` (U-1, U-2) | P |
| CPython's Doc/builtins/exceptions.rst at v3.13.18 (Doc/library/exceptions.rst answered HTTP 404 at that tag; the rendered os page links ../builtins/exceptions.html). OSError's constructor [quote: The constructor often actually returns a subclass of :exc:`OSError`, as] (line 375), and the subclass depends on the final errno (lines 376-377). [quote: Under Windows, if the *winerror* constructor argument is an integer,] (line 391), errno is determined from the Windows error code (line 392). PermissionError (line 811) [quote: Corresponds to :c:data:`errno` :py:const:`~errno.EACCES`,] (line 815), and to EPERM and ENOTCAPABLE (line 816). | E-13 `raw.githubusercontent.com` (U-1) | P |
| CPython's PC/errmap.h at v3.13.18, winerror_to_errno (line 10). Both [quote: case ERROR_ACCESS_DENIED: // 5] (line 85) and [quote: case ERROR_SHARING_VIOLATION: // 32] (line 100) are in the group that ends [quote: case 35: // 35 (undefined) ... return EACCES;] (lines 111-112). So a Windows error of 5 or of 32 gives errno EACCES. | E-06 `raw.githubusercontent.com` (U-1, U-2) | P |
| CPython's Modules/_io/fileio.c at v3.13.18. FileIO's init builds the open flags from the mode: 'x' sets [quote: flags \|= O_EXCL \| O_CREAT;] (line 331), O_BINARY where defined (line 380), and on Windows [quote: flags \|= O_NOINHERIT;] (line 384). With no opener it opens the file on Windows with [quote: self->fd = _wopen(widename, flags, 0666);] (line 410): the C runtime's _wopen, which takes no sharing argument (E-10). No CreateFileW call or share mode is in this path. So train()'s open(text, "xb") opens the training text through _wopen. That open() in binary mode builds on a FileIO is E-16; that this FileIO is the raw stream under the BufferedWriter is inferred from E-16. | E-04 `raw.githubusercontent.com` (U-1) | P |
| Microsoft Learn, _open, _wopen (served as view=msvc-180). _wopen takes a file name, oflag and pmode, and no sharing argument (lines 222-226). Its EACCES row includes the case where the [quote: file's sharing mode doesn't allow the specified operations] (line 254). The remarks and the oflag table (lines 266-322) name no sharing mode that _wopen opens with. Only the _O_CREAT plus _O_TEMPORARY row speaks of deletion by others: [quote: To preserve legacy behavior for app-compatibility, other processes aren't prevented from deleting this file.] (line 298). CPython does not pass _O_TEMPORARY (E-04). Partial capture: 3 sibling sections (about 68 words) were left out. _(partial capture)_ | E-10 `learn.microsoft.com` (U-1) | P |
| Microsoft Learn, _sopen, _wsopen (served as view=msvc-180), the C runtime's open with a sharing flag. [quote: The argument *`shflag`* is a constant expression consisting of one of the following manifest constants, which are defined in `<share.h>`.] (line 340). The four are _SH_DENYRW, _SH_DENYWR, _SH_DENYRD and _SH_DENYNO, [quote: Permits read and write access.] (line 355). None names delete sharing. The page has the same _O_TEMPORARY sentence as E-10 (line 308). Partial capture: 3 sibling sections (about 68 words) were left out. _(partial capture)_ | E-11 `learn.microsoft.com` (U-1) | P |
| open() in CPython's Doc/builtins/functions.rst at v3.13.18 (line 1352). 'x' is [quote: open for exclusive creation, failing if the file already exists] (line 1385). In write binary mode open() returns an io.BufferedWriter (lines 1525-1526). [quote: disabled, the raw stream, a subclass of :class:`io.RawIOBase`,] (line 1528) is io.FileIO (line 1529). The page names no sharing mode for Windows. | E-16 `raw.githubusercontent.com` (U-1) | P |
| Microsoft Learn, System Error Codes (0-499): ERROR_SHARING_VIOLATION (line 412) is [quote: 32 (0x20) ... The process cannot access the file because it is being used by another process.] (lines 414-416). ERROR_ACCESS_DENIED (line 250) is 5 (line 252), [quote: Access is denied.] (line 254). Partial capture: 3 sibling sections (about 68 words) were left out. _(partial capture)_ | E-09 `learn.microsoft.com` (U-1) | P |
| Microsoft Learn, MoveFileExW (last updated 2023-06-01, line 571). MOVEFILE_REPLACE_EXISTING (line 307): [quote: If a file named *lpNewFileName* exists, the function replaces its contents with] (line 308) the contents of the existing file, provided the ACL requirements are met (lines 309-310). An existing directory there is an error (line 312). A destination on another drive needs MOVEFILE_COPY_ALLOWED (lines 253-255), and with that flag the move is a copy and a delete (lines 285-287). MOVEFILE_WRITE_THROUGH: [quote: The function does not return until the file is actually moved on the disk.] (line 315). Remarks: [quote: To delete or rename a file, you must have either delete permission on the file or delete child permission in] (line 382). The page says nothing of atomicity and nothing of a destination that is open: searched for atomic, sharing and in use, and handle occurs only in the delete-permission remark (lines 385-387). Partial capture: 3 sibling sections (about 68 words) were left out. _(partial capture)_ | E-12 `learn.microsoft.com` (U-2) | P |
| Microsoft Learn, FILE_RENAME_INFORMATION (ntifs.h, the kernel's rename request). [quote: Renaming a file requires DELETE access to the file so that the directory entry can be removed from the current parent directory, as well as the appropriate access to create the new entry in the new parent directory file.] (line 308). Special rules for renaming open files: [quote: A file cannot be renamed if it has any open handles, unless it is only open because of a batch opportunistic lock (oplock) and the batch oplock can be broken immediately.] (line 338), and [quote: A file cannot be renamed if a file with the same name exists and has open handles (except in the batch-oplock case described earlier).] (line 340). The flag FILE_RENAME_POSIX_SEMANTICS (line 256), used with FILE_RENAME_REPLACE_IF_EXISTS, does [quote: allow replacing a file even if there are existing handles to it.] (line 256). Even with ReplaceIfExists a rename fails if the target is a directory, a read-only file or a currently executing file (line 330). The page does not say which of these requests MoveFileExW makes, or with which flags. Partial capture: 3 sibling sections (about 68 words) were left out. _(partial capture)_ | E-14 `learn.microsoft.com` (U-2) | P |

## Contradictions and how they were resolved

- The file name. The brief names `model/train_hebrew_tokenizer.py`, which does not exist at b087881. The code is
  `model/hebrew_fertility.py` (`remove_own`, `train`). `os.replace` is added by fix 3ae8eb8, in the fix clone. I
  trusted the repository.
- DeleteFileW says it "fails" while other handles are open (E-07, line 265), yet a "POSIX delete" deletes the file
  "while handles remain open" (line 269). Line 265 resolves it: those handles must have FILE_SHARE_DELETE. POSIX
  delete changes when the name goes, not whether a handle without delete sharing blocks the delete (inferred).
- The error code. T3 suggests 32. DeleteFileW's page names no code for this case, and CreateFileW names
  ERROR_SHARING_VIOLATION only for the opposite conflict (E-08). The code stays open, but the class does not depend
  on it: 5 and 32 both map to EACCES (E-06), which gives PermissionError (E-13).
- Atomicity. Python's atomic rename is "(this is a POSIX requirement)" (E-01, E-02), and MoveFileExW promises none
  (E-12). Read together: guaranteed on POSIX, not documented on Windows.
- Corroboration: two owners, CPython (docs.python.org and its repository) and Microsoft Learn; E-01 and E-02 agree.
  No third party was read.
- The prior was right on CPython. It did not expect E-14's rule that an open destination blocks a replace unless
  POSIX semantics are asked for, or that error 5 also maps to EACCES.

## Known unknowns

None. No unknown is declared KNOWN-UNKNOWN.

## Decision

- T3 (U-1) holds. On Windows a file in use cannot be removed (E-01, E-02). Path.unlink and os.remove are DeleteFileW
  (E-03, E-05), which fails while a handle without FILE_SHARE_DELETE is open, the process's own included (E-07, E-08).
  The result is PermissionError for code 5 or 32 (E-15, E-06, E-13). Reword "error 32" to "PermissionError (winerror
  32 or 5)". In `train()` at b087881 (read, not run), `remove_own` runs inside `with f:` before f is closed. So
  `path.unlink()` raises, `train_or_failed` passes it on (it catches only RuntimeError), and the text stays; the next
  run stops at `FileExistsError`. That open() lacks delete sharing is inferred from _wopen taking no share flag (E-04,
  E-10, E-11).
- T2 (U-2): os.replace is atomic on POSIX (CI's Linux). On Windows it is one MoveFileExW call with REPLACE_EXISTING
  (E-05), and its atomicity is undocumented (E-12). The source and destination share a folder, so there is no copy
  fallback. Whether the move fails while another process holds `{prefix}.model` open is not documented: it depends on
  POSIX rename semantics (E-14). A failure raises inside `train()`'s try, and the finally then removes the run's model
  files and the text (3ae8eb8, read). New and not fetched: a file with open handles cannot be renamed (E-14, line 338).
  So if `SentencePieceProcessor(model_file=own.model)` keeps `own.model` open on Windows, the move fails. Sentencepiece
  is outside this registry.
- Out of scope: any run on Windows (the day-one steps are in DISCOVERY.md), the UCRT source, and how MoveFileExW works
  inside.

## Next steps

1. Review the **TODO** sections above (Contradictions, Decision) before handing off.
2. Hand this file to the builder (phase 2). Re-running `node "/home/user/Fetchproof/fetchproof/bin/brief.mjs"`
   redrafts this file while it is unedited; after any edit it refuses without `--force`,
   so your judgements are preserved.

<!-- fetchproof:brief-draft body=2545a12ce2a2f456 inputs=55daadba2ca5a30a gate=pass -->
