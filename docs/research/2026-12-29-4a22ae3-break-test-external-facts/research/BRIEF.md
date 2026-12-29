# Brief - Facts the break test of Aidal PR 31 at 4a22ae3 could not observe: what modal 1.7.1's image calls put into the image (and whether a .git folder goes in), whether python -I leaves the script's directory off sys.path in 3.13, the published advisories that affect torch 2.8.0, and Taskmaster-1's domains (ride service among them)

_Auto-drafted 2026-12-29 by `bin/brief.mjs` from the corpus. Sections marked **TODO**
require the reviewing agent's judgement; everything else is assembled from evidence already
in `research/`. While a **TODO** remains, this brief is **not reviewed** and the
handoff is **not approved** - a structurally valid corpus, a reviewed one, and an
approved handoff are three different states._

Reviewed by: agent

**This is the phase-1 to phase-2 handoff.** **Gate: PASS.** The configured research checks passed. Disclosed known unknowns
and gate warnings still apply; PASS does not establish that every claim is correct.

**Gate warnings from this evaluation: 29.**

These findings apply to the whole corpus at the time of this evaluation. Re-run
preflight after edits; this list is not a fresh evaluation of the resulting document.

- **citations/raw-thin** (E-01): E-01's capture is 1 bytes - too thin to carry a claim
- **citations/raw-thin** (E-03): E-03's capture is 1 bytes - too thin to carry a claim
- **citations/raw-thin** (E-13): E-13's capture is 116 bytes - too thin to carry a claim
- **citations/raw-thin** (E-14): E-14's capture is 116 bytes - too thin to carry a claim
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
- **transport-provenance/transport-not-metered** (E-22): E-22 was collected by "http-keyless", not the metered Firecrawl CLI
- **transport-provenance/transport-not-metered** (E-23): E-23 was collected by "http-keyless", not the metered Firecrawl CLI
- **corroboration/one-voice** (U-2): U-2 cites 4 rows across 2 hosts, but after grouping republished copies only githubusercontent.com remains - one voice
- **corroboration/one-voice** (U-4): U-4 cites 2 rows and all are githubusercontent.com - a second reading of one source, which catches a misreading and not a source that is wrong about itself

Whoever you are - another agent, a different model, or a person - read this file
first. You should not need to re-research anything to start work. If something
here is not enough to build from, say which fact is missing rather than guessing
it: that is a phase-1 gap to close, not a phase-2 judgment call.

## The prior, registered before anything was collected

_Ledger seq 1, chained: neither this text nor its place before the evidence
can be changed now. Read it against the findings below - it may well be wrong, and a wrong
prior that was recorded in advance is worth more than a right one remembered afterwards._

> I expect: U-1, and here I had already read the modal 1.7.1 package installed on this machine before collecting, so this part is read, not predicted blind: the launchers call Image.add_local_file(ROOT / file, "/aidal/" + file) for a fixed list of files, with no copy argument (default False: added at container start, not built into a layer), and app.function(include_source=True), which adds the launcher's own file; none calls add_local_dir or add_local_python_source. I expect the tag v1.7.1's modal/_image.py (modal/image.py being only a wrapper) to give add_local_dir an ignore that defaults to [] (nothing ignored, so a .git folder inside the directory goes in), add_local_python_source an ignore of NON_PYTHON_FILES and a skip of dot-prefixed folders, and modal.com's pages to describe copy and ignore but to say nothing about .git. So a run started by these launchers has no .git folder and cannot read the history. U-2, the 3.13 command-line page to say -I implies -E, -P and -s, and that in isolated mode sys.path holds neither the script's directory nor the user's site-packages; -P added in 3.11. U-3, from memory and unsure: CVE-2025-32434 (torch.load with weights_only, fixed 2.6.0), CVE-2025-2953 and CVE-2025-3730 (fixed 2.7.1 and 2.8.0), none affecting 2.8.0, and some late-2025 CVEs that name 2.8.0 as affected with no fix or a 2.9 fix; I do not know which, and expect github.com's pages may be refused here (HTTP 403), which would leave the list unproven. U-4, the Taskmaster README to list six Taskmaster-1 domains: ordering pizza, auto repair appointments, ride service (Uber or Lyft), movie tickets, coffee orders and restaurant reservations; its paper is on arxiv.org, outside this brief's hosts, so not fetched.

## Intent

