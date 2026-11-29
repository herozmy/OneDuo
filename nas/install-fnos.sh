#!/bin/sh
# 在飞牛的持久目录里运行，与 docker-compose.yml 放在一起。
set -eu
cd "$(dirname "$0")"
umask 077
version=0.2.5
case "$(uname -m)" in
    x86_64) arch=amd64; sha=3c9e38b82f43818b887064873fb1b0c4e67c0c97fcebcdbc9de52f28d6b3217d ;;
    aarch64|arm64) arch=arm64; sha=54eef63a9b9480366c651fb3b4852938bce8fb4a20444784f3ee2541bdf0ed5a ;;
    *) echo "不支持的 CPU 架构：$(uname -m)" >&2; exit 1 ;;
esac
compose() { docker compose -p oneduo -f docker-compose.yml "$@"; }
docker info >/dev/null
compose config --images | grep -Fx "oneduo-nas:$version" >/dev/null || {
    echo "请使用与安装脚本配套的 docker-compose.yml 和 Docker Compose v2。" >&2
    exit 1
}
if [ ! -f .env ]; then
    password=$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')
    [ "${#password}" -eq 32 ]
    (set -C; echo "ONETAP_PASSWORD=$password" > .env)
fi
mkdir -p data
if [ "$(docker image inspect --format '{{.Os}}/{{.Architecture}}' "oneduo-nas:$version" 2>/dev/null || true)" != "linux/$arch" ]; then
    tmp=$(mktemp)
    trap 'rm -f "$tmp"' EXIT
    curl -fL --retry 3 -o "$tmp" "https://dl.oneduo.app/oneduo/nas/v$version/oneduo-nas-$version-$arch.tar.gz"
    echo "$sha  $tmp" | sha256sum -c -
    docker load -i "$tmp"
fi
compose up -d
for attempt in $(seq 1 30); do
    if curl -fsS --max-time 2 http://127.0.0.1:8686/api/ping 2>/dev/null | grep -Eq '"oneduo"[[:space:]]*:[[:space:]]*true'; then
        echo "一键签已就绪。打开 http://飞牛IP:8686，访问密码见本目录的 .env。"
        exit 0
    fi
    sleep 1
done
echo "网页未就绪，请查看 docker compose -p oneduo logs --tail 50。" >&2
exit 1
