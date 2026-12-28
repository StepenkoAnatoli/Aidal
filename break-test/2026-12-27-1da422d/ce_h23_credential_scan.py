# Counterexample for the break test of Aidal PR #37 (head 1da422d). Run: python3 -I <this file> <tree root>
# Prints one line, REPRODUCED: (exit 1) or NOT REPRODUCED: (exit 0). Its inputs are made here, in a temporary
# directory that is removed; nothing is written in the tree.
import sys, os, re, json, shutil, tempfile, subprocess, importlib.util, pathlib
sys.dont_write_bytecode = True
ROOT = pathlib.Path(sys.argv[1]).resolve()


def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ts = load("test_security", "model/test_security.py")


def done(reproduced, msg):
    print(("REPRODUCED: " if reproduced else "NOT REPRODUCED: ") + msg)
    sys.exit(1 if reproduced else 0)


def note(msg):
    print("  " + msg, file=sys.stderr)

# H23: the credential scan reads bytes as UTF-8 and needs a word boundary; the file-name list is narrower than
# "SSH keys". Tokens are built at run time and never printed.
hf = "h" + "f_" + "C3" * 17
gh = "gh" + "p_" + "A1" * 18
test = ts.CredentialTests("test_no_tracked_file_holds_a_credential")


def test_passes(data):
    """The repository test, on a tree of tools.py and one file holding data (ROOT, HERE, tracked_files patched)."""
    tmp = pathlib.Path(tempfile.mkdtemp())
    saved = ts.ROOT, ts.HERE, ts.tracked_files
    try:
        (tmp / "model").mkdir()
        (tmp / "model" / "tools.py").write_text("", encoding="utf-8")
        (tmp / "notes.txt").write_bytes(data)
        ts.ROOT, ts.HERE = tmp, tmp / "model"
        ts.tracked_files = lambda root=tmp: [tmp / "model" / "tools.py", tmp / "notes.txt"]
        r = test.defaultTestResult()
        test.run(r)
        return r.testsRun == 1 and r.wasSuccessful()
    finally:
        ts.ROOT, ts.HERE, ts.tracked_files = saved
        shutil.rmtree(tmp)


line = "HF_TOKEN=" + hf + "\n"
utf16 = test_passes(line.encode("utf-16"))
utf8 = test_passes(line.encode("utf-8"))
boundary = {"_" + gh: len(ts.credentials("p", "_" + gh)), "x_" + "hf_...": len(ts.credentials("p", "x_" + hf)),
            "control ' ghp_...'": len(ts.credentials("p", " " + gh))}
boundary = {k if "control" in k or k.startswith("x_") else "_ghp_...": v for k, v in boundary.items()}
names = {n: ts.credential_file(pathlib.Path(n)) for n in ("id_rsa", "id_dsa", "id_ecdsa_sk", "id_ed25519_sk", ".env.local",
                                                       "_netrc", ".pypirc", "credentials.json", "server.key", "cert.p12")}
note(f"test passes with the token in UTF-16: {utf16}; in UTF-8: {utf8}; matches: {boundary}; credential_file: {names}")
done(utf16 and not utf8 and boundary["_ghp_..."] == 0 and boundary["control ' ghp_...'"] == 1,
     "CredentialTests passes a tracked file holding an HF token in UTF-16 (fails on the same file in UTF-8), and a "
     "GitHub or HF token right after _ is not matched; id_dsa, id_ecdsa_sk and id_ed25519_sk are not credential files")
