# Sources

Every page this project has fetched, and what it was used for. `P` primary/official
carries the design, `S` secondary is context, `L` lead-only is a hint and never proof.

| URL | Type | Title | Retrieved | Used for |
|---|---|---|---|---|
| https://raw.githubusercontent.com/google/sentencepiece/v0.2.1/python/src/sentencepiece/sentencepiece.i | P | sentencepiece-i | 2026-12-29 | U-1: the SWIG interface at v0.2.1: its %exception handler, which C++ exceptions it catches and the Python exception it raises |
| https://raw.githubusercontent.com/google/sentencepiece/v0.2.1/python/src/sentencepiece/sentencepiece_wrap.cxx | P | sentencepiece-wrap-cxx | 2026-12-29 | U-1: the generated wrapper at v0.2.1: every catch around the wrapped calls, the trainer's among them, and the SWIG version that generated it (U-4) |
| https://raw.githubusercontent.com/google/sentencepiece/v0.2.1/src/util.h | P | util-h | 2026-12-29 | U-1: the trainer's thread pool at v0.2.1: how it starts its threads (std::thread) |
| https://raw.githubusercontent.com/google/sentencepiece/v0.2.1/src/trainer_interface.cc | P | trainer-interface-cc | 2026-12-29 | U-1: the trainer at v0.2.1: where it schedules work on the thread pool |
| https://raw.githubusercontent.com/python/cpython/v3.14.6/Lib/pathlib/__init__.py | P | init-py | 2026-12-29 | U-2: Path.open, read_text, read_bytes, write_text and write_bytes in CPython 3.14.6 (the 3.14 on this machine) |
| https://raw.githubusercontent.com/python/cpython/v3.13.18/Lib/pathlib/_local.py | P | local-py | 2026-12-29 | U-2: the same methods in CPython 3.13.18 (CI's 3.13 here), for the comparison |
| https://docs.python.org/3.14/whatsnew/3.14.html | P | What’s new in Python 3.14 — Python 3.14.11 documentation | 2026-12-29 | U-2: what 3.14 says it changed in pathlib, and the 3.14 release the documentation is built for |
| https://docs.python.org/3.13/builtins/functions.html | P | Built-in Functions — Python 3.13.18 documentation | 2026-12-29 | U-3: open()'s text and binary modes and its newline parameter, 3.13 |
| https://raw.githubusercontent.com/swig/swig/master/CHANGES.current | P | changes-current | 2026-12-29 | U-4: SWIG's changes since its last release: a swigvarlink __module__ fix, if there |
| https://raw.githubusercontent.com/python/cpython/v3.14.11/Lib/pathlib/__init__.py | P | init-py | 2026-12-29 | U-2: Path.open, read_text, read_bytes, write_text and write_bytes at v3.14.11, the 3.14 release docs.python.org/3.14 is built for (E-07's title) |
| https://raw.githubusercontent.com/python/cpython/v3.13.18/Lib/pathlib/_abc.py | P | abc-py | 2026-12-29 | U-2: PathBase.read_text, read_bytes, write_text and write_bytes in 3.13.18, which 3.13's Path inherits or calls |
| https://raw.githubusercontent.com/python/cpython/v3.13.18/Doc/builtins/functions.rst | P | functions-rst | 2026-12-29 | U-3: the source of the rendered 3.13 functions page (its source link names Doc/builtins/functions.rst on 3.13): open()'s text and binary modes and newline |
| https://raw.githubusercontent.com/python/cpython/v3.13.18/Objects/typeobject.c | P | typeobject-c | 2026-12-29 | U-4: where CPython 3.13.18 raises 'builtin type ... has no __module__ attribute', and under which condition |
| https://raw.githubusercontent.com/swig/swig/v4.3.0/CHANGES.current | P | changes-current | 2026-12-29 | U-4: SWIG 4.3.0's changes (the version that generated sentencepiece 0.2.1's wrapper, E-02) |
| https://raw.githubusercontent.com/swig/swig/v4.3.1/CHANGES.current | P | changes-current | 2026-12-29 | U-4: SWIG 4.3.1's changes: a swigvarlink __module__ fix, if there |
| https://raw.githubusercontent.com/swig/swig/v4.4.0/CHANGES.current | P | changes-current | 2026-12-29 | U-4: SWIG 4.4.0's changes: a swigvarlink __module__ fix, if there |
| https://raw.githubusercontent.com/swig/swig/v4.5.0/CHANGES.current | P | changes-current | 2026-12-29 | U-4: SWIG 4.5.0's changes: a swigvarlink __module__ fix, if there |
| https://raw.githubusercontent.com/python/cpython/v3.13.18/Doc/library/io.rst | P | io-rst | 2026-12-29 | U-3: binary I/O against text I/O, and whether binary mode translates newlines |
| https://raw.githubusercontent.com/python/cpython/v3.13.18/Doc/library/os.rst | P | os-rst | 2026-12-29 | U-3: os.linesep, the separator text mode writes for '\n', on POSIX and on Windows |
| https://raw.githubusercontent.com/python/cpython/v3.13.18/Doc/library/warnings.rst | P | warnings-rst | 2026-12-29 | U-4: which warnings Python shows by default, DeprecationWarning's default filter, and -W |
| https://raw.githubusercontent.com/python/cpython/v3.13.18/Python/_warnings.c | P | warnings-c | 2026-12-29 | U-4: where a warning raised with no Python frame is reported (the '<sys>:0' of the torch job's line) |
