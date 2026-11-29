## 飞牛适配预发布

包含本分支的密码保护迁移、LiveContainer + SideStore 二合一签名及双实例部署配置；不是上游官网版本。

### 下载

- Windows x64：`OneDuo-fnos-windows-x64-setup.exe`。未做商业代码签名，可能提示 SmartScreen。
- Apple 芯片 Mac：`OneDuo-fnos-macos-arm64.zip`。
- Intel Mac：`OneDuo-fnos-macos-x64.zip`。
- Docker amd64 / arm64：`oneduo-nas-fnos-<架构>.tar.gz`，`docker load -i` 导入，镜像名为 `oneduo-nas:fnos`。
- 飞牛部署文件：`oneduo-fnos-deploy.zip`。
- `SHA256SUMS`：核对各下载文件。

Mac 版只有 ad-hoc 签名，未经过 Apple 公证，不能套用上游“已公证”的说明。请核对来源、校验值与系统安全提示后再决定是否运行；不需要关闭系统安全保护。

### Docker 在线拉取

本仓库容器发布流程完成后，可从 `ghcr.io/herozmy/oneduo:<版本号去掉 v>` 拉取对应版本；`ghcr.io/herozmy/oneduo:fnos` 跟随最近推送的飞牛版。同一标签支持 amd64 / arm64。首次发布后需确认 GitHub Package 的可见性和访问权限，在线推送状态见容器发布流水线；离线镜像不受影响。

### 飞牛安装

将部署 ZIP 解压到持久目录，在目录内运行 `sudo sh install-fnos-release.sh`。脚本下载适配镜像并核对校验值，生成网页密码，使用默认端口 8686。已部署用户请先备份，保留原 Compose 项目名、端口和数据挂载，不要直接新建同名实例覆盖。

二合一版需自行从官方取得 IPA，并配置 `ONETAP_LIVECONTAINER_SHA256`。双实例按仓库 NAS 文档操作；容器和账号增加不增加免费侧载名额。

分支版本不使用上游安装器自动更新，避免被上游包覆盖。后续更新请从本仓库 Releases 手动下载。Mac / Windows 真机 UI、手机配对和免 JIT 运行仍需在各自设备上确认；CI 只验证构建及组件冒烟测试。
