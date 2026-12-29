# Sources

Every page this project has fetched, and what it was used for. `P` primary/official
carries the design, `S` secondary is context, `L` lead-only is a hint and never proof.

| URL | Type | Title | Retrieved | Used for |
|---|---|---|---|---|
| https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax | P | Workflow syntax for GitHub Actions - GitHub Docs | 2026-12-29 | U-1: jobs.<job_id>.steps[*].shell and the python shell; U-5: the keys uses and permissions and the permission levels, and anything said of case; U-6: jobs.<job_id>.uses for a reusable workflow in another repository and the {owner}/{repo}/{path}@{ref} action form |
| https://raw.githubusercontent.com/actions/runner/v2.321.0/src/Runner.Worker/Handlers/ScriptHandlerHelpers.cs | P | scripthandlerhelpers-cs | 2026-12-29 | U-1: the runner's own table of shells and the command line each runs a step's script with, python among them, at the v2.321.0 tag |
| https://docs.github.com/en/actions/reference/workflows-and-actions/contexts | P | Contexts reference - GitHub Docs | 2026-12-29 | U-2: whether the github context holds github.token, and what the page says of printing a whole context such as toJSON(github) |
| https://docs.github.com/en/actions/reference/workflows-and-actions/expressions | P | Evaluate expressions in workflows and actions - GitHub Docs | 2026-12-29 | U-2: what toJSON(value) returns; U-5: what the page says of case |
| https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows | P | Events that trigger workflows - GitHub Docs | 2026-12-29 | U-5: how event names such as pull_request_target are spelled, and anything said of case |
| https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows | P | Reuse workflows - GitHub Docs | 2026-12-29 | U-6: calling a reusable workflow in another repository, who may, and whose code and context then run |
| https://docs.github.com/en/actions/reference/workflows-and-actions/reusing-workflow-configurations | P | Reusing workflow configurations - GitHub Docs | 2026-12-29 | U-6: the reference for reusable workflows: access, the github context of a called workflow |
| https://raw.githubusercontent.com/actions/runner/v2.321.0/src/Sdk/DTPipelines/Pipelines/ObjectTemplating/PipelineTemplateConverter.cs | P | pipelinetemplateconverter-cs | 2026-12-29 | U-6: how the runner's step converter splits a uses: value into repository and path; U-5: how it matches step keys |
| https://ipython.readthedocs.io/en/stable/interactive/magics.html | P | Built-in magic commands — IPython 9.19.0 documentation | 2026-12-29 | U-3: IPython's documentation of %time, %timeit, %%timeit and %prun, at the version the stable docs serve (named from the page); U-4: anything it says of continued lines |
| https://raw.githubusercontent.com/ipython/ipython/9.0.0/IPython/core/magics/execution.py | P | execution-py | 2026-12-29 | U-3: the docstrings and code of %time, %timeit and %prun at the 9.0.0 tag the check cites: their options, and the namespace their statement runs in |
| https://raw.githubusercontent.com/ipython/ipython/9.0.0/IPython/core/magic.py | P | magic-py | 2026-12-29 | U-3: parse_options at the 9.0.0 tag: what a magic does with an option it does not list (the -s of %%timeit) |
| https://raw.githubusercontent.com/ipython/ipython/9.0.0/IPython/core/inputtransformer2.py | P | inputtransformer2-py | 2026-12-29 | U-4: whether IPython 9.0.0's input transformer joins a ! or % line ending in a backslash with the next line |
| https://ipython.readthedocs.io/en/stable/config/inputtransforms.html | P | Custom input transformation — IPython 9.19.0 documentation | 2026-12-29 | U-4: IPython's documentation of its input transformations |
| https://www.rfc-editor.org/rfc/rfc9580.txt | P | rfc9580-txt | 2026-12-29 | U-7: OpenPGP's armor header lines, the private key block's among them (RFC 9580, the current OpenPGP RFC) |
| https://www.rfc-editor.org/rfc/rfc4880.txt | P | rfc4880-txt | 2026-12-29 | U-7: the armor header lines in RFC 4880, which RFC 9580 obsoletes |
| https://the.earth.li/~sgtatham/putty/0.85/htmldoc/ | P | PuTTY User Manual | 2026-12-29 | U-7: the PuTTY manual's contents at its latest release: which appendix documents the PPK file format, and the release |
| https://the.earth.li/~sgtatham/putty/0.85/htmldoc/AppendixH.html | P | PuTTY authentication plugin protocol | 2026-12-29 | U-7: the PuTTY manual's PPK file format appendix: the first line of a .ppk file |
| https://the.earth.li/~sgtatham/putty/0.85/htmldoc/AppendixC.html | P | PPK file format | 2026-12-29 | U-7: the PPK file format appendix of the PuTTY 0.85 manual (Appendix C there; Appendix H is the authentication plugin protocol): the first line of a .ppk file |
