"""在无账号、无网络的一次性容器中检查二合一 IPA 的信任校验。

python3 nas/check_livecontainer.py /path/to/official.ipa <official-sha256>
"""
import argparse
import hashlib
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ipa", type=Path)
    parser.add_argument("sha256", help="从官方发布记录独立核对的摘要")
    parser.add_argument("--image", default="oneduo-nas:0.2.5-livecontainer")
    args = parser.parse_args()
    ipa = args.ipa.resolve(strict=True)
    with ipa.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest != args.sha256:
        parser.error("输入文件与指定的官方 SHA-256 不符")
    for label, trusted, marker in (
        ("missing", "", "SHA-256"),
        ("wrong", "0" * 64, "SHA-256"),
        ("matching", digest, "No account selected"),
    ):
        result = subprocess.run([
            "docker", "run", "--rm", "--network", "none",
            "-v", str(ipa) + ":/tmp/official.ipa:ro",
            "-e", "ONETAP_LIVECONTAINER_SHA256=" + trusted,
            "--entrypoint", "/opt/oneduo/bin/plumesign", args.image,
            "sign", "--apple-id", "-p", "/tmp/official.ipa", "-o", "/tmp/test.ipa",
        ], capture_output=True, text=True, timeout=120)
        if result.returncode == 0 or marker.lower() not in (result.stdout + result.stderr).lower():
            raise RuntimeError(f"{label}: 未得到预期的拒绝结果：{result.stderr[-600:]}")
        print(f"{label}: passed")


if __name__ == "__main__":
    main()
