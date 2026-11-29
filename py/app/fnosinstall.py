"""电脑版内置的飞牛 SSH 部署；不下载或要求用户运行外部 sh 文件。"""
from __future__ import annotations

import base64
import hashlib
import json
import re
import shlex
from pathlib import PurePosixPath
from urllib.parse import urlsplit

from . import core


class NeedHostKey(core.SignError):
    def __init__(self, host: str, fingerprint: str):
        super().__init__("首次连接飞牛，请核对 SSH 主机指纹")
        self.host = host
        self.fingerprint = fingerprint


def _settings(addr: str, options: dict | None) -> tuple[str, dict]:
    try:
        u = urlsplit(addr.strip() if "://" in addr else "//" + addr.strip())
        if (u.scheme not in ("", "http", "https") or not u.hostname or u.username or u.password
                or u.path not in ("", "/") or u.query or u.fragment):
            raise ValueError
        host = u.hostname
        if any(c.isspace() for c in host):
            raise ValueError
        u.port  # 校验地址中已有的端口；SSH 端口单独配置。
    except ValueError:
        raise core.SignError("请填写飞牛 IP 或主机名，不要包含账号、路径或查询参数") from None
    if ":" in host:
        raise core.SignError("请使用飞牛 IPv4 地址或主机名，当前 NAS 网页服务仅监听 IPv4")
    if options is not None and not isinstance(options, dict):
        raise core.SignError("飞牛安装参数格式不对")
    options = options or {}
    result = {}
    for key, default in (("ssh_port", 22), ("app_port", 8686)):
        value = options.get(key, default)
        try:
            if isinstance(value, bool) or not str(value).isdigit() or not 1 <= int(value) <= 65535:
                raise ValueError
            result[key] = int(value)
        except (TypeError, ValueError):
            raise core.SignError("SSH 和网页端口必须是 1–65535 的整数") from None
    if result["app_port"] == 27015:
        raise core.SignError("网页端口不能与手机连接服务的 27015 端口相同")
    directory = str(options.get("directory", "/vol1/1000/appdata/oneduo")).rstrip("/")
    if (not re.match(r"^/vol[0-9]+/", directory) or len(PurePosixPath(directory).parts) < 4
            or ".." in PurePosixPath(directory).parts or any(c in directory for c in "\r\n\0")):
        raise core.SignError("部署目录应位于飞牛持久存储，例如 /vol1/1000/appdata/oneduo")
    digest = str(options.get("ipa_sha256", "")).strip().lower()
    if digest and not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise core.SignError("二合一 IPA 的 SHA-256 应为 64 位十六进制字符，可先留空")
    result.update(directory=directory, ipa_sha256=digest)
    return host, result