Nothing is built from this corpus. It holds the external facts that the break test of Aidal pull request #31 (head 4a22ae3) rests on and could not observe, one unknown each: F4's fix, which does not read git at run time because training can run where the repository's files are but not its history (what modal 1.7.1's image calls in the repository's Modal launchers put into the container); probe defect PD-1 (whether `python -I` leaves the script's directory off `sys.path` in 3.13); remaining risk 10 (the published advisories that affect torch 2.8.0, CI's pin); and F1's context (whether Taskmaster-1 has ride-service tasks, and its domains). Done means each is compared with its owner's own page: modal.com and modal-labs/modal-client at the tag of 1.7.1, docs.python.org and python/cpython at v3.13.18, pytorch/pytorch's and GitHub's advisory pages, and google-research-datasets/Taskmaster, fetched keyless, or recorded as not established where no owner's page captured says it. The repository's own launchers are read in the clone at 4a22ae3, not fetched. No dataset text, no dialogue and no credential is captured or quoted.

_What is being built, for whom, and what "done" means. One paragraph, concrete enough
that a builder who has never seen this project can tell whether the thing works._

## What we verified

| Claim | Source | Type |
|---|---|---|
| py/modal/_image.py at tag py/v1.7.1. add_local_file (line 964) defaults copy to False (line 964), says [quote: By default (`copy=False`), the files are added to containers on startup and are not built into the actual Image,] (line 967), and adds one file: [quote: mount = _Mount._from_local_file(local_path, remote_path)] (line 997). add_local_dir (line 1001): copy False (line 1006), ignore defaulting to an empty list (line 1007), described as a predicate or pattern list where True means exclude (lines 1028-1029), and passed on as [quote: mount = _Mount._add_local_dir(Path(local_path), PurePosixPath(remote_path), ignore=_ignore_fn(ignore))] (line 1076). add_local_python_source (line 1080) defaults ignore to NON_PYTHON_FILES (line 1081): [quote: This excludes all dot-prefixed subdirectories or files and all] (line 1097). With copy False the mount is kept as a deferred mount, [quote: self2._deferred_mounts = tuple(base_image._deferred_mounts) + (mount,)] (line 684), and with copy True it is copied into a layer (lines 677-678). No docstring of the three names .git (searched). | E-17 `raw.githubusercontent.com` (U-1) | P |
| py/modal/mount.py at tag py/v1.7.1. A file entry yields its one file: [quote: yield local_file, rel_filename] (line 163). A directory added by Image.add_local_dir has an ignore that defaults to modal.file_pattern_matcher._NOTHING in _Mount._add_local_dir (line 416), is walked whole, [quote: for root, _, files in os.walk(top_dir):] (line 195), and each file is kept [quote: if not self.ignore(rel_local_path):] (line 228); no rule here skips .git or any dot-prefixed path. Python modules are different: module_mount_condition sets [quote: SKIP_DOT_PREFIXED = True] (line 244) and drops a path under a dot-prefixed folder below the module's root (line 259), and a module mount with no ignore uses it, [quote: ignore=self.ignore or module_mount_ignore_condition(base_path),] (line 297). ROOT_DIR is /root (line 47). | E-18 `raw.githubusercontent.com` (U-1) | P |
| py/modal/file_pattern_matcher.py at tag py/v1.7.1: a list of patterns becomes a matcher, [quote: # otherwise, treat input as a sequence of patterns and return a callable pattern matcher for those] (line 247), returned at line 251. The matcher's test is [quote: Check if the file path or any of its parent directories match the patterns.] (line 177): it starts with matched False (line 183), changes it only inside [quote: for pattern in self.patterns:] (line 193) and returns it (line 211), so an empty list ignores nothing. _NOTHING (line 242) is commented [quote: # match everything = ignore nothing]. So add_local_dir with its default ignore adds a directory's .git folder too, unless ignore names it (read from the code; no Modal page says this of .git). | E-19 `raw.githubusercontent.com` (U-1) | P |
| py/modal/_utils/function_utils.py at tag py/v1.7.1. A Function's source is a PACKAGE when its module has a __package__ (lines 236, 259), else a FILE, the case [quote: # python foo/bar/baz.py] (line 262), [quote: self._type = FunctionSourceInfoType.FILE] (line 269). get_entrypoint_mount (line 375) includes [quote: * Implicit mount of the function itself (the module or package that the function is part of)] (line 378): for a package, the top-level package through _from_local_python_packages (line 398, so E-18's dot-prefixed skip applies); for a file, that file alone, [quote: remote_path = ROOT_DIR / module_file.name] (line 406), mounted with _Mount._from_local_file (line 409). The launchers run as `python model/modal_v7.py` and model/ has no __init__.py (read in the clone), so their entrypoint mount is the launcher's own file at /root (inferred from this code; not run). | E-20 `raw.githubusercontent.com` (U-1) | P |
| py/modal/_functions.py at tag py/v1.7.1: include_source defaults to True (line 707), and [quote: entrypoint_mount = info.get_entrypoint_mount() if include_source else {}] (line 761). So include_source=True, as the launchers set it, adds E-20's entrypoint mount and nothing else of the source tree. | E-21 `raw.githubusercontent.com` (U-1) | P |
| py/modal/app.py at tag py/v1.7.1, App.function (line 908): include_source (line 941), [quote: Whether the file or directory containing the Function's source should automatically be included in the] (line 993) [quote: container. When unset, falls back to the App-level configuration, or is otherwise True by default.] (line 994). | E-22 `raw.githubusercontent.com` (U-1) | P |
| Modal's rendered Python SDK reference for Image, latest (the target of E-01's redirect; main's version file says 1.7.1 on this day, E-14). add_local_file: [quote: add_local_file( self , local_path, remote_path, *, copy = False )] (line 75); add_local_dir takes copy = False and ignore defaulting to an empty list (line 141), whose cell reads [quote: Predicate or pattern list for file exclusion (True means exclude). A sequence is converted to a dockerignore-style matcher.] with Default [] (line 210); for both, [quote: By default (`copy=False`), the files are added to containers on startup and are not built into the actual Image,] (line 79). add_local_python_source's ignore defaults to NON_PYTHON_FILES (line 321) and [quote: This excludes all dot-prefixed subdirectories or files and all] .pyc and __pycache__ files (line 273). The .dockerignore defaults (lines 1829, 2417) belong to dockerfile_commands and from_dockerfile, which the launchers do not call. The page does not name .git. | E-10 `modal.com` (U-1) | P |
| Modal's guide on images (rendered, retrieved 2026-12-29), section on add_local_dir and add_local_file: [quote: By default, these files are added to your container as it starts up rather than introducing] (line 133) a new Image layer, and a copy=True argument [quote: to the `add_local_` methods to instead force the files to be included in the built Image.] (line 136). It says nothing on what is ignored by default, and .git is not named in the capture (searched). | E-02 `modal.com` (U-1) | P |
| Modal's guide on project structure, Including local dependencies: [quote: By default, Modal will automatically include the module or package where a] (line 125) Function is defined in all containers that run that Function (line 126); other local modules must be added explicitly, for example with add_local_python_source (lines 129-130); Modal 1.0 stopped automounting imported local packages (lines 132-135). | E-11 `modal.com` (U-1) | P |
| Modal's rendered Python SDK reference for App, latest: App.function's include_source is [quote: Whether the file or directory containing the Function's source should automatically be included in the container. When unset, falls back to the App-level configuration, or is otherwise True by default.] (line 1018), the same text as E-22's docstring at py/v1.7.1. | E-23 `modal.com` (U-1) | P |
| The Python SDK's version file at tag py/v1.7.1: [quote: __version__ = "1.7.1"] (line 12). So py/v1.7.1 is the release CI pins (modal==1.7.1, .github/workflows/offline.yml, read in the clone). The tag v1.7.1 answered 404 for py/modal_version/__init__.py (ledger seq 28). The capture is short because the file is: four lines (preflight's raw-thin warning). | E-13 `raw.githubusercontent.com` (U-1) | P |
| The Python SDK's version file on main, retrieved 2026-12-29: [quote: __version__ = "1.7.1"] (line 12). So on this day main is at 1.7.1, the version the latest reference (E-10, E-23) is presumably built for (inferred; the rendered pages name no version). The capture is short because the file is: four lines. | E-14 `raw.githubusercontent.com` (U-1) | P |
| py/modal/image.py at tag py/v1.7.1 is a wrapper only: [quote: Image = synchronize_api(_Image, target_module=__name__)] (line 13), importing _Image from ._image (line 10). So the docstrings the brief names for modal/image.py are in py/modal/_image.py (E-17). | E-16 `raw.githubusercontent.com` (U-1) | P |
| The modal-client repository's README on main: [quote: This repository contains the source code for] Modal's official SDKs (line 13), and it links its skill at ./py/modal/skills (line 53): the Python SDK lives under py/. That is why the paths under modal/ at tags v1.7.1 and 1.7.1 answered HTTP 404 (ledger seq 5-10, 23-24) and the files were read under py/ at tag py/v1.7.1 (E-13, E-16 to E-22). | E-12 `raw.githubusercontent.com` (U-1) | P |
| The Python SDK's changelog on main: [quote: ### 1.7.1 (2026-12-16)] (line 13), the latest entry. The 1.0.0 entry (line 760) on automounting: [quote: Modal will continue to automatically include the Python module or package where the Function is defined.] (line 768), and [quote: If the Function is defined within a package, the entire directory tree containing the package will be mounted.] (line 768); include_source=False turns that off (line 768). No entry from 1.0.0 to 1.7.1 names .git (searched). | E-15 `raw.githubusercontent.com` (U-1) | P |
| The source of the command-line page at tag v3.13.18 (Doc/using/cmdline.rst): [quote: Run Python in isolated mode. This also implies :option:`-E`, :option:`-P`] (line 318) and -s (line 319); [quote: In isolated mode :data:`sys.path` contains neither the script's directory nor] (line 321) the user's site-packages directory, and all PYTHON* variables are ignored (lines 322-323); added in 3.4 (line 326). -P (line 350): [quote: Don't prepend a potentially unsafe path to :data:`sys.path`:] (line 352), for a script [quote: command line: Don't prepend the script's directory.] (line 356), added in 3.11 (line 364). So `python3 -I model/verify_v9_evidence.py` runs without model/ on sys.path, and a sibling module such as build_v9_english is not importable from there unless it is on sys.path otherwise. | E-06 `raw.githubusercontent.com` (U-2) | P |
| Python's command-line page, rendered as the Python 3.13.18 documentation (the capture's title): -I is [quote: Run Python in isolated mode. This also implies] -E, -P and -s (lines 373-374), and [quote: In isolated mode, Python does not prepend the potentially unsafe path] sys._path0 to sys.path (lines 376-377), added in 3.4 (line 384). Under the script interface: -I runs the script in isolated mode where sys.path [quote: contains neither the script’s directory nor the user’s] site-packages directory (lines 182-184). -P: [quote: Don’t prepend the potentially unsafe path] sys._path0 (line 416), added in 3.11 (line 423). This rendered text names sys._path0 where the v3.13.18 source (E-06) says the script's directory; both mean the script's directory is not put on sys.path. _(partial capture)_ | E-04 `docs.python.org` (U-2) | P |
| The source of the sys.path page at tag v3.13.18 (Doc/library/sys_path_init.rst): [quote: The first entry in the module search path is the directory that contains the] (line 17) input script, if there is one (line 18); [quote: See :option:`-E`, :option:`-I`, :option:`-s` and :option:`-S` for further details.] (line 69). Neither -E nor -s is said to remove the script's directory; -E ignores PYTHON* variables and -s the user's site-packages (E-04 lines 339-341, 468-470). | E-07 `raw.githubusercontent.com` (U-2) | P |
| The rendered page on sys.path's initialisation (Python 3.13.18 documentation): [quote: The first entry in the module search path is the directory that contains the] (line 16) [quote: input script, if there is one. Otherwise, the first entry is the current] (line 17) directory; it points to -E, -I, -s and -S for details (line 70). Partial capture: 2 sibling sections (about 200 words) outside the main block were left out. _(partial capture)_ | E-05 `docs.python.org` (U-2) | P |
| The TM-1-2019 folder's README on master, description of the data: 13,215 task-based dialogs, 5,507 spoken and 7,708 written (line 15), and [quote: Each conversation falls into one of six domains: ordering pizza, creating auto repair appointments, setting up ride service, ordering movie tickets, ordering coffee drinks and making restaurant reservations.] (line 15). It names its paper, [quote: title = {Taskmaster-1:Toward a Realistic and Diverse Dialog Dataset},] (line 24), EMNLP-IJCNLP 2019 (line 26), with no link. Neither README names Uber or Lyft (searched). So ride service is one of Taskmaster-1's six domains; which company a dialogue names is not on these pages. | E-09 `raw.githubusercontent.com` (U-4) | P |
| The Taskmaster repository's README on master: [quote: The Taskmaster corpus consists of three datasets] (line 11), TM-1, TM-2 and TM-3, in over a dozen domains, with TM-1 in the folder TM-1-2019. It lists no domains itself; E-09 does. | E-08 `raw.githubusercontent.com` (U-4) | P |

## Contradictions and how they were resolved

- Paths: modal-labs/modal-client is a monorepo, with the Python SDK under `py/` at tag `py/v1.7.1` (E-12, E-13). The refs
  `v1.7.1` and `1.7.1` answered HTTP 404 (ledger seq 5-10, 23-24, 28). `py/modal/image.py` is a wrapper, and the docstrings
  are in `_image.py` (E-16, E-17). modal.com's `reference/` pages are bare redirects (E-01, E-03, not cited), and
  `sdk/py/1.7.1/` answered 404 (seq 19, 21). So the rendered reference read is `latest` (E-10, E-23), and its text matches
  the tag's. That `latest` is 1.7.1 is inferred (E-14).
- No Modal page names `.git`, so the answer is the tag's code (E-17 to E-19). 1.0.0's changelog says a package's "entire
  directory tree" is mounted (E-15), but 1.7.1's code skips dot-prefixed folders there (E-18, E-20). Trusted: the code.
  The launchers run as scripts, not packages.
- The rendered 3.13 page says "sys._path0" (E-04), and the v3.13.18 rst says the script's directory (E-06). The rendered
  page is probably a later 3.13 build (inferred). Both mean the same; trusted: the tag.
- Corroboration: preflight counts U-2 and U-4 as one voice each. U-1 rests on Modal's docs and Modal's code. Outside the
  corpus, the installed 1.7.1 wheel's eight files equal the tag's captures except for one trailing blank line. The
  corpus is keyless.
- Prior: right on U-1 (partly read before collecting, as it says), on U-2 and on U-4's domains. Neither README names Uber
  or Lyft. U-3 was refused, and the list the prior gave from memory is not used.

## Known unknowns

- **U-3** - Which published security advisories (CVE or GHSA) affect torch 2.8.0, the version CI pins for the CPU job, and in which version is each fixed? (remaining risk 10)
  - Day-one verification: Not established: https://github.com/pytorch/pytorch/security/advisories and https://github.com/advisories?query=ecosystem%3Apip+torch both answered HTTP 403 from this session's proxy, which binds GitHub to the session's configured repositories (ledger seq 15 and 16); the brief allows no other host. Day-one step: on a machine whose GitHub access is not bound that way, open both pages (or `gh api "/advisories?ecosystem=pip&affects=torch@2.8.0"` there) and record each advisory's id, affected range and patched version as the page gives them

## Decision

- F4 (U-1): the ground holds for these launchers. `add_local_file` adds the one file it names, at container start
  (E-17, E-18), and `include_source=True` adds the launcher's own file (E-20, E-21, E-22). No directory is added, so no
  `.git` goes in and a run there cannot read the history (inferred from the code; no container was started). Cite these
  rows in place of F4's "unverified". The limit: `add_local_dir` on the repository root with no ignore would ship `.git`
  (E-17, E-19). From the tree, not a capture: the launchers name no `model/v9-english` file, and `launch()` calls
  `refuse_historical` first. Remaining risk 2 stands.
- PD-1 (U-2): the cause holds. `-I` implies `-P`, which leaves out the script's directory, and `-E` and `-s` do not
  (E-06, E-04, E-07). That this is why `build_v9_english` was missing is inferred.
- Remaining risk 10 (U-3): still unverified. List no advisory from memory, and take the step under Known unknowns.
- F1 (U-4): "setting up ride service" is one of the six domains (E-09), and no company is named. Which tasks the dropped
  dialogues come from stays unchecked.
- Out of scope: Modal's service side, the Taskmaster paper, the dataset's files, and `sys._path0`.

## Next steps

1. Review the **TODO** sections above (Contradictions, Decision) before handing off.
2. Hand this file to the builder (phase 2). Re-running `node "/home/user/Fetchproof/fetchproof/bin/brief.mjs"`
   redrafts this file while it is unedited; after any edit it refuses without `--force`,
   so your judgements are preserved.

<!-- fetchproof:brief-draft body=047d22238919aa02 inputs=d635c4a377e6aa47 gate=pass -->
