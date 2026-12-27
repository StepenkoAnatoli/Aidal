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
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
IGNORED = {".git", "build", "build-v1", "build-v2", "node_modules", "__pycache__"}  # the .gitignore folders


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


def notebook_cells(p, root=ROOT):
    """(name, python, shell) for each code cell. IPython runs a ! line in a shell and a % line as a magic, and
    hands a cell that starts with a %% magic to that magic: that text is read as shell text. The rest of a cell,
    and a %% cell's body when it parses as Python, is read as Python. Blanked lines keep the line numbers."""
    name = p.relative_to(root).as_posix()
    for i, cell in enumerate(json.loads(p.read_text(encoding="utf-8"))["cells"]):
        if cell["cell_type"] != "code":
            continue
        lines = "".join(cell["source"]).split("\n")
        first = next((j for j, line in enumerate(lines) if line.strip()), 0)
        if lines[first].lstrip().startswith("%%"):
            body = "\n".join("" if j <= first else line for j, line in enumerate(lines))
            try:
                ast.parse(body)
            except SyntaxError:
                body = ""
            yield f"{name} cell {i}", body, "\n".join(lines)
        else:
            magic = [line.lstrip()[:1] in ("!", "%") for line in lines]
            yield (f"{name} cell {i}", "\n".join("" if m else line for m, line in zip(magic, lines)),
                   "\n".join(line if m else "" for m, line in zip(magic, lines)))


def python_sources(files, root=ROOT):
    """(name, source) for every Python file and the Python of every notebook code cell."""
    for p in files:
        if p.suffix == ".py":
            yield p.relative_to(root).as_posix(), p.read_text(encoding="utf-8")
        elif p.suffix == ".ipynb":
            for name, python, _ in notebook_cells(p, root):
                yield name, python


SHELL_SUFFIXES = {".sh", ".bash", ".yml", ".yaml"}


def shell_sources(files, root=ROOT):
    """(name, text) for what runs through a shell: shell scripts, YAML files (the CI workflow's run steps) and
    each notebook cell's !, % and %% text."""
    for p in files:
        if p.suffix in SHELL_SUFFIXES:
            yield p.relative_to(root).as_posix(), p.read_text(encoding="utf-8")
        elif p.suffix == ".ipynb":
            for name, _, shell in notebook_cells(p, root):
                yield name, shell


TORCH_LOADS = {"torch.load", "torch.serialization.load"}
PICKLE_FAMILY = {"pickle", "_pickle", "cPickle", "dill", "cloudpickle", "joblib", "shelve"}


def unsafe_loading(name, source):
    """A torch.load without weights_only=True (a literal True), or an import of a pickle-family module."""
    tree = ast.parse(source, name)
    alias, problems = {}, []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                alias[a.asname or a.name.split(".")[0]] = a.name if a.asname else a.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and node.module:
            for a in node.names:
                alias[a.asname or a.name] = f"{node.module}.{a.name}"
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            modules = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for m in modules:
                if m.split(".")[0] in PICKLE_FAMILY:
                    problems.append(f"{name}:{node.lineno}: imports {m}, which can run code from the file it loads")
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            head, _, rest = ast.unparse(node.func).partition(".")
            if ".".join(filter(None, (alias.get(head, head), rest))) in TORCH_LOADS and not any(
                    k.arg == "weights_only" and isinstance(k.value, ast.Constant) and k.value.value is True
                    for k in node.keywords):
                problems.append(f"{name}:{node.lineno}: torch.load without weights_only=True")
    return problems


SHELL_LOAD = re.compile(r"\btorch(?:\.serialization)?\.load\s*\(")
SHELL_PICKLE = re.compile(r"\b(?:from\s+|import\s+(?:[\w.]+(?:\s+as\s+\w+)?\s*,\s*)*)(%s)\b"
                          % "|".join(sorted(PICKLE_FAMILY)))


def unsafe_loading_in_shell(name, text):
    """Python inside shell text, read by name, not parsed: each torch.load( must pass weights_only=True among its
    own arguments (a call whose parentheses never close counts as unsafe), and no pickle-family module may be
    imported."""
    problems = []
    for m in SHELL_LOAD.finditer(text):
        depth, own = 1, []
        for ch in text[m.end():]:
            depth += {"(": 1, ")": -1}.get(ch, 0)
            if depth == 0:
                break
            own.append(ch if depth == 1 else " ")
        if depth or not re.search(r"\bweights_only\s*=\s*True\b", "".join(own)):
            problems.append(f"{name}:{text.count(chr(10), 0, m.start()) + 1}: torch.load without weights_only=True")
    for m in SHELL_PICKLE.finditer(text):
        problems.append(f"{name}:{text.count(chr(10), 0, m.start()) + 1}: imports {m.group(1)}, "
                        "which can run code from the file it loads")
    return problems


