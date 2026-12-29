# Sources

Every page this project has fetched, and what it was used for. `P` primary/official
carries the design, `S` secondary is context, `L` lead-only is a hint and never proof.

| URL | Type | Title | Retrieved | Used for |
|---|---|---|---|---|
| https://modal.com/docs/reference/modal.Image | P | modal-image | 2026-12-29 | U-1: modal.Image's reference: what add_local_file, add_local_dir and add_local_python_source put into the image, and their copy and ignore arguments |
| https://modal.com/docs/guide/images | P | Images \| Modal Docs | 2026-12-29 | U-1: Modal's guide on images: adding local files and directories, and what is ignored by default |
| https://modal.com/docs/reference/modal.App | P | modal-app | 2026-12-29 | U-1: App.function's include_source, which the launchers set to True: which source it adds to the container |
| https://docs.python.org/3.13/using/cmdline.html | P | 1. Command line and environment — Python 3.13.18 documentation | 2026-12-29 | U-2: Python 3.13's command line: -I (isolated mode) and what it implies, -P, -E and -s |
| https://docs.python.org/3.13/library/sys_path_init.html | P | The initialization of the sys.path module search path — Python 3.13.18 documentation | 2026-12-29 | U-2: the initialization of sys.path in 3.13: when the script's directory is prepended, and isolated mode |
| https://raw.githubusercontent.com/python/cpython/v3.13.18/Doc/using/cmdline.rst | P | cmdline-rst | 2026-12-29 | U-2: the source of the 3.13 command-line page at v3.13.18 (the 3.13 of this run), -I and -P |
| https://raw.githubusercontent.com/python/cpython/v3.13.18/Doc/library/sys_path_init.rst | P | sys-path-init-rst | 2026-12-29 | U-2: the source of the sys.path initialization page at v3.13.18 |
| https://raw.githubusercontent.com/google-research-datasets/Taskmaster/master/README.md | P | readme-md | 2026-12-29 | U-4: the Taskmaster repository's README: Taskmaster-1's domains, and the paper it names |
| https://raw.githubusercontent.com/google-research-datasets/Taskmaster/master/TM-1-2019/README.md | P | readme-md | 2026-12-29 | U-4: the TM-1-2019 folder's README: the domains of Taskmaster-1 |
| https://modal.com/docs/sdk/py/latest/Image | P | Image \| Python SDK \| Modal Docs | 2026-12-29 | U-1: the page reference/modal.Image redirects to: the same methods in the latest reference |
| https://modal.com/docs/guide/project-structure | P | Project structure \| Modal Docs | 2026-12-29 | U-1: Modal's guide on file and project structure: which local source a Function's container gets (include_source) |
| https://raw.githubusercontent.com/modal-labs/modal-client/main/README.md | P | readme-md | 2026-12-29 | U-1: the modal-client repository's README on main: whether the repository and its layout are as named |
| https://raw.githubusercontent.com/modal-labs/modal-client/py/v1.7.1/py/modal_version/__init__.py | P | init-py | 2026-12-29 | U-1: the same file at a tag py/v1.7.1, if the monorepo prefixes its tags |
| https://raw.githubusercontent.com/modal-labs/modal-client/main/py/modal_version/__init__.py | P | init-py | 2026-12-29 | U-1: the Python SDK's version on main |
| https://raw.githubusercontent.com/modal-labs/modal-client/main/py/CHANGELOG.md | P | changelog-md | 2026-12-29 | U-1: the Python SDK's changelog on main: 1.7.1, and changes to add_local_* or include_source |
| https://raw.githubusercontent.com/modal-labs/modal-client/py/v1.7.1/py/modal/image.py | P | image-py | 2026-12-29 | U-1: py/modal/image.py at tag py/v1.7.1 (the CI pin): what the public modal.Image is |
| https://raw.githubusercontent.com/modal-labs/modal-client/py/v1.7.1/py/modal/_image.py | P | image-py | 2026-12-29 | U-1: py/modal/_image.py at py/v1.7.1: add_local_file, add_local_dir and add_local_python_source, their copy and ignore defaults |
| https://raw.githubusercontent.com/modal-labs/modal-client/py/v1.7.1/py/modal/mount.py | P | mount-py | 2026-12-29 | U-1: py/modal/mount.py at py/v1.7.1: how a local file and a local directory are walked, and what is skipped by default |
| https://raw.githubusercontent.com/modal-labs/modal-client/py/v1.7.1/py/modal/file_pattern_matcher.py | P | file-pattern-matcher-py | 2026-12-29 | U-1: py/modal/file_pattern_matcher.py at py/v1.7.1: what an empty ignore list matches, and NON_PYTHON_FILES |
| https://raw.githubusercontent.com/modal-labs/modal-client/py/v1.7.1/py/modal/_utils/function_utils.py | P | function-utils-py | 2026-12-29 | U-1: py/modal/_utils/function_utils.py at py/v1.7.1: the entrypoint mount that include_source adds (a script's file, or its package) |
| https://raw.githubusercontent.com/modal-labs/modal-client/py/v1.7.1/py/modal/_functions.py | P | functions-py | 2026-12-29 | U-1: py/modal/_functions.py at py/v1.7.1: where include_source selects the entrypoint mount |
| https://raw.githubusercontent.com/modal-labs/modal-client/py/v1.7.1/py/modal/app.py | P | app-py | 2026-12-29 | U-1: py/modal/app.py at py/v1.7.1: the include_source argument of App and App.function |
| https://modal.com/docs/sdk/py/latest/App | P | App \| Python SDK \| Modal Docs | 2026-12-29 | U-1: App.function's include_source in the latest rendered reference |
