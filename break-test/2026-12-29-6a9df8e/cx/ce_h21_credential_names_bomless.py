"""H21: common credential file names, a .pem key in upper case, and a token in UTF-16 or 32 without a byte order
mark are not found.

python3 -I ce_h21_credential_names_bomless.py <tree root>
Calls credential_file on each name, and credentials(name, file_text(path)) on a planted file in each encoding, as
CredentialTests does. The token is built at run time. REPRODUCED when a form the claims cover is missed: a .pem
name in another case, or a token in UTF-16/32 without a BOM (SECURITY.md: "fails if a tracked file holds ... a
token"). Names outside SECURITY.md's list are reported, not counted.
"""
import os
import shutil
import sys
import tempfile
from pathlib import Path

root = os.path.abspath(sys.argv[1])
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(root, "model"))
import test_security as ts  # noqa: E402

listed = [".env", ".netrc", "key.pem", ".modal.toml", "id_ed25519"]  # controls, from SECURITY.md's list
outside = [".env.local", ".env.production", ".pypirc", ".npmrc", "credentials.json", "server.key"]
cased = ["KEY.PEM", "key.Pem"]
assert all(ts.credential_file(Path(n)) for n in listed)
outside_missed = [n for n in outside if not ts.credential_file(Path(n))]
cased_missed = [n for n in cased if not ts.credential_file(Path(n))]

line_text = "HF_TOKEN=" + "h" + "f_" + "C3" * 17 + "\n"
forms = {"utf-16 with BOM": line_text.encode("utf-16"), "utf-32 with BOM": line_text.encode("utf-32"),
         "utf-16-le no BOM": line_text.encode("utf-16-le"), "utf-16-be no BOM": line_text.encode("utf-16-be"),
         "utf-32-le no BOM": line_text.encode("utf-32-le")}
tmp = tempfile.mkdtemp(prefix="ce_h21_")
found = {}
try:
    for form, data in forms.items():
        p = Path(tmp) / "notes.txt"
        p.write_bytes(data)
        found[form] = ts.credentials("notes.txt", ts.file_text(p))
finally:
    shutil.rmtree(tmp)
assert found["utf-16 with BOM"] and found["utf-32 with BOM"], found  # control: the scan ran and decodes a BOM
bomless_missed = [f for f in forms if "no BOM" in f and not found[f]]
line = (f"no BOM: {len(bomless_missed)} of 3 missed ({', '.join(bomless_missed)}); .pem in another case missed: "
        f"{cased_missed}; outside the stated list (not counted): {outside_missed}; controls found")
if bomless_missed or cased_missed:
    print("REPRODUCED: " + line)
    sys.exit(1)
print("NOT REPRODUCED: " + line)
sys.exit(0)
