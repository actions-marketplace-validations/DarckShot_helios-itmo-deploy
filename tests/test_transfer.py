"""Use real rsync with a simulated SSH transport in a disposable directory."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ACTION = Path(__file__).resolve().parents[1] / "deploy.sh"

SSH = """#!/usr/bin/env python3
import os
import stat
import sys
from pathlib import Path

args = sys.argv[1:]
assert args[:2] == ["-p", "2222"], args
key = Path(args[args.index("-i") + 1])
assert key.read_text() == "test-key\\n"
assert stat.S_IMODE(key.stat().st_mode) == 0o600
assert "StrictHostKeyChecking=yes" in args
assert "BatchMode=yes" in args
known_hosts = Path(next(s.partition("=")[2] for s in args if s.startswith("UserKnownHostsFile=")))
assert known_hosts.read_text() == "test-host-key\\n"
assert "DEPLOY_KEY" not in os.environ
assert "DEPLOY_KNOWN_HOSTS" not in os.environ
i = args.index("rsync")
assert "test.example" in args[:i]
Path(os.environ["TRANSFER_MARKER"]).write_text(str(key.parent))
os.chdir(os.environ["REMOTE_ROOT"])
os.execvp("rsync", args[i:])
"""


class TransferTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        root = Path(work.name)
        source = root / "site with spaces"
        source.mkdir()
        (source / "index.html").write_text("new content")
        self.target = root / "remote" / "public_html" / "lab"
        self.target.mkdir(parents=True)
        (self.target / "old.txt").write_text("existing file")
        self.output = root / "output"
        self.marker = root / "transfer"
        bin_path = root / "bin"
        bin_path.mkdir()
        ssh = bin_path / "ssh"
        ssh.write_text(SSH)
        ssh.chmod(0o755)
        self.env = {
            **os.environ,
            "PATH": str(bin_path) + os.pathsep + os.environ["PATH"],
            "DEPLOY_HOST": "test.example",
            "DEPLOY_USER": "runner",
            "DEPLOY_PORT": "2222",
            "DEPLOY_SOURCE": str(source),
            "DEPLOY_DESTINATION": "public_html/lab/",
            "DEPLOY_KEY": "test-key",
            "DEPLOY_KNOWN_HOSTS": "test-host-key",
            "DEPLOY_DELETE": "false",
            "GITHUB_OUTPUT": str(self.output),
            "REMOTE_ROOT": str(root / "remote"),
            "TRANSFER_MARKER": str(self.marker),
        }

    def run_action(self, **env):
        return subprocess.run(
            ["bash", str(ACTION)], env={**self.env, **env}, capture_output=True, text=True
        )

    def assert_transfer(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.target / "index.html").read_text(), "new content")
        self.assertEqual(self.output.read_text(), "destination=runner@test.example:public_html/lab/\n")
        self.assertFalse(Path(self.marker.read_text()).exists())

    def test_preserves_remote_files_by_default(self):
        self.assert_transfer(self.run_action())
        self.assertTrue((self.target / "old.txt").exists())

    def test_delete_removes_remote_only_files(self):
        self.assert_transfer(self.run_action(DEPLOY_DELETE="true"))
        self.assertFalse((self.target / "old.txt").exists())

    def test_invalid_inputs_stop_before_transfer(self):
        for changes in (
            {"DEPLOY_DELETE": "yes"},
            {"DEPLOY_DESTINATION": "public_html/../other"},
            {"DEPLOY_DESTINATION": "public_html/lab;exit"},
            {"DEPLOY_PORT": "65536"},
            {"DEPLOY_KNOWN_HOSTS": ""},
        ):
            with self.subTest(changes=changes):
                self.assertNotEqual(self.run_action(**changes).returncode, 0)
                self.assertFalse(self.marker.exists())
        self.assertTrue((self.target / "old.txt").exists())

    def test_delete_refuses_empty_source(self):
        (Path(self.env["DEPLOY_SOURCE"]) / "index.html").unlink()
        self.assertNotEqual(self.run_action(DEPLOY_DELETE="true").returncode, 0)
        self.assertFalse(self.marker.exists())
        self.assertTrue((self.target / "old.txt").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
