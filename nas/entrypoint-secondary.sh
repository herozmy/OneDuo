#!/bin/sh
# 第二个 netmuxd 使用独立 TCP 端口；关闭重复心跳，保留第一套对手机的心跳维护。
set -e
mkdir -p /data/app /data/lockdown /data/config /run/oneduo
(
  while true; do
    rm -f /run/oneduo/usbmuxd
    RUST_LOG=${NETMUXD_LOG:-warn} /opt/oneduo/bin/netmuxd --disable-usb \
      --disable-heartbeat --host 127.0.0.1 --port 27016 \
      --plist-storage /data/lockdown --socket-path /run/oneduo/usbmuxd || true
    echo "netmuxd 退出了，3 秒后重启" >&2
    sleep 3
  done
) &
cd /opt/oneduo
exec python3 -c "import sys; sys.path.insert(0, '/opt/oneduo'); from app import server; server.main()"
