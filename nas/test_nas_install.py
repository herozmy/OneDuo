"""飞牛内置部署与迁移回归：python3 nas/test_nas_install.py。所有写入限于临时目录。"""
import base64
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "py"))
from app import core, fnosinstall, nasinstall


class SettingsTests(unittest.TestCase):
    def test_valid_custom_settings(self):
        host, c = fnosinstall._settings("http://192.0.2.1:18686", {"ssh_port": "2222", "app_port": "18687", "ipa_sha256": "A" * 64})
        self.assertEqual(host, "192.0.2.1")
        self.assertEqual((c["ssh_port"], c["app_port"], c["ipa_sha256"]), (2222, 18687, "a" * 64))

    def test_invalid_inputs_are_rejected(self):
        for options in ({"ssh_port": 0}, {"ssh_port": True}, {"app_port": "1;id"}, {"app_port": 27015},
                        {"directory": "/etc/oneduo"}, {"directory": "/vol1/1000/../etc"},
                        {"ipa_sha256": "untrusted"}, []):
            with self.subTest(options=options), self.assertRaises(core.SignError):
                fnosinstall._settings("192.0.2.1", options)
        for addr in ("", "http://user:pw@host", "host/path", "http://host?token=x", "host:invalid", "http://[::1]"):
            with self.subTest(addr=addr), self.assertRaises(core.SignError):
                fnosinstall._settings(addr, {})

    def test_dispatch_is_explicit_and_keeps_legacy_synology_default(self):
        with patch.object(fnosinstall, "install", return_value={"ok": True}) as f, patch.object(nasinstall, "Synology") as syno:
            nasinstall.install("192.0.2.1", "u", "p", kind="fnos", options={"ssh_port": 22})
            f.assert_called_once()
            syno.assert_not_called()
            with self.assertRaises(core.SignError):
                nasinstall.install("192.0.2.1", "u", "p", kind="unknown")
            syno.side_effect = core.SignError("synology path")
            with self.assertRaisesRegex(core.SignError, "synology path"):
                nasinstall.install("192.0.2.1", "u", "p")


class RemoteDeployTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "oneduo"
        self.calls = []
        self.existing = None
        self.start = False
        self.fail_start = False
        self.fail_pull = False
        self.busy_port = False
        self.foreign_owner = False

    def docker(self, args, **kwargs):
        self.calls.append(args)
        out, code = "", 0
        if args[:2] == ["docker", "inspect"]:
            if self.existing:
                out = json.dumps([self.existing])
            elif self.start:
                out = json.dumps([{"Id": "owned-id", "Config": {"Labels": {"com.docker.compose.project.working_dir": str(self.root) + ("-foreign" if self.foreign_owner else "")}}}])
            else:
                code = 1
        elif args[:3] == ["docker", "info", "--format"]:
            out = "x86_64"
        elif args[:2] == ["docker", "pull"] and self.fail_pull:
            code = 1
        elif args[-2:] == ["up", "-d"]:
            self.start = True
            if self.fail_start:
                code = 1
        return subprocess.CompletedProcess(args, code, out, "simulated failure" if code else "")

    def deploy(self):
        output = io.StringIO()
        cfg = {"directory": str(self.root), "app_port": 18687, "ipa_sha256": "a" * 64}
        response = MagicMock()
        response.__enter__.return_value = response
        response.read.side_effect = lambda: b'{"oneduo":true,"r":[]}'
        old_umask = os.umask(0o077)
        try:
            with patch.object(sys, "argv", ["deploy", json.dumps(cfg)]), \
                 patch("subprocess.run", side_effect=self.docker), \
                 patch("socket.socket") as sock, \
                 patch("urllib.request.urlopen", return_value=response), \
                 patch("time.sleep"), contextlib.redirect_stdout(output):
                if self.busy_port:
                    sock.return_value.__enter__.return_value.bind.side_effect = OSError("address in use")
                try:
                    exec(compile(fnosinstall.REMOTE_DEPLOY, "<fnos-deploy>", "exec"), {})
                except SystemExit:
                    pass
        finally:
            os.umask(old_umask)
        return [json.loads(line) for line in output.getvalue().splitlines()]

    def test_fresh_install_creates_private_files_and_uses_password(self):
        events = self.deploy()
        r = events[-1]["result"]
        self.assertFalse(r["existing"])
        self.assertEqual(r["port"], 18687)
        self.assertEqual((self.root / ".env").stat().st_mode & 0o777, 0o600)
        self.assertIn(r["web_password"], (self.root / ".env").read_text())
        compose = json.loads((self.root / "docker-compose.json").read_text())
        self.assertEqual(compose["services"]["oneduo"]["environment"]["ONETAP_PORT"], "18687")
        self.assertIn("ONETAP_LIVECONTAINER_SHA256", compose["services"]["oneduo"]["environment"])

    def test_existing_service_is_read_only_and_reuses_actual_port_and_password(self):
        self.existing = {"State": {"Running": True}, "HostConfig": {"NetworkMode": "host"},
                         "Config": {"Env": ["ONETAP_PORT=18686", "ONETAP_DATA_DIR=/data/app", "ONETAP_PASSWORD=existing-test-password"]}}
        events = self.deploy()
        self.assertEqual(events[-1]["result"], {"port": 18686, "web_password": "existing-test-password", "existing": True})
        self.assertFalse(self.root.exists())
        self.assertFalse(any(a[1] in ("compose", "pull", "rm") for a in self.calls))

    def test_existing_directory_is_never_overwritten(self):
        self.root.mkdir()
        marker = self.root / "important.txt"
        marker.write_text("keep")
        self.assertIn("error", self.deploy()[-1])
        self.assertEqual(marker.read_text(), "keep")
        self.assertFalse(any(a[1] == "pull" for a in self.calls))

    def test_pull_failure_does_not_write_configuration(self):
        self.fail_pull = True
        self.assertIn("error", self.deploy()[-1])
        self.assertFalse(self.root.exists())

    def test_failed_start_only_removes_own_container_and_keeps_files(self):
        self.fail_start = True
        self.assertIn("error", self.deploy()[-1])
        self.assertTrue((self.root / ".env").exists())
        self.assertIn(["docker", "rm", "-f", "owned-id"], self.calls)
        self.assertFalse(any("down" in a or "prune" in a for a in self.calls))

    def test_busy_port_stops_before_pulling_or_writing(self):
        self.busy_port = True
        self.assertIn("error", self.deploy()[-1])
        self.assertFalse(self.root.exists())
        self.assertFalse(any(a[1] == "pull" for a in self.calls))

    def test_name_collision_never_replaces_an_unrelated_container(self):
        self.existing = {"State": {"Running": True}, "HostConfig": {"NetworkMode": "host"}, "Config": {"Env": []}}
        self.assertIn("error", self.deploy()[-1])
        self.assertFalse(self.root.exists())
        self.assertFalse(any(a[1] in ("pull", "rm", "compose") for a in self.calls))

    def test_rollback_never_removes_a_container_owned_by_another_directory(self):
        self.fail_start = True
        self.foreign_owner = True
        self.assertIn("error", self.deploy()[-1])
        self.assertFalse(any(a[1] == "rm" for a in self.calls))


class SshTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.client = MagicMock()
        self.fake = types.ModuleType("paramiko")
        self.fake.MissingHostKeyPolicy = object
        self.fake.SSHClient = MagicMock(return_value=self.client)
        self.fake.BadHostKeyException = type("BadHostKey", (Exception,), {})
        self.fake.AuthenticationException = type("AuthError", (Exception,), {})
        self.fake.SSHException = type("SshError", (Exception,), {})
        self.key = MagicMock()
        self.key.asbytes.return_value = b"fake-host-key"
        self.key.get_name.return_value = "ssh-ed25519"
        self.fingerprint = "SHA256:" + base64.b64encode(hashlib.sha256(b"fake-host-key").digest()).decode().rstrip("=")

    def install(self, options=None):
        with patch.dict(sys.modules, {"paramiko": self.fake}), patch.object(core, "data_dir", return_value=Path(self.temp.name)):
            return fnosinstall.install("192.0.2.1", "admin", "test-login-password", options)

    def test_unknown_host_is_not_silently_trusted(self):
        def connect(*args, **kwargs):
            self.client.set_missing_host_key_policy.call_args.args[0].missing_host_key(self.client, "192.0.2.1", self.key)
        self.client.connect.side_effect = connect
        with self.assertRaises(fnosinstall.NeedHostKey) as c:
            self.install()
        self.assertEqual(c.exception.fingerprint, self.fingerprint)
        self.client.exec_command.assert_not_called()
        self.client.close.assert_called_once()

    def test_confirmed_fingerprint_is_saved_and_sudo_password_never_enters_command(self):
        known = Path(self.temp.name) / "nas_known_hosts"
        self.client.save_host_keys.side_effect = lambda p: Path(p).write_text("trusted-test-key")
        def connect(*args, **kwargs):
            self.client.set_missing_host_key_policy.call_args.args[0].missing_host_key(self.client, "192.0.2.1", self.key)
        self.client.connect.side_effect = connect
        identity = MagicMock()
        identity.read.return_value = b"1000\n"
        stdin, stdout, stderr = MagicMock(), MagicMock(), MagicMock()
        stdout.__iter__.return_value = iter([json.dumps({"result": {"port": 18687, "web_password": "test-web-password"}})])
        stdout.channel.recv_exit_status.return_value = 0
        stderr.read.return_value = b""
        self.client.exec_command.side_effect = [(None, identity, None), (stdin, stdout, stderr)]
        r = self.install({"host_key": self.fingerprint, "app_port": 18687, "directory": "/vol1/1000/a';echo harmless"})
        command = self.client.exec_command.call_args.args[0]
        self.assertTrue(command.startswith("sudo -k -S -p '' -- python3 -c "))
        self.assertEqual(shlex.split(command)[-2], fnosinstall.REMOTE_DEPLOY)
        self.assertEqual(json.loads(shlex.split(command)[-1])["directory"], "/vol1/1000/a';echo harmless")
        self.assertNotIn("test-login-password", command)
        self.assertNotIn("test-web-password", command)
        stdin.write.assert_called_once_with("test-login-password\n")
        self.assertEqual(known.stat().st_mode & 0o777, 0o600)
        self.assertEqual(r["url"], "http://192.0.2.1:18687")
        self.client.close.assert_called_once()

    def test_changed_known_host_key_is_rejected(self):
        self.client.connect.side_effect = self.fake.BadHostKeyException("changed")
        with self.assertRaisesRegex(core.SignError, "已变化"):
            self.install({"host_key": self.fingerprint})
        self.client.exec_command.assert_not_called()


class DesktopApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        home = Path(self.temp.name)
        (home / "Library/Logs").mkdir(parents=True)
        with patch("pathlib.Path.home", return_value=home), patch.dict(os.environ, {"ONETAP_DATA_DIR": str(home / "data")}):
            from app import webui
        self.webui = webui
        self.api = webui.Api()
        self.events = []
        self.api.push = lambda kind, data=None: self.events.append((kind, data))

    def invoke(self, result=None, error=None, move_error=None):
        class InlineThread:
            def __init__(self, target, **kwargs): self.target = target
            def start(self): self.target()
        from app import nasmove
        with patch.object(nasinstall, "install", return_value=result, side_effect=error), \
             patch.object(nasmove, "move", return_value={"devices": 1, "apple_id": True, "installs": 1}, side_effect=move_error) as move, \
             patch.object(core, "set_pref") as pref, \
             patch.object(self.webui.threading, "Thread", InlineThread):
            self.api.install_to_nas("192.0.2.1", "admin", "login-secret", kind="fnos", options={})
        return move, pref

    def test_generated_web_password_is_used_for_migration_but_not_saved_in_preferences(self):
        move, pref = self.invoke({"url": "http://192.0.2.1:18686", "web_password": "web-secret"})
        move.assert_called_once_with("http://192.0.2.1:18686", "web-secret")
        pref.assert_called_once_with("nas_addr", "http://192.0.2.1:18686")
        self.assertEqual(self.events[-1][0], "nas_done")
        self.assertFalse(self.api._nas_lock.locked())

    def test_host_confirmation_releases_lock_without_migration(self):
        move, _ = self.invoke(error=fnosinstall.NeedHostKey("192.0.2.1", "SHA256:test"))
        move.assert_not_called()
        self.assertEqual(self.events[-1][0], "nas_hostkey")
        self.assertFalse(self.api._nas_lock.locked())

    def test_migration_failure_keeps_access_to_successfully_deployed_service(self):
        self.invoke({"url": "http://192.0.2.1:18686", "web_password": "web-secret"}, move_error=core.SignError("手机未配对"))
        event, result = self.events[-1]
        self.assertEqual(event, "nas_done")
        self.assertEqual(result["migration_error"], "手机未配对")
        self.assertEqual(result["web_password"], "web-secret")
        self.assertEqual(result["devices"], 0)
        self.assertFalse(self.api._nas_lock.locked())


if __name__ == "__main__":
    unittest.main()