# 只通过加密 SSH 执行内置 Python；配置中不包含 SSH 密码，网页密码在 NAS 本机生成。
REMOTE_DEPLOY = r'''
import json, os, pathlib, secrets, socket, subprocess, sys, time, urllib.request
cfg = json.loads(sys.argv[1])
os.umask(0o077)

def emit(kind, data):
    print(json.dumps({kind: data}, ensure_ascii=False), flush=True)

def step(key, text):
    emit("step", {"key": key, "text": text})

def run(args, timeout=60):
    p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    if p.returncode:
        raise RuntimeError((p.stderr or p.stdout or "命令失败")[-350:])
    return p.stdout

def ping(port, password):
    url = "http://127.0.0.1:" + str(port)
    with urllib.request.urlopen(url + "/api/ping", timeout=3) as r:
        if not json.load(r).get("oneduo"):
            raise RuntimeError("该端口运行的不是一键签")
    req = urllib.request.Request(url + "/api/accounts", data=b"[]",
        headers={"X-OneTap-Password": password, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as r:
        if "r" not in json.load(r):
            raise RuntimeError("一键签网页认证失败")

created = False
root = pathlib.Path(cfg["directory"])
try:
    step("check", "检查飞牛 Docker 与已有部署…")
    run(["docker", "info"])
    old = subprocess.run(["docker", "inspect", "oneduo"], capture_output=True, text=True)
    if old.returncode == 0:
        c = json.loads(old.stdout)[0]
        env = dict(x.split("=", 1) for x in c["Config"].get("Env", []) if "=" in x)
        if (not c["State"].get("Running") or c["HostConfig"]["NetworkMode"] != "host"
                or "ONETAP_PORT" not in env or "ONETAP_DATA_DIR" not in env):
            raise RuntimeError("已有名为 oneduo 的容器，但不是可连接的 NAS 服务；不会覆盖，请先核对")
        port = int(env["ONETAP_PORT"])
        password = env.get("ONETAP_PASSWORD", "")
        ping(port, password)
        emit("result", {"port": port, "web_password": password, "existing": True})
        sys.exit(0)
    run(["docker", "compose", "version"])
    if run(["docker", "ps", "-aq", "--filter", "label=com.docker.compose.project=oneduo"]).strip():
        raise RuntimeError("已有 oneduo Compose 项目，不会覆盖；请选择仅迁移或使用已有管理页")
    if root.exists():
        raise RuntimeError("部署目录已存在，为避免覆盖数据已停止；请选择新的空目录名或仅迁移")
    if not root.parent.is_dir():
        raise RuntimeError("部署目录的父目录不存在，请选择已有持久目录下的新文件夹名")
    for port in (cfg["app_port"], 27015):
        with socket.socket() as s:
            s.bind(("0.0.0.0", port))
    arch = run(["docker", "info", "--format", "{{.Architecture}} "]).strip()
    if arch in ("amd64", "x86_64"):
        images = ["herozmy/oneduo:0.2.8-fnos.1-amd64", "ghcr.io/herozmy/oneduo:0.2.8-fnos.1"]
    elif arch in ("arm64", "aarch64"):
        images = ["ghcr.io/herozmy/oneduo:0.2.8-fnos.1"]
    else:
        raise RuntimeError("暂不支持这台飞牛的处理器：" + arch)
    step("upload", "拉取已发布的适配镜像…（" + arch + "）")
    for image in images:
        try:
            run(["docker", "pull", image], timeout=600)
            break
        except RuntimeError:
            if image == images[-1]:
                raise
    step("project", "创建私有配置并启动一键签…")
    root.mkdir(mode=0o700)
    created = True
    (root / "data").mkdir(mode=0o700)
    password = secrets.token_hex(16)
    with (root / ".env").open("x") as f:
        f.write("ONETAP_PASSWORD=" + password + "\nONETAP_LIVECONTAINER_SHA256=" + cfg["ipa_sha256"] + "\n")
    compose = {"services": {"oneduo": {
        "image": image, "container_name": "oneduo", "network_mode": "host",
        "restart": "unless-stopped", "volumes": [{"type": "bind", "source": str(root / "data"), "target": "/data"}],
        "environment": {"ONETAP_PORT": str(cfg["app_port"]),
            "ONETAP_PASSWORD": "${ONETAP_PASSWORD:?required}",
            "ONETAP_LIVECONTAINER_SHA256": "${ONETAP_LIVECONTAINER_SHA256:-}"}}}}
    with (root / "docker-compose.json").open("x") as f:
        json.dump(compose, f, indent=2)
    run(["docker", "compose", "--project-directory", str(root), "-p", "oneduo",
         "-f", str(root / "docker-compose.json"), "up", "-d"], timeout=180)
    step("wait", "等待网页启动并检查密码认证…")
    for _ in range(30):
        try:
            ping(cfg["app_port"], password)
            emit("result", {"port": cfg["app_port"], "web_password": password,
                            "existing": False, "directory": str(root), "image": image})
            break
        except Exception:
            time.sleep(2)
    else:
        raise RuntimeError("网页启动超时，请到飞牛 Docker 查看 oneduo 日志")
except Exception as e:
    # 只清理由本次新目录创建的容器，配置和数据保留，不删除用户文件。
    if created:
        c = subprocess.run(["docker", "inspect", "oneduo"], capture_output=True, text=True)
        if c.returncode == 0:
            info = json.loads(c.stdout)[0]
            labels = info["Config"].get("Labels") or {}
            if labels.get("com.docker.compose.project.working_dir") == str(root):
                subprocess.run(["docker", "rm", "-f", info["Id"]], capture_output=True)
    emit("error", "飞牛部署未完成：" + str(e) + ("；配置和数据保留在 " + str(root) if created else ""))
    sys.exit(1)
'''


