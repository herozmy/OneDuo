"""无 NAS、无网络的飞牛安装回归检查：python3 nas/test_fnos.py。"""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parent.parent


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.bin = self.work / "bin"
        self.bin.mkdir()
        for name in ("install-fnos.sh", "docker-compose.yml"):
            shutil.copy2(ROOT / "nas" / name, self.work / name)
        self.env = {**os.environ, "PATH": str(self.bin) + os.pathsep + os.environ["PATH"],
                    "CALL_LOG": str(self.work / "calls")}
        self.stub("uname", 'echo "${TEST_ARCH:-x86_64}"')
        self.stub("sleep", ":")
        self.stub("docker", '''echo "$*" >> "$CALL_LOG"
case "$*" in
  "info") ;;
  "compose -p oneduo -f docker-compose.yml config --images") echo "${TEST_IMAGE:-oneduo-nas:0.2.5}" ;;
  image*) echo "linux/${TEST_DOCKER_ARCH:-amd64}" ;;
esac''')
        self.stub("curl", '''if [ "${TEST_NOT_READY:-0}" = 1 ]; then exit 1; fi
echo '{"oneduo": true}' ''')

    def stub(self, name, body):
        p = self.bin / name
        p.write_text("#!/bin/sh\nset -eu\n" + body + "\n")
        p.chmod(0o700)

    def install(self, **env):
        return subprocess.run(["sh", "install-fnos.sh"], cwd=self.work,
                              env={**self.env, **env}, capture_output=True, text=True, errors="replace")

    def test_creates_private_password_and_preserves_it_on_rerun(self):
        first = self.install()
        self.assertEqual(first.returncode, 0, first.stderr)
        p = self.work / ".env"
        password = p.read_text()
        self.assertRegex(password, r"^ONETAP_PASSWORD=[0-9a-f]{32}\n$")
        self.assertEqual(p.stat().st_mode & 0o777, 0o600)
        self.assertTrue((self.work / "data").is_dir())
        self.assertEqual(self.install().returncode, 0)
        self.assertEqual(p.read_text(), password)

    def test_arm64_uses_matching_loaded_image(self):
        r = self.install(TEST_ARCH="aarch64", TEST_DOCKER_ARCH="arm64")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_unsupported_architecture_does_not_start(self):
        r = self.install(TEST_ARCH="riscv64")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse((self.work / ".env").exists())

    def test_wrong_compose_image_does_not_start(self):
        r = self.install(TEST_IMAGE="unexpected:latest")
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("up -d", (self.work / "calls").read_text())

    def test_readiness_failure_is_reported(self):
        r = self.install(TEST_NOT_READY="1")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("网页未就绪", r.stderr)

    def test_bad_download_checksum_never_loads_or_starts(self):
        self.stub("docker", '''echo "$*" >> "$CALL_LOG"
case "$*" in
  *"config --images") echo oneduo-nas:0.2.5 ;;
  image*) exit 1 ;;
esac''')
        self.stub("curl", '''while [ "$#" -gt 0 ]; do
if [ "$1" = -o ]; then printf invalid > "$2"; exit 0; fi
shift
done
exit 1''')
        self.stub("sha256sum", "exit 1")
        r = self.install()
        self.assertNotEqual(r.returncode, 0)
        calls = (self.work / "calls").read_text()
        self.assertNotIn("load -i", calls)
        self.assertNotIn("up -d", calls)

    def release_install(self, **env):
        shutil.copy2(ROOT / "nas/install-fnos-release.sh", self.work / "install-fnos-release.sh")
        self.stub("docker", '''echo "$*" >> "$CALL_LOG"
case "$*" in
  *"config --images") echo oneduo-nas:fnos ;;
  *"org.opencontainers.image.version"*) echo v0.2.8-fnos.1 ;;
  image*) echo linux/amd64 ;;
esac''')
        return subprocess.run(["sh", "install-fnos-release.sh"], cwd=self.work,
                              env={**self.env, **env}, capture_output=True, text=True, errors="replace")

    def test_release_loaded_image_creates_private_configuration(self):
        r = self.release_install()
        self.assertEqual(r.returncode, 0, r.stderr)
        p = self.work / ".env"
        self.assertIn("ONETAP_IMAGE=oneduo-nas:fnos", p.read_text())
        self.assertEqual(p.stat().st_mode & 0o777, 0o600)

    def test_release_rejects_invalid_tag(self):
        r = self.release_install(ONETAP_RELEASE_TAG="../../other")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse((self.work / ".env").exists())

    def test_release_never_takes_over_existing_configuration(self):
        p = self.work / ".env"
        original = "ONETAP_PASSWORD=old-password\n"
        p.write_text(original)
        r = self.release_install()
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(p.read_text(), original)
        self.assertNotIn("up -d", (self.work / "calls").read_text())


class ForkUpdateTests(unittest.TestCase):
    def test_packaged_fork_never_updates_to_upstream(self):
        import sys
        sys.path.insert(0, str(ROOT / "py"))
        from app import selfupdate
        with patch.object(sys, "frozen", True, create=True), \
             patch.object(selfupdate, "platform_key", return_value="windows"):
            self.assertFalse(selfupdate.can_self_update())


class DiscoveryTests(unittest.TestCase):
    def test_existing_oneduo_is_marked_installed(self):
        spec = importlib.util.spec_from_file_location("nasfind", ROOT / "py/app/nasfind.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with patch.object(module, "_open", side_effect=lambda port, host: port == 8686), \
             patch.object(module, "_get", return_value={"oneduo": True}):
            found = module._probe("192.0.2.1")
        self.assertTrue(found["installed"])
        self.assertEqual(found["kind"], "oneduo")


if __name__ == "__main__":
    unittest.main()
