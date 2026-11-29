#!/bin/sh
# 在持久部署目录运行，下载本分支已构建的适配镜像，不编译 Rust。
set -eu
cd "$(dirname "$0")"
umask 077
release=${ONETAP_RELEASE_TAG:-v0.2.8-fnos.1}
printf '%s\n' "$release" | grep -Eq '^v[0-9]+\.[0-9]+\.[0-9]+-fnos\.[0-9]+$' || {
    echo '无效的飞牛发布标签。' >&2; exit 1;
}
case "$(uname -m)" in
    x86_64) arch=amd64 ;;
    aarch64|arm64) arch=arm64 ;;
    *) echo "不支持的 CPU 架构：$(uname -m)" >&2; exit 1 ;;
esac
docker info >/dev/null
if [ ! -f .env ]; then
    password=$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')
    [ "${#password}" -eq 32 ]
    (set -C; printf 'ONETAP_PASSWORD=%s\nONETAP_IMAGE=oneduo-nas:fnos\n' "$password" > .env)
fi
# 不接管已有部署：项目名、镜像和数据路径应由用户确认后再迁移。
grep -qx 'ONETAP_IMAGE=oneduo-nas:fnos' .env || {
    echo '已有 .env 未选择分支镜像；请先备份并按 NAS 文档迁移，不会修改原配置。' >&2; exit 1;
}
compose() { docker compose -p oneduo -f docker-compose.yml "$@"; }
compose config --images | grep -Fx 'oneduo-nas:fnos' >/dev/null
if [ "$(docker image inspect --format '{{index .Config.Labels "org.opencontainers.image.version"}}' oneduo-nas:fnos 2>/dev/null || true)" != "$release" ] || \
   [ "$(docker image inspect --format '{{.Os}}/{{.Architecture}}' oneduo-nas:fnos 2>/dev/null || true)" != "linux/$arch" ]; then
    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    base="https://github.com/herozmy/OneDuo/releases/download/$release"
    asset="oneduo-nas-fnos-$arch.tar.gz"
    curl -fL --retry 3 -o "$tmp/SHA256SUMS" "$base/SHA256SUMS"
    sha=$(awk -v name="$asset" '$2 == name {print $1}' "$tmp/SHA256SUMS")
    printf '%s\n' "$sha" | grep -Eq '^[0-9a-f]{64}$'
    curl -fL --retry 3 -o "$tmp/$asset" "$base/$asset"
    (cd "$tmp" && printf '%s  %s\n' "$sha" "$asset" | sha256sum -c -)
    docker load -i "$tmp/$asset"
fi
mkdir -p data
compose up -d
for attempt in $(seq 1 30); do
    if curl -fsS --max-time 2 http://127.0.0.1:8686/api/ping 2>/dev/null | grep -Eq '"oneduo"[[:space:]]*:[[:space:]]*true'; then
        echo "适配版已就绪（${release}）。打开 http://飞牛IP:8686，网页密码见 .env。"
        exit 0
    fi
    sleep 1
done
echo '网页未就绪，请检查 docker compose -p oneduo logs --tail 50。' >&2
exit 1