def loading_problems(files, root=ROOT):
    """Every unsafe load in these files: Python is parsed, shell text is read by name."""
    problems = [p for name, src in python_sources(files, root) for p in unsafe_loading(name, src)]
    return problems + [p for name, text in shell_sources(files, root) for p in unsafe_loading_in_shell(name, text)]


CREDENTIALS = {
    # The token prefixes GitHub lists in "About authentication to GitHub" (docs.github.com, read 27 December 2026).
    "GitHub token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9_]{30,}|github_pat_[A-Za-z0-9_]{30,})"),
    # huggingface_hub 0.36.0 tells a token by token.startswith("hf_"); the length bound is ours, to pass
    # names such as hf_transfer.
    "Hugging Face token": re.compile(r"\bhf_[A-Za-z0-9]{30,}"),
    # modal 1.7.1 (modal/config.py): token_id = "ak-...", token_secret = "as-..." in .modal.toml.
    "Modal token": re.compile(r"\ba[ks]-[A-Za-z0-9]{20,}"),
    "private key": re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"),
}
CREDENTIAL_FILES = {".modal.toml",  # Modal's token file (modal 1.7.1, modal/config.py)
                    "token", "stored_tokens",  # huggingface_hub 0.36.0: HF_TOKEN_PATH and HF_STORED_TOKENS_PATH
                    ".env", ".netrc", ".git-credentials", "id_rsa", "id_ecdsa", "id_ed25519"}


def credentials(name, text):
    """Where text holds a credential-looking string; only its kind and line, never the string."""
    return [f"{name}:{text.count(chr(10), 0, m.start()) + 1}: {kind}"
            for kind, pattern in CREDENTIALS.items() for m in pattern.finditer(text)]


def credential_file(path):
    return path.name in CREDENTIAL_FILES or path.suffix == ".pem"


def notebook_outputs(name, text):
    cells = json.loads(text)["cells"]
    return [f"{name} cell {i}: saved output" for i, c in enumerate(cells) if c["cell_type"] == "code" and c.get("outputs")]


PERMISSIONS = re.compile(r"""(?:^|(?<=[\s{,]))(["']?)permissions\1[ \t]*:""", re.M)
READ_ONLY = {"read", "none", "read-all"}
CHECKOUT = re.compile(r"""(?<![\w-])(["']?)uses\1[ \t]*:[ \t]*(["']?)actions/checkout@""")


def unquote(value):
    return value[1:-1] if len(value) > 1 and value[0] == value[-1] and value[0] in "'\"" else value


