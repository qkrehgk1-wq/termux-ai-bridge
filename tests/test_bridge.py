import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import setup as install

ROOT = Path(__file__).resolve().parents[1]

def run(job):
    env = dict(os.environ)
    if job is None:
        env.pop("SSH_ORIGINAL_COMMAND", None)
    else:
        env["SSH_ORIGINAL_COMMAND"] = job
    proc = subprocess.run([sys.executable, "-I", ROOT / "runner.py"], env=env,
                          capture_output=True, text=True, timeout=5, check=False)
    return proc.returncode, json.loads(proc.stdout), proc.stderr

class Runner(unittest.TestCase):
    def test_health(self):
        self.assertEqual(run("health"), (0, {"ok": True, "job": "health",
                         "result": {"status": "ok", "version": "0.1.0"}}, ""))

    def test_disk(self):
        status, body, stderr = run("disk")
        self.assertEqual((status, stderr), (0, ""))
        self.assertTrue(body["ok"])
        self.assertGreaterEqual(body["result"]["free_bytes"], 0)
        self.assertGreaterEqual(body["result"]["total_bytes"], body["result"]["free_bytes"])

    def test_reject_no_command(self):
        self.assertEqual(run(None), (2, {"ok": False, "error": "job_not_allowed"}, ""))

    def test_reject_unknown_and_arguments(self):
        for name in ("unknown", "HEALTH", "health verbose", "disk /tmp", "disk\n", " health"):
            with self.subTest(name=name):
                self.assertEqual(run(name), (2, {"ok": False, "error": "job_not_allowed"}, ""))

class Installer(unittest.TestCase):
    def test_private_addresses(self):
        for addr in ("10.1.2.3", "172.16.1.1", "192.168.1.8", "100.64.3.4"):
            self.assertEqual(install.private_ipv4(addr), addr)

    def test_reject_other_addresses(self):
        for value in ("0.0.0.0", "127.0.0.1", "8.8.8.8", "::", "192.168.1.0/24", "192.168.0.0"):
            with self.subTest(value=value), self.assertRaises(install.argparse.ArgumentTypeError):
                install.private_ipv4(value)

    def test_strip_key_comment(self):
        wire = base64.b64encode(install.KEY_HEADER + b"1" * 32)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "key.pub"
            path.write_bytes(b"ssh-ed25519 " + wire + b" private-comment\n")
            self.assertEqual(install.public_key(path), "ssh-ed25519 " + wire.decode())

    def test_reject_wrong_key_type_and_multiple_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "key.pub"
            for invalid in (b"ssh-rsa abc", b"ssh-ed25519 invalid", b"ssh-ed25519 a\nssh-ed25519 b"):
                path.write_bytes(invalid)
                with self.assertRaises(ValueError):
                    install.public_key(path)

    def test_config_enforces_restrictions(self):
        config = install.config(Path("/data/local/example"), Path("/data/local/python"),
                                "u0_a10", "192.168.1.50")
        for value in ("PasswordAuthentication no", "AuthenticationMethods publickey",
                      "DisableForwarding yes", "PermitTTY no", "PermitUserRC no",
                      "ListenAddress 192.168.1.50", "ForceCommand /data/local/python -I"):
            self.assertIn(value, config.splitlines() if not value.startswith("ForceCommand") else config)

    def test_unsafe_install_paths(self):
        for root in (Path("/tmp/test space"), Path("relative"), Path("/tmp/a/../b")):
            with self.assertRaises(ValueError):
                install.config(root, Path("/usr/bin/python3"), "example", "192.168.1.50")

if __name__ == "__main__":
    unittest.main()
