# Brief - Facts the break test of Aidal PR 37 at 6a9df8e could not observe: how GitHub Actions runs a shell: python step, whether the github context carries the token, case in workflow keys, reusable workflows in another repository and action paths; whether IPython's %time, %timeit and %prun run their statement as Python and how it joins a continued ! or % line; the OpenPGP and PuTTY private key headers

_Auto-drafted 2026-12-29 by `bin/brief.mjs` from the corpus. Sections marked **TODO**
require the reviewing agent's judgement; everything else is assembled from evidence already
in `research/`. While a **TODO** remains, this brief is **not reviewed** and the
handoff is **not approved** - a structurally valid corpus, a reviewed one, and an
approved handoff are three different states._

Reviewed by: agent

**This is the phase-1 to phase-2 handoff.** **Gate: PASS.** The configured research checks passed. Disclosed known unknowns
and gate warnings still apply; PASS does not establish that every claim is correct.

**Gate warnings from this evaluation: 20.**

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
- **capture-completeness/partial-only** (U-2): U-2 rests solely on partial captures (omitted: 2 sibling section(s) totalling ~29 words were outside the page's main content and are not in this capture; 2 sibling section(s) totalling ~29 words were outside the page's main content and are not in this capture)
- **corroboration/one-voice** (U-2): U-2 cites 2 rows and all are github.com - a second reading of one source, which catches a misreading and not a source that is wrong about itself

Whoever you are - another agent, a different model, or a person - read this file
first. You should not need to re-research anything to start work. If something
here is not enough to build from, say which fact is missing rather than guessing
it: that is a phase-1 gap to close, not a phase-2 judgment call.

## The prior, registered before anything was collected

_Ledger seq 1, chained: neither this text nor its place before the evidence
can be changed now. Read it against the findings below - it may well be wrong, and a wrong
prior that was recorded in advance is worth more than a right one remembered afterwards._

