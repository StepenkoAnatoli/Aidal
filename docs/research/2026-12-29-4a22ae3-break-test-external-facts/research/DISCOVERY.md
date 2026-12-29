# Discovery Contract - Facts the break test of Aidal PR 31 at 4a22ae3 could not observe: what modal 1.7.1's image calls put into the image (and whether a .git folder goes in), whether python -I leaves the script's directory off sys.path in 3.13, the published advisories that affect torch 2.8.0, and Taskmaster-1's domains (ride service among them)

Started 2026-12-29. This file is the definition of "enough information to build".
`node "/home/user/Fetchproof/fetchproof/bin/preflight.mjs"` reads it and blocks the build until every unknown
below is either `CLOSED` with evidence or `KNOWN-UNKNOWN` with a verification step.

## Build intent

Nothing is built from this corpus. It holds the external facts that the break test of Aidal pull request #31 (head 4a22ae3) rests on and could not observe, one unknown each: F4's fix, which does not read git at run time because training can run where the repository's files are but not its history (what modal 1.7.1's image calls in the repository's Modal launchers put into the container); probe defect PD-1 (whether `python -I` leaves the script's directory off `sys.path` in 3.13); remaining risk 10 (the published advisories that affect torch 2.8.0, CI's pin); and F1's context (whether Taskmaster-1 has ride-service tasks, and its domains). Done means each is compared with its owner's own page: modal.com and modal-labs/modal-client at the tag of 1.7.1, docs.python.org and python/cpython at v3.13.18, pytorch/pytorch's and GitHub's advisory pages, and google-research-datasets/Taskmaster, fetched keyless, or recorded as not established where no owner's page captured says it. The repository's own launchers are read in the clone at 4a22ae3, not fetched. No dataset text, no dialogue and no credential is captured or quoted.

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
| U-1 | In modal 1.7.1 (CI's pin), what do the image calls of the repository's Modal launchers put into the container? `model/modal_v7.py`, `modal_v8.py` and `modal_v8b.py` (read in the clone at 4a22ae3) build `modal.Image.debian_slim(python_version="3.11")` with `apt_install` and `pip_install`, then `image.add_local_file(ROOT / file, "/aidal/" + file)` for a fixed list of 9, 10 and 11 files, with `copy` left at its default, and decorate the training function with `app.function(..., include_source=True)`; none calls `add_local_dir` or `add_local_python_source`, and `modal_guard.py` makes no image call. Does `add_local_dir` add a directory's `.git` folder unless `ignore` names it? So can a training run started through these launchers read the repository's git history? (F4) | F4's fix does not read git at run time on the ground that a Modal run has the repository's files but not its history (marked unverified in the report) | CLOSED | E-17, E-18, E-19, E-20, E-21, E-22, E-10, E-02, E-11, E-23 (E-13, E-14, E-16, E-12, E-15). At py/v1.7.1, add_local_file adds the one file named, by default at container start and not as a layer; include_source=True adds the module or package that defines the Function, which for a launcher run as a script (model/ has no __init__.py) is that launcher's own file at /root (inferred from the code; not run). No directory is added, so no .git folder reaches the container and a run there cannot read the history. add_local_dir's ignore defaults to an empty list, which ignores nothing, so a directory's .git folder goes in unless ignored (read from the code; no Modal page names .git); add_local_python_source and a package's entrypoint mount skip dot-prefixed folders. Not run: a Modal container |
| U-2 | In Python 3.13, does `-I` leave the script's own directory off `sys.path`, with `-I` implying `-E`, `-P` and `-s`, while `-E -s` keep it? (PD-1) | PD-1's cause (`python3 -I model/verify_v9_evidence.py` stopped with ModuleNotFoundError for build_v9_english) is marked unverified | CLOSED | E-06, E-04, E-07, E-05. At v3.13.18 and on the rendered 3.13.18 page, -I implies -E, -P and -s, and in isolated mode sys.path holds neither the script's directory nor the user's site-packages; -P (3.11) for a script does not prepend its directory. The first entry of sys.path is otherwise the script's directory; -E ignores PYTHON* variables and -s the user's site-packages, neither removes it. That this is why build_v9_english was not found is inferred (the module sits beside the script); the run's `-E -s` import is the report's observation |
| U-3 | Which published security advisories (CVE or GHSA) affect torch 2.8.0, the version CI pins for the CPU job, and in which version is each fixed? (remaining risk 10) | remaining risk 10 carries torch 2.8.0's known advisories with contents unverified | KNOWN-UNKNOWN | Not established: https://github.com/pytorch/pytorch/security/advisories and https://github.com/advisories?query=ecosystem%3Apip+torch both answered HTTP 403 from this session's proxy, which binds GitHub to the session's configured repositories (ledger seq 15 and 16); the brief allows no other host. Day-one step: on a machine whose GitHub access is not bound that way, open both pages (or `gh api "/advisories?ecosystem=pip&affects=torch@2.8.0"` there) and record each advisory's id, affected range and patched version as the page gives them |
| U-4 | Does Taskmaster-1 (Google, 2019) include ride-service tasks (ordering a ride, such as Uber or Lyft) among its domains, and what are its domains? (F1's context) | F1's context in the report names ride-service tasks, marked unverified | CLOSED | E-09, E-08. The TM-1-2019 README: each of its 13,215 dialogs falls into one of six domains, ordering pizza, creating auto repair appointments, setting up ride service, ordering movie tickets, ordering coffee drinks and making restaurant reservations. Not established: Uber or Lyft by name (neither README names them; the paper the README cites has no link there and its host is outside this brief's list, so it was not fetched) |

## Questions for the human (maximum 3)

Intent questions only - things no document can answer. Facts never go here; they go in
the table above. If a question's answer is in public documentation, it is a research
task, not a question.

## Already decided

Locked decisions for this project. Do not revisit these without the human.
