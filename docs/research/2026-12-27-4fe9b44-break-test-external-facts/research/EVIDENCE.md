# Evidence

One row per fetched page. `Raw` points at the cached page text under `research/raw/`,
which is what makes the claim checkable - a row without raw evidence fails preflight.

The `Finding` cell arrives as an auto-extracted summary. Rewrite it into a real claim:
what the page actually establishes, with the quote or number that proves it.

| ID | Retrieved | Type | URL | Finding | Raw |
|---|---|---|---|---|---|
| E-01 | 2026-12-28 | P | https://raw.githubusercontent.com/python/cpython/v3.13.0/Doc/library/functions.rst | Python 3.13's open() documentation, for the newline parameter: [quote: * When writing output to the stream, if *newline* is ``None``, any ``'\n'``] then [quote: characters written are translated to the system default line separator,] `os.linesep`, and [quote: :data:`os.linesep`.  If *newline* is ``''`` or ``'\n'``, no translation] (capture lines 1459 to 1461). So a text file opened for writing with no newline argument writes each `\n` as `\r\n` where `os.linesep` is `\r\n` (Windows), and with newline="\n" writes it as is. | research/raw/2026-12-28-functions-rst-githubusercontent-03e406c2.md |
| E-02 | 2026-12-28 | P | https://raw.githubusercontent.com/python/cpython/v3.13.0/Doc/library/pathlib.rst | Python 3.13's pathlib documentation: [quote: .. method:: Path.write_text(data, encoding=None, errors=None, newline=None)], whose [quote: An existing file of the same name is overwritten. The optional parameters] [quote: have the same meaning as in :func:`open`.], the newline parameter added in 3.10 (capture lines 1219 to 1236); and [quote: .. method:: Path.open(mode='r', buffering=-1, encoding=None, errors=None, newline=None)], which opens the file [quote: like the built-in :func:`open`] (capture lines 1175 to 1178). | research/raw/2026-12-28-pathlib-rst-githubusercontent-f2eaf704.md |
