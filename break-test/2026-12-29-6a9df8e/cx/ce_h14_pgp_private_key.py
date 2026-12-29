"""H14: a PGP (OpenPGP armor) or PuTTY private key is not a "private key" to the credential scan.

python3 -I ce_h14_pgp_private_key.py <tree root>
Each key header is built at run time, so this file holds none of the strings a scan reports. The scan is run as
CredentialTests runs it: credentials(name, file_text(path)) on a planted file in a temporary directory.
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

tmp = tempfile.mkdtemp(prefix="ce_h14_")
try:
    def scan(text):
        p = Path(tmp) / "notes.txt"
        p.write_text(text, encoding="utf-8")
        return [x.split(": ", 1)[1] for x in ts.credentials("notes.txt", ts.file_text(p))]

    # control: the scan ran and finds a PEM/OpenSSH private key header
    pem = scan("-----BEGIN " + "RSA " + "PRIVATE KEY-----\nAAAA\n")
    ossh = scan("-----BEGIN " + "OPENSSH " + "PRIVATE KEY-----\nAAAA\n")
    assert pem == ["private key"] and ossh == ["private key"], (pem, ossh)
    pgp = scan("-----BEGIN " + "PGP " + "PRIVATE KEY BLOCK-----\n\nlQOYBF" + "x" * 40 + "\n")
    putty = scan("PuTTY-User-Key-File-" + "3: ssh-ed25519\nEncryption: none\nPrivate-Lines: 1\nAAAA\n")
finally:
    shutil.rmtree(tmp)

if pgp == [] or putty == []:
    print(f"REPRODUCED: PGP private key block -> {pgp}, PuTTY private key file -> {putty}; "
          f"control PEM RSA -> {pem}, OpenSSH -> {ossh}")
    sys.exit(1)
print(f"NOT REPRODUCED: PGP -> {pgp}, PuTTY -> {putty}")
sys.exit(0)