def install(addr, user, password, options=None, step=lambda k, t: None, progress=lambda p: None):
    host, cfg = _settings(addr, options)
    if not user or not password:
        raise core.SignError("请填写飞牛 SSH 账号和密码")
    if any(c in password for c in "\r\n"):
        raise core.SignError("SSH 密码不能包含换行")
    try:
        import paramiko
    except ImportError:
        raise core.SignError("此电脑版缺少飞牛 SSH 组件，请安装包含 paramiko 的新版") from None
    known = core.data_dir() / "nas_known_hosts"
    accepted = (options or {}).get("host_key", "")

    class ConfirmKey(paramiko.MissingHostKeyPolicy):
        def missing_host_key(self, client, hostname, key):
            fingerprint = "SHA256:" + base64.b64encode(hashlib.sha256(key.asbytes()).digest()).decode().rstrip("=")
            if accepted != fingerprint:
                raise NeedHostKey(hostname, fingerprint)
            client.get_host_keys().add(hostname, key.get_name(), key)
            client.save_host_keys(str(known))
            known.chmod(0o600)

    client = paramiko.SSHClient()
    try:
        client.load_system_host_keys()
        if known.exists():
            client.load_host_keys(str(known))
        client.set_missing_host_key_policy(ConfirmKey())
        step("connect", "连接飞牛 SSH…")
        client.connect(host, port=cfg["ssh_port"], username=user, password=password,
                       timeout=10, banner_timeout=15, auth_timeout=15,
                       allow_agent=False, look_for_keys=False)
        step("login", "SSH 登录成功，检查部署权限…")
        _, stdout, _ = client.exec_command("id -u", timeout=10)
        sudo = stdout.read().decode().strip() != "0"
        command = "python3 -c " + shlex.quote(REMOTE_DEPLOY) + " " + shlex.quote(json.dumps(cfg))
        if sudo:
            command = "sudo -k -S -p '' -- " + command
        stdin, stdout, stderr = client.exec_command(command, timeout=1800)
        if sudo:
            stdin.write(password + "\n")
            stdin.flush()
        stdin.channel.shutdown_write()
        result, error = None, ""
        for line in stdout:
            event = json.loads(line)
            if "step" in event:
                step(event["step"]["key"], event["step"]["text"])
            if "result" in event:
                result = event["result"]
            if "error" in event:
                error = event["error"]
        extra = stderr.read().decode("utf-8", "replace")
        status = stdout.channel.recv_exit_status()
        if status or not result:
            raise core.SignError(error or "SSH 部署失败，请确认 Python 3、Docker 及 sudo 权限：" + extra[-200:])
        port = result.pop("port")
        url_host = "[" + host + "]" if ":" in host else host
        return {"ok": True, "url": f"http://{url_host}:{port}", "model": "飞牛 fnOS", **result}
    except paramiko.BadHostKeyException:
        raise core.SignError("SSH 主机密钥已变化，已停止连接；请先核对飞牛，不能自动覆盖旧指纹") from None
    except paramiko.AuthenticationException:
        raise core.SignError("飞牛 SSH 账号或密码不对，或该账号未允许 SSH 登录") from None
    except (paramiko.SSHException, OSError) as e:
        raise core.SignError("连不上飞牛 SSH，请在飞牛启用 SSH 并检查端口：" + str(e)[:150]) from None
    finally:
        client.close()
