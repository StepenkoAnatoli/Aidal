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


def python_sources(files, root=ROOT):
    """(name, source) for every Python file and every notebook code cell (IPython ! and % lines blanked)."""
    for p in files:
        name = p.relative_to(root).as_posix()
        if p.suffix == ".py":
            yield name, p.read_text(encoding="utf-8")
        elif p.suffix == ".ipynb":
            for i, cell in enumerate(json.loads(p.read_text(encoding="utf-8"))["cells"]):
                if cell["cell_type"] == "code":
                    lines = "".join(cell["source"]).split("\n")
                    yield f"{name} cell {i}", "\n".join("" if l.lstrip()[:1] in ("!", "%") else l for l in lines)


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


def unsafe_loading_in_shell(name, text):
    """A shell script's embedded Python: a line calling torch.load must pass weights_only=True."""
    return [f"{name}:{i}: torch.load without weights_only=True" for i, line in enumerate(text.split("\n"), 1)
            if "torch.load(" in line and "weights_only=True" not in line]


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


def workflow_problems(name, text):
    """A workflow that could hand a pull request's code a secret or a write token. Line-based, for this
    repository's workflow style: comments are removed, and each checkout step must set persist-credentials."""
    body = "\n".join(re.sub(r"(^|\s)#.*$", "", line) for line in text.split("\n"))
    problems = []
    if re.search(r"\b(?:pull_request_target|workflow_run)\b", body):
        problems.append(f"{name}: a pull_request_target or workflow_run trigger runs with the base repository's secrets")
    if re.search(r"\$\{\{[^}]*\bsecrets\b|\bsecrets:\s*inherit\b", body):
        problems.append(f"{name}: uses a secret")
    if not re.search(r"^permissions:", body, re.M):
        problems.append(f"{name}: no top-level permissions, so the token gets the repository's default")
    if re.search(r":\s*write\b|\bwrite-all\b", body):
        problems.append(f"{name}: asks for a write permission")
    checkouts = len(re.findall(r"uses:\s*actions/checkout@", body))
    if len(re.findall(r"persist-credentials:\s*false\b", body)) != checkouts:
        problems.append(f"{name}: a checkout step without persist-credentials: false keeps the token on disk")
    return problems


def planted(*parts):
    """A test string built at run time, so this file holds none of the strings the scan reports."""
    return "".join(parts)


class CheckpointLoadingTests(unittest.TestCase):
    def test_every_torch_load_reads_weights_only(self):
        files = tracked_files()
        problems = [p for name, src in python_sources(files) for p in unsafe_loading(name, src)]
        problems += [p for f in files if f.suffix == ".sh"
                     for p in unsafe_loading_in_shell(f.name, f.read_text(encoding="utf-8"))]
        self.assertEqual(problems, [])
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


if __name__ == "__main__":
    unittest.main()