> I expect: U-1: the workflow syntax page's shell table has a python row that runs the step's script with the python command (python {0}), and the runner's ScriptHandlerHelpers maps python to a .py script file; so a shell: python step runs as Python. U-2: the contexts page lists github.token as a property of the github context, functionally the GITHUB_TOKEN secret, and warns that the whole github context includes sensitive information such as github.token and to be cautious when printing or exporting it; the expressions page says toJSON returns a pretty-printed JSON of a value, for debugging contexts. U-3: the magics page and execution.py document %time and %timeit as timing a Python statement or expression and %prun as running a statement through the profiler; the code execs the statement with the shell's user_ns as globals; %timeit's options are -n -r -t -c -p -q -o, with no -s, so %%timeit -s is refused as an unknown option by parse_options (a UsageError), while in cell mode the rest of the first line is setup code that is executed but not timed. U-4: inputtransformer2.py's assemble_continued_line says it allows %magic and !system commands to be continued over several lines, joining lines that end in a backslash; I do not expect a rendered docs page to say so. U-5: I expect no page to say keys, event names or permission levels are read without regard to case; the pages spell them in lower case; the runner's converter matches step keys with a C# switch, which is case-sensitive, but that is the runner, not the service that parses workflow files. U-6: the reusing workflows page allows {owner}/{repo}/.github/workflows/{filename}@{ref}, from public repositories or ones the caller's settings allow, and says actions in the called workflow run as part of the caller (checkout checks out the caller's repository), with the caller's github context; the workflow syntax page documents {owner}/{repo}/{path}@{ref} for an action in a subdirectory, but no page says what a path of . means. U-7: RFC 9580 section 6.2 lists BEGIN PGP PRIVATE KEY BLOCK, surrounded by five dashes; RFC 4880 the same; the PuTTY manual's PPK appendix says the first line is PuTTY-User-Key-File-3: followed by the algorithm name, and documents version 2 files as PuTTY-User-Key-File-2. Not knowable here: how GitHub's service parses keys in another case, and what the runner does with a path of .

## Intent

Nothing is built from this corpus. It holds the external facts that the break test of Aidal pull request #37 (head 6a9df8e) rests on beyond what its counterexample scripts show. The PR's `model/test_security.py` reads the CI workflow (`workflow_problems`, `ci_problems`), searches shell text and notebook cells for checkpoint loads (`loading_problems`, `notebook_cells`) and scans tracked files for credentials; SECURITY.md describes what they guarantee. The scripts show what the check misses (H2, H3, H5, H9, H14, H18, H20); whether each miss matters on GitHub Actions, in IPython or for a real key file is an external fact, one unknown each. Done means each is cited from its owner's page (docs.github.com, the actions/runner repository at a tag, IPython's documentation and its source at the 9.0.0 tag the check cites, the OpenPGP RFC on rfc-editor.org, the PuTTY manual), or recorded as not established where no owner's page states it.

_What is being built, for whom, and what "done" means. One paragraph, concrete enough
that a builder who has never seen this project can tell whether the thing works._

## What we verified

| Claim | Source | Type |
|---|---|---|
| GitHub's workflow syntax reference as served on 2026-12-29. U-1: under `jobs.<job_id>.steps[*].shell` (line 2328), [quote: The shell command that is run internally executes a temporary file that contains the commands specified in the `run` keyword.] (line 2330); its table gives for the parameter `python`, on all platforms, [quote: Executes the python command.] with `python {0}` as the command run internally (line 2337), and its [quote: Example: Running an inline Python script] sets `shell: python` over a Python `run` block (lines 2377 to 2386). A custom shell is allowed too: [quote: GitHub interprets the first whitespace-delimited word of the string as the command, and inserts the file name for the temporary script at `{0}`.] (line 2389), so a template such as `python3 {0}` also runs the step as Python. U-5: it spells the permission levels in lower case, [quote: you can assign one of the access levels: `read` (if applicable), `write`, or `none`.] (line 905), and `read-all` or `write-all` (line 955); it states case insensitivity only for particular values: [quote: The concurrency group name is case insensitive.] (line 1087), matrix variable names (line 2701), and a `with` input, whose variable is [quote: prefixed with `INPUT_` and converted to upper case.] (line 2439). It says nothing of case for keys such as `uses` or `permissions`, for event names or for permission levels. U-6: a job's `uses` takes [quote: `{owner}/{repo}/.github/workflows/{filename}@{ref}` for reusable workflows in public and private repositories.] (line 3162); a step's action may be `{owner}/{repo}/{path}@{ref}` (line 2159), [quote: A subdirectory in a public GitHub repository at a specific branch, ref, or SHA.] (line 2161), for example `actions/aws/ec2@main` (line 2167). The page gives no path of `.` and does not say what one resolves to. It also documents a same-repository form: [quote: The `$/` prefix is the self repository reference.] (line 2174), for an action, and `$/.github/workflows/{filename}` for a reusable workflow (line 3160), [quote: This syntax is not available in GitHub Enterprise Server.] (line 3160). _(partial capture)_ | E-01 `docs.github.com` (U-1) | P |
| The runner's ScriptHandlerHelpers.cs at the v2.321.0 tag: the default arguments per shell are [quote: private static readonly Dictionary<string, string> _defaultArguments = new(StringComparer.OrdinalIgnoreCase)] (line 21), among them [quote: ["python"] = "{0}"] (line 28), and the script file extensions [quote: ["python"] = ".py"] (line 38). So a `shell: python` step's `run` text is written to a .py file whose path is python's only argument, as E-01's `python {0}` says. Both tables are keyed with OrdinalIgnoreCase, so the runner looks up `Python` as `python` (read from the comparer, not run). | E-02 `raw.githubusercontent.com` (U-1) | P |
| GitHub's contexts reference: the `github` context's property `github.token` is [quote: A token to authenticate on behalf of the GitHub App installed on your repository. This is functionally equivalent to the `GITHUB_TOKEN` secret.] (line 273), and [quote: This context property is set by the Actions runner, and is only available within the execution `steps` of a job. Otherwise, the value of this property will be `null`.] (line 273). The page warns twice (lines 158 and 231): [quote: When using the whole `github` context, be mindful that it includes sensitive information such as `github.token`. GitHub masks secrets when they are printed to the console, but you should be cautious when exporting or printing the context.] The first warning stands in its [quote: Example: printing context information to the log] (line 151), which passes `${{ toJson(github) }}` to a step through an env variable and echoes it (lines 160 to 169). So in a job's steps the whole `github` context holds the token, and rendering it puts the token in the output, where the console masks it; the page does not say what protects a copy exported elsewhere. _(partial capture)_ | E-03 `docs.github.com` (U-2) | P |
| GitHub's expressions reference: under `toJSON(value)` (line 189), [quote: Returns a pretty-print JSON representation of `value`. You can use this function to debug the information provided in contexts.] (line 191). On case it says [quote: GitHub ignores case when comparing strings.] (line 85), and that `contains`, `startsWith` and `endsWith` are not case sensitive (lines 121, 143, 153): rules for values compared in an expression, not for workflow keys, event names or permission levels. _(partial capture)_ | E-04 `docs.github.com` (U-2) | P |
| IPython's documentation of its built-in magics as ipython.readthedocs.io/en/stable serves it on 2026-12-29; its title names IPython 9.19.0. `%prun`: [quote: Run a statement through the python code profiler.] (line 1595), and [quote: Namespaces are internally managed to work correctly; profile.run] cannot be used in IPython (line 1616). `%time`: [quote: Time execution of a Python statement or expression.] (line 2625), with one option, `--no-raise-error` (line 2622), and [quote: Any remaining arguments will be treated as code to run.] (line 2704). `%timeit`: [quote: Time execution of a Python statement or expression using the timeit] module (line 2725); its options are -n, -r, -t, -c, -p, -q, -o and -v (lines 2740 to 2777), and there is no -s. In cell mode [quote: the statement in the first line is used as setup code] (line 2733), [quote: (executed but not timed) and the body of the cell is timed.] (line 2734). The page says nothing of a `!` or `%` line that ends in a backslash. _(partial capture)_ | E-09 `ipython.readthedocs.io` (U-3, U-4) | P |
| IPython's execution.py at the 9.0.0 tag, the version model/test_security.py cites. `%prun`: [quote: arg_str = self.shell.transform_cell(arg_str)] (line 331), then [quote: return self._run_with_profiler(arg_str, opts, self.shell.user_ns)] (line 332), which runs [quote: prof = prof.runctx(code, namespace, namespace)] (line 354). `%timeit` takes the options [quote: line, "n:r:tcp:qo", posix=False, strict=False, preserve_non_opts=True] (line 1146), no s among them; in cell mode [quote: ast_setup = self.shell.compile.ast_parse(transform(stmt))] (line 1174), the rest of the first line compiled as setup, and the timer is made with [quote: glob = self.shell.user_ns] (line 1210) and [quote: exec(code, glob, ns)] (line 1219). `%time`: [quote: expr = self.shell.transform_cell(line)] (line 1334), then [quote: exec(code, glob, local_ns)] (line 1384), with `glob = self.shell.user_ns` (line 1369). So at 9.0.0 all three run their statement as Python with the user's namespace as its globals. At 9.0.0 `%time` parses no options; the `--no-raise-error` of E-09 is of a later release. | E-10 `raw.githubusercontent.com` (U-3) | P |
| IPython's magic.py at the 9.0.0 tag: Magics.parse_options calls [quote: opts, args = getopt(argv, opt_str, long_opts)] (line 683), and on [quote: except GetoptError as e:] (line 684) it raises a UsageError (line 685). getopt is the standard library's (line 25), which raises GetoptError for an option the spec does not list. So `%%timeit -n1 -r1 -s import torch as t`, whose -s is not in "n:r:tcp:qo" (E-10), stops with a UsageError before any of it runs (read from the code; not run, IPython is not installed here). | E-11 `raw.githubusercontent.com` (U-3) | P |
| IPython's inputtransformer2.py at the 9.0.0 tag: find_end_of_continued_line, [quote: Find the last line of a line explicitly extended using backslashes.] (line 159), loops while the line ends in a backslash and a newline (line 164); assemble_continued_line: [quote: Continued lines are lines ending in ``\``, and the line following the last] (line 173), and [quote: Used to allow ``%magic`` and ``!system`` commands to be continued over] multiple lines (lines 190, 191); it joins the pieces with one space, each without its backslash: [quote: return ' '.join([p.rstrip()[:-1] for p in parts[:-1]]  # Strip backslash+newline] (line 194). EscapedCommand.transform, which turns a `!` or `%` line into its call, does [quote: end_line = find_end_of_continued_line(lines, start_line)] (line 445) and [quote: line = assemble_continued_line(lines, (start_line, start_col), end_line)] (line 446); so do the assignment forms `x = %magic` and `x = !cmd` (lines 267, 268, 325, 326). So IPython 9.0.0 joins a `!` or `%` line ending in a backslash with the next line before running it. Only a backslash directly before the line end counts (the endswith test): one followed by a space does not continue the line. | E-12 `raw.githubusercontent.com` (U-4) | P |
| IPython's documentation page on input transformation, 9.19.0: [quote: Then IPython runs its own transformations to handle its special syntax, like] `%magics` and `!system` commands (lines 76, 77), which it does not expose for extension. The page says nothing of a backslash at a line's end; the joining rule is only in the source (E-12). _(partial capture)_ | E-13 `ipython.readthedocs.io` (U-4) | P |
| RFC 9580, OpenPGP, which [quote: Obsoletes: 4880, 5581, 6637] (line 15). Section 6.2.1, Armor Header Line: [quote: An Armor Header Line consists of the appropriate header line text] [quote: surrounded by five (5) dashes (-, 0x2D) on either side of the header] line text (lines 4360, 4361); Table 16 gives the header BEGIN PGP PRIVATE KEY BLOCK, its text split over two table rows, [quote: Used for armoring private keys.] (line 4375). The RFC's sample secret key opens with [quote: -----BEGIN PGP PRIVATE KEY BLOCK-----] (line 7876). [quote: Note that all of these Armor Header Lines are to consist of a] complete line, starting at the beginning of a line (lines 4384 to 4387). | E-14 `rfc-editor.org` (U-7) | P |
| RFC 4880, which RFC 9580 obsoletes (E-14), section 6.2: the header line text has five dashes on either side (lines 3026, 3027), and the list holds [quote: BEGIN PGP PRIVATE KEY BLOCK] (line 3045), [quote: Used for armoring private keys.] (line 3046). It also records an older header: PGP 2.x, exporting a private key, generates the header [quote: PGP SECRET KEY BLOCK" instead of "BEGIN PGP PRIVATE KEY BLOCK".] (lines 4707, 4708). So a PGP 2.x private key opens with -----BEGIN PGP SECRET KEY BLOCK-----. | E-15 `rfc-editor.org` (U-7) | P |
| The PuTTY 0.85 manual, Appendix C, PPK file format, C.2 Outer layer: [quote: The first few lines identify it as a PPK, and give some initial data about what's stored in it and how.] (line 89); the first is [quote: PuTTY-User-Key-File-**version**: **algorithm-name**] (line 91), and [quote: **version** is a decimal number giving the version number of the file format itself. The current file format version is 3.] (line 96). C.5.1: [quote: PPK version 2 was used by PuTTY 0.52 to 0.74 inclusive.] (line 283); C.5.2: version 1 [quote: was never used by a released version of PuTTY.] (line 316). So a .ppk file's first line is PuTTY-User-Key-File-3: followed by the key algorithm's name, or PuTTY-User-Key-File-2: for a key from PuTTY 0.52 to 0.74. | E-18 `the.earth.li` (U-7) | P |
| The PuTTY manual's contents; the latest URL named in the plan resolved to the 0.85 release's manual. [quote: Appendix C: PPK file format] (line 304); Appendix H is the authentication plugin protocol (line 372), so E-17 is not the PPK format and E-18 is. | E-16 `the.earth.li` (U-7) | P |

## Contradictions and how they were resolved

- IPython's two versions. The stable docs (E-09, E-13) are IPython 9.19.0; the source read (E-10 to E-12) is the 9.0.0
  tag that model/test_security.py cites. They agree that `%timeit` has no -s and that cell mode takes setup code from the
  first line, but 9.19.0 documents options 9.0.0 lacks: `%time --no-raise-error` (with "Any remaining arguments will be
  treated as code to run") and `%timeit -v <V>`. Read as a version difference, not a disagreement. The 9.19.0 source
  could not be fetched (HTTP 404 for that tag on raw.githubusercontent.com), so the namespace (U-3) and line-joining
  (U-4) facts are established at 9.0.0 only.
- H5's `%%timeit -n1 -r1 -s import torch as t` case against the pages. Neither version lists -s (E-09, E-10), and
  parse_options turns getopt's error for an unlisted option into a UsageError (E-11), so IPython refuses that cell before
  running any of it (read from the code, not run). The setup line itself is real: in cell mode the rest of the first
  line after the options is compiled and executed as setup (E-09, E-10). The probe's form is wrong; the gap it points at
  is not.
- `github.token` in the whole context. E-03 says the property is set by the runner and only available in a job's
  `steps`, `null` elsewhere. So `toJSON(github)` carries the token where a step renders it (`run`, a step's `env` or
  `with`), not in a job-level expression. The console masks it (E-03); no page says what protects a copy written to a
  file, an output or another service.
- OpenPGP headers. RFC 9580 (E-14) and RFC 4880 (E-15) agree on `BEGIN PGP PRIVATE KEY BLOCK` between five dashes;
  RFC 4880 adds that PGP 2.x writes `BEGIN PGP SECRET KEY BLOCK` for a private key. Not a disagreement: a second,
  older header that H14's proposed pattern does not match.
- PuTTY. The plan guessed Appendix H for the PPK format; in the 0.85 manual it is Appendix C (E-16, E-18) and H is the
  plugin protocol (E-17, kept and not cited). The latest-release URL resolved to 0.85.
- Shells. The workflow syntax page (E-01) and the runner (E-02) agree: python runs a .py temporary file as
  `python {0}`. The runner looks shells up without regard to case; no page says whether the service accepts
  `shell: Python`.
- Corroboration. Each unknown rests on its owner: GitHub (docs.github.com, and for U-1, U-5 and U-6 the actions/runner
  source, another reading by the same owner), IPython (its docs and its source), the RFC Editor for OpenPGP and the
  PuTTY manual for .ppk. U-2 rests on docs.github.com alone (the gate's one-voice warning). For behaviour an owner
  defines, the owner is the source; no independent corroboration was sought.
- The prior. Right on U-1, U-2, U-4, the -s refusal in U-3 and the two headers in U-7. Not expected: the stable docs at
  9.19.0 with `--no-raise-error` and `-v`, the PGP 2.x SECRET header, GitHub's `$/` same-repository references (E-01),
  and that the custom-shell template lets any command run the script. The sentence I expected on whose repository an
  action in a called workflow checks out is not in the captured pages.

## Known unknowns

- **U-5** - Does GitHub read workflow keys (`uses`, `permissions`), event names (`pull_request_target`) and permission levels without regard to case? (H18)
  - Day-one verification: Not established: no page says. E-01, E-05: keys, event names and permission levels are spelled in lower case, and case insensitivity is stated only for concurrency group names, matrix variable names and INPUT_ variables; E-04: string comparison in expressions ignores case. E-08: the runner's step converter matches step keys with a C# string switch, but the service that parses workflow files is not public. Day-one step: in a throwaway repository push one workflow per spelling (Uses: in a step, Pull_Request_Target and PULL_REQUEST_TARGET under on:, Permissions: with contents: WRITE) and read whether GitHub reports an invalid workflow or runs it, and with which token permissions
- **U-6** - May a job call a reusable workflow in another repository (`uses: owner/repo/.github/workflows/file.yml@ref`), and whose code then runs? Does GitHub document a path form such as `actions/checkout/.@v4` (an action in a subdirectory of a repository: `{owner}/{repo}/{path}@{ref}`)? (H20)
  - Day-one verification: Half established. E-06, E-07, E-01: a job may call a reusable workflow in another repository (public, or private with that repository's access set), and the other repository's workflow file at the named ref runs as the caller's jobs, with the caller's github context and github.token. E-01: the step form {owner}/{repo}/{path}@{ref} is documented; no page gives . as a path. E-08: the runner reads actions/checkout/.@v4 as repository actions/checkout with path . (what it then does with . was not fetched). Day-one step: in a throwaway repository, a step uses: actions/checkout/.@v4 with persist-credentials: false, then read the run log for which action ran and whether .git/config keeps an extraheader

## Decision

What the break test's findings can now rest on, and what stays unverified:

- H2 (U-1), holds: GitHub runs a `shell: python` step's `run` text as a Python script (E-01, E-02), and a custom
  template (`python3 {0}`, any first word) runs whatever command it names (E-01). Of the two fixes proposed, "any
  `shell:` other than bash or sh is a shell this check cannot read" covers templates and `Python`; reading only
  `shell: python` blocks as Python would not.
- H3 (U-2), holds: in a job's steps the whole `github` context holds `github.token`, and GitHub warns against printing
  or exporting it (E-03, E-04). The proposed fix stands.
- H5 (U-3), holds for five of its six forms: `%time`, `%timeit` and `%prun` run their statement as Python with the
  user's namespace (E-09, E-10; 9.0.0 code, 9.19.0 docs), and `%%prun` transforms its body. The `%%timeit -s` form is
  refused by IPython (E-11, read not run): restate it as `%%timeit -n1 -r1 import torch as t`, and have the fix read the
  first line's remainder after the options, skipping `--no-raise-error` on a 9.19.0 `%time` line.
- H9 (U-4), holds at 9.0.0: a `!` or `%` line ending in a backslash directly before the newline is joined, with one
  space, to the next line before it runs (E-12); the rendered docs do not say so (E-09, E-13). The fix stands; continue
  only on a backslash directly before the line end.
- H14 (U-7), holds: the headers are `-----BEGIN PGP PRIVATE KEY BLOCK-----` (E-14, E-15) and
  `PuTTY-User-Key-File-3:` or `-2:` then the algorithm name (E-18). Widen the proposed pattern to
  `-----BEGIN PGP (?:PRIVATE|SECRET) KEY BLOCK-----` for PGP 2.x keys (E-15).
- H18 (U-5), stays UNVERIFIED: no page says how GitHub reads keys, event names or levels in another case. The
  fail-closed fix (compare them without regard to case) holds whichever way it falls.
- H20 (U-6), the remote reusable workflow holds: the other repository's file at the named ref runs as the caller's jobs
  with the caller's `github` context and `github.token` (E-06, E-07). `actions/checkout/.@v4` stays UNVERIFIED: the form
  `{owner}/{repo}/{path}@{ref}` is documented, a path of `.` is not (E-01, E-08); the fail-closed fix holds either way.
- A lead for the break test, not established here: GitHub documents `$/` references for actions and reusable workflows
  in the same repository (E-01). From a read of `ci_problems` (not run), it follows only values that start with `./`,
  so `uses: $/.github/actions/x` would be neither read nor reported. It wants a probe.
- Out of scope here: the throwaway-repository runs under Known unknowns (they need a push to GitHub), IPython 9.19.0's
  source, and what the runner does with a path of `.`.

## Next steps

1. Review the **TODO** sections above (Contradictions, Decision) before handing off.
2. Hand this file to the builder (phase 2). Re-running `node "/home/user/Fetchproof/fetchproof/bin/brief.mjs"`
   redrafts this file while it is unedited; after any edit it refuses without `--force`,
   so your judgements are preserved.

<!-- fetchproof:brief-draft body=34306acf28895bbb inputs=1fa2c6a91b712e24 gate=pass -->
