# Sources

Every page this project has fetched, and what it was used for. `P` primary/official
carries the design, `S` secondary is context, `L` lead-only is a hint and never proof.

| URL | Type | Title | Retrieved | Used for |
|---|---|---|---|---|
| https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax | P | Workflow syntax for GitHub Actions - GitHub Docs | 2026-12-28 | U-1, U-6: what the workflow syntax page says of the YAML workflows are read as; U-5: the uses: owner/repo@ref form |
| https://docs.github.com/en/actions/reference/workflows-and-actions/expressions | P | Evaluate expressions in workflows and actions - GitHub Docs | 2026-12-28 | U-2: format(), join(), fromJSON() and what an expression's arguments may be; U-4: case in expressions |
| https://docs.github.com/en/actions/reference/workflows-and-actions/contexts | P | Contexts reference - GitHub Docs | 2026-12-28 | U-4: github.token against the GITHUB_TOKEN secret, and the secrets context; U-2: the secrets context |
| https://docs.github.com/en/actions/reference/workflows-and-actions/metadata-syntax | P | Metadata syntax reference - GitHub Docs | 2026-12-28 | U-3: runs for composite actions; U-5: inputs as INPUT_<NAME> |
| https://docs.github.com/en/actions/tutorials/authenticate-with-github_token | P | Use GITHUB_TOKEN for authentication in workflows - GitHub Docs | 2026-12-28 | U-3, U-4: how an action gets the job's GITHUB_TOKEN through github.token |
| https://docs.github.com/en/actions/concepts/workflows-and-actions/custom-actions | P | About custom actions - GitHub Docs | 2026-12-28 | U-3: what a composite action is and where its steps run |
| https://raw.githubusercontent.com/actions/runner/v2.321.0/docs/adrs/0549-composite-run-steps.md | P | 0549-composite-run-steps-md | 2026-12-28 | U-3: the runner's own record of how composite steps run |
| https://raw.githubusercontent.com/actions/checkout/v4/action.yml | P | action-yml | 2026-12-28 | U-3: actions/checkout's token and persist-credentials inputs and their defaults, at the v4 tag the workflow uses |
| https://raw.githubusercontent.com/actions/checkout/v4/README.md | P | readme-md | 2026-12-28 | U-3: what actions/checkout does with the token, at the v4 tag |
| https://raw.githubusercontent.com/ipython/ipython/9.0.0/IPython/core/magics/execution.py | P | execution-py | 2026-12-28 | U-7: the %%capture and %%time magics' documentation (their docstrings) and how each runs its cell, at the 9.0.0 tag |
| https://nvd.nist.gov/vuln/detail/cve-2025-32434 | P | NVD - Home | 2026-12-28 | U-8: NVD's entry for CVE-2025-32434 |
| https://man.openbsd.org/ssh.1 | P | ssh(1) - OpenBSD manual pages | 2026-12-28 | U-9: ssh(1)'s default identity files |
| https://man.openbsd.org/ssh-keygen.1 | P | ssh-keygen(1) - OpenBSD manual pages | 2026-12-28 | U-9: ssh-keygen(1)'s default key file names |
| https://docs.github.com/en/actions/reference/workflows-and-actions/reusing-workflow-configurations | P | Reusing workflow configurations - GitHub Docs | 2026-12-28 | U-1: what GitHub says of YAML anchors and aliases in workflows |
| https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets | P | Using secrets in GitHub Actions - GitHub Docs | 2026-12-28 | U-4: case in secret names; U-2: how a secret is referenced in an expression |
| https://raw.githubusercontent.com/ipython/ipython/9.0.0/IPython/core/interactiveshell.py | P | interactiveshell-py | 2026-12-28 | U-7: what transform_cell and run_cell do with a cell, at the 9.0.0 tag |
| https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2025-32434 | P | 2-0 | 2026-12-28 | U-8: NVD's record of CVE-2025-32434, as JSON (the detail page renders client-side) |
| https://raw.githubusercontent.com/github/advisory-database/main/advisories/github-reviewed/2025/04/GHSA-53q9-r3pm-6pq6/GHSA-53q9-r3pm-6pq6.json | P | ghsa-53q9-r3pm-6pq6-json | 2026-12-28 | U-8: the GitHub advisory's record (github.com/advisories refused this session) |
| https://man.openbsd.org/OpenBSD-7.4/ssh.1 | P | ssh(1) - OpenBSD manual pages | 2026-12-28 | U-9: ssh(1)'s default identity files in an older release, before DSA was removed |
| https://docs.github.com/en/actions/reference/security/secrets | P | Secrets reference - GitHub Docs | 2026-12-28 | U-4: the rules for secret names, case among them |