def flow_values(text, key=None):
    """The values of the one-line flow mapping that text starts with ({a: b, c: d}), or of its key entries;
    None if the mapping does not close on the line."""
    close = text.find("}")
    if not text.startswith("{") or close < 0:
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
    A flow step is the {...} around the key on its line; a block step runs from its - line down to the next line
    indented less than its keys, and only its own with key (at the step's key column) is read."""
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
        if step is None:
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


def workflow_problems(name, text):
    """A workflow that could hand a pull request's code a secret or a write token. Line-based, with no YAML
    parser (CI installs none): comments are removed; every permissions value must be read, none or read-all;
    and every checkout step must set persist-credentials: false in its own with. A shape these rules cannot
    read counts as a problem."""
    body = "\n".join(re.sub(r"(^|\s)#.*$", "", line) for line in text.split("\n"))
    problems = []
    if re.search(r"\b(?:pull_request_target|workflow_run)\b", body):
        problems.append(f"{name}: a pull_request_target or workflow_run trigger runs with the base repository's secrets")
    if re.search(r"\$\{\{[^}]*\bsecrets\b|\bsecrets:\s*inherit\b", body):
        problems.append(f"{name}: uses a secret")
    if not re.search(r"^permissions:", body, re.M):
        problems.append(f"{name}: no top-level permissions, so the token gets the repository's default")
    if re.search(r":\s*write\b|\bwrite-all\b", body) or any(v not in READ_ONLY for v in permission_values(body)):
        problems.append(f"{name}: asks for a write permission, or for one this check cannot read")
    for m in CHECKOUT.finditer(body):
        found = checkout_credentials(body, m.start())
        if not found or any(v != "false" for v in found):
            problems.append(f"{name}: a checkout step without persist-credentials: false keeps the token on disk")
            break
    return problems


def planted(*parts):
    """A test string built at run time, so this file holds none of the strings the scan reports."""
    return "".join(parts)


class CheckpointLoadingTests(unittest.TestCase):
    def test_every_torch_load_reads_weights_only(self):
        files = tracked_files()
        self.assertEqual(loading_problems(files), [])
        self.assertTrue(any("torch.load" in src for _, src in python_sources(files)), "the scan read no loader")

    def test_the_check_finds_each_unsafe_form(self):
        bad = {"import torch\ntorch.load(p)": 1, "import torch as t\nt.load(p, weights_only=False)": 1,
               "from torch import load\nload(p, map_location='cpu')": 1,
               "import torch\nflag = True\ntorch.load(p, weights_only=flag)": 1,
               "import torch\ntorch.serialization.load(p, **kw)": 1, "import pickle": 1, "from dill import load": 1,
               "import torch\ntorch.load(p, weights_only=True)": 0, "import json\njson.load(f)": 0}
        for src, n in bad.items():
            self.assertEqual(len(unsafe_loading("planted", src)), n, src)
        self.assertEqual(len(unsafe_loading_in_shell("x.sh", "python - <<'PY'\ntorch.load(p)\nPY")), 1)

    def test_a_notebook_cell_that_loads_through_a_shell_or_a_magic_is_found(self):
        # Codex's review of abfb583: ! and % lines were blanked before the check, so their loads went unread.
        cells = {"!python -c 'import torch; torch.load(\"checkpoint.pt\", weights_only=False)'": 1,
                 "%time m = torch.load(p)": 1,
                 "%%bash\npython -c 'import torch; torch.load(\"c.pt\")'": 1,
                 "%%script bash\n'python3' '-c' 'import torch; torch.load(p)'": 1,
                 "!python -c 'import pickle; print(pickle)'": 1,
                 "import torch\n!echo hi\nx = torch.load(p)": 1,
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

    def test_each_torch_load_in_shell_text_is_read_by_its_own_arguments(self):
        cases = {"python - <<'PY'\ntorch.load(a, weights_only=True); torch.load(b)\nPY": 1,
                 "python - <<'PY'\ntorch.load(p, map_location=f(weights_only=True))\nPY": 1,
                 "python - <<'PY'\ntorch.serialization.load(p)\nPY": 1,
                 "python3 -c 'import os, pickle'": 1,
                 "python - <<'PY'\nx = torch.load(\n    p,\n    weights_only=True)\nPY": 0}
        for text, n in cases.items():
            with self.subTest(text):
                self.assertEqual(len(unsafe_loading_in_shell("x.sh", text)), n)

    def test_a_workflow_run_step_is_read_as_shell_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            workflow = Path(tmp) / "w.yml"
            workflow.write_text("jobs:\n  a:\n    steps:\n      - run: python -c \"import torch; torch.load('c.pt')\"\n",
                                encoding="utf-8")
            self.assertEqual(len(loading_problems([workflow], Path(tmp))), 1)


class CredentialTests(unittest.TestCase):
    def test_no_tracked_file_holds_a_credential(self):
        files = tracked_files()
        self.assertIn(HERE / "tools.py", files)
        found = [p for f in files for p in credentials(f.relative_to(ROOT).as_posix(),
                                                      f.read_bytes().decode("utf-8", "replace"))]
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


class WorkflowTests(unittest.TestCase):
    def test_ci_gives_pull_requests_no_secret_and_no_write_token(self):
        workflows = sorted((ROOT / ".github" / "workflows").glob("*.y*ml"))
        self.assertTrue(workflows)
        self.assertEqual([p for w in workflows for p in workflow_problems(w.name, w.read_text(encoding="utf-8"))], [])

    def test_the_check_finds_each_widening(self):
        bad = ("on:\n  pull_request_target:\njobs:\n  a:\n    permissions:\n      contents: write\n    steps:\n"
               "      - uses: actions/checkout@v4\n      - run: echo ${{ secrets.HF_TOKEN }}\n")
        self.assertEqual(len(workflow_problems("planted", bad)), 5)
        good = "permissions:\n  contents: read  # write would fail\n"
        self.assertEqual(workflow_problems("planted", good), [])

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
               "permissions:\n  contents: >-\n    write\n", "permissions:\n  contents: *w\n"]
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
               "      - uses: actions/checkout@v4\n"]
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


if __name__ == "__main__":
    unittest.main()
