# 一键签 NAS 版

> ⚠️ **群晖 DS923+（DSM 7.4，x86）与飞牛 fnOS（amd64）已实测**。飞牛已验证 Wi-Fi 安装 LiveContainer + SideStore 二合一版、后台重签覆盖安装及双实例连接手机；Windows / Mac 0.2.9 已新增飞牛 SSH 安装入口，0.2.8 旧版安装包仍只有群晖自动安装。arm64 镜像只在 ARM 容器里验证过签名和网页服务，没在 ARM 群晖实机测过。
> 其他 NAS 可参考手动安装；遇到问题可按文末「给 AI 助手」适配。

群晖 / 威联通 / 任何 x86_64 Linux + Docker。NAS 24 小时开着，免费 Apple ID 签的 App 每 7 天自动续签，电脑关机也不影响。

## 飞牛 fnOS

### 电脑版内置部署：先选飞牛 / 群晖

[Windows / Mac 0.2.9](https://github.com/herozmy/OneDuo/releases/tag/desktop-v0.2.9-fnos.1)已把飞牛部署写入电脑版，不再要求用户先运行 `.sh`。Windows 下载 x64 安装器，Mac Intel / Apple 芯片使用同一个通用包；0.2.8 旧包尚未包含此功能。Docker Hub amd64 镜像已更新到 `0.2.9-fnos.1-amd64`。已发布电脑版的自动安装入口仍固定拉取 `0.2.8-fnos.1`，安装后可按下文修改镜像引用升级；GHCR 双架构镜像仍为 `0.2.8-fnos.1`。

1. 先在飞牛启用 SSH，并确认 Docker、Docker Compose v2、Python 3 可用；SSH 账号使用 root 或有 sudo 权限的管理员。手机用 USB 连电脑并信任。
2. 打开电脑版「我的手机 → 装到 NAS」，明确选择「飞牛 fnOS」或「群晖 DSM」。
3. 选择「自动安装并迁移」。飞牛填写 IP、SSH 账号和密码；可展开部署选项修改 SSH 端口（默认 22）、部署目录（默认 `/vol1/1000/appdata/oneduo`，父目录须存在）、网页端口（默认 8686）及可选的官方二合一 IPA SHA-256。群晖填写 DSM 管理员信息，按需输入两步验证码。
4. 飞牛首次 SSH 连接要通过可信渠道核对主机指纹，确认后继续。已保存的主机密钥改变时会拒绝连接，不自动替换。
5. 程序自动拉取固定版本适配镜像、创建私有配置和数据目录、启动服务并迁移。新建配置保存在部署目录的 `.env` 和 `docker-compose.json`。网页密码由 NAS 生成，在电脑版完成页显示，请妥善保存。

飞牛 amd64 优先使用已发布的 Docker Hub 镜像，失败后尝试 GHCR；arm64 使用 GHCR 的对应架构。均不需要提供 Docker Hub 发布令牌。已运行的 `oneduo` 容器会先验证服务及密码，然后复用实际网页端口，仅进行迁移，不重建容器、修改密码或覆盖数据目录；已有非一键签容器、停机容器、同名项目、已有目录或端口冲突会停止部署。

如果已装好 NAS 服务，也可直接选择「仅迁移」，填已有管理地址和网页密码，不需要 SSH。部署成功但手机迁移未完成时，完成页仍保留管理地址和网页密码，并提示重新选择「仅迁移」。原来的手动脚本和在线镜像方式仍保留作为备用。

相关源码：`py/app/fnosinstall.py`（SSH 指纹校验与内置 Python 部署）、`py/app/nasinstall.py`（类型分流）、`py/app/webui.py`（部署后认证迁移）；不在聊天、进程参数或日志中传递 SSH 密码。

### 在线镜像（GHCR）

镜像仓库：[ghcr.io/herozmy/oneduo](https://github.com/herozmy/OneDuo/pkgs/container/oneduo)。同一标签同时支持 `linux/amd64` 和 `linux/arm64`，Docker 根据 NAS 的 CPU 自动选择。

```sh
docker pull ghcr.io/herozmy/oneduo:0.2.8-fnos.1
```

推荐用固定版本号；`ghcr.io/herozmy/oneduo:fnos` 是更新别名，会跟随最近一次推送。预发布版不推送 `latest`，避免误当作稳定版。

首次部署可下载本目录的 `docker-compose.yml`，在持久目录创建私有 `.env`：

```sh
umask 077
# 只用于首次创建；已有 .env 不会覆盖
(set -C; printf 'ONETAP_IMAGE=ghcr.io/herozmy/oneduo:0.2.8-fnos.1\nONETAP_PASSWORD=%s\n' "$(openssl rand -hex 16)" > .env)
mkdir -p data
docker compose -p oneduo -f docker-compose.yml pull
docker compose -p oneduo -f docker-compose.yml up -d
```

默认网页 `http://飞牛IP:8686`，密码见 `.env`。手机配对、登录、二合一摘要配置及双实例隔离仍按下文执行。第二套在 `.env.secondary` 设置同样的 `ONETAP_IMAGE`，使用自己的密码和 `docker-compose.secondary.yml`。**已有部署请先备份，只修改原服务的镜像引用，沿用项目名、端口和数据挂载；不需重新迁移账号或配对，也不要直接执行首次创建命令。**

镜像推送复用 Release 中已校验的离线镜像，不重新编译应用；每个架构验证 SHA-256、版本、源码提交和平台后推送，再合并双架构清单。后续发布流程会自动调用 [容器发布流水线](https://github.com/herozmy/OneDuo/actions/workflows/publish-containers.yml)。

### Docker Hub 同步（需配置发布凭据）

**当前已本地编译并推送 amd64 镜像**：`herozmy/oneduo:0.2.9-fnos.1-amd64` 和 `herozmy/oneduo:fnos-amd64`。飞牛 amd64 可直接拉取，不需要发布令牌；arm64 使用 GHCR。下面的 Actions 同步是可选维护流程，不是用户安装的前置步骤。

升级已有飞牛 amd64 部署时，只修改原 `.env`（第二套为 `.env.secondary`）中的 `ONETAP_IMAGE=herozmy/oneduo:0.2.9-fnos.1-amd64`，保留密码、IPA 摘要、数据目录、端口和原 Compose 项目名，再使用原项目的 Compose 命令执行 `pull` 和 `up -d`。无需重新迁移账号或手机配对。发布镜像不会自动升级正在运行的容器。

**后续本地发布（维护者）**：飞牛 root 用户的 Docker Hub 登录状态保存在 `/root/.docker/config.json`（目录权限 700、文件权限 600）。下次本地发布继续使用 `docker --config /root/.docker push herozmy/oneduo:<标签>`，复用已有登录；发布结束保留配置、镜像和构建缓存，不执行 `docker logout`。凭据只保存在飞牛，不随源码或镜像发布。登录失效时再在飞牛终端执行 `docker --config /root/.docker login -u herozmy`。

Docker Hub 与 GHCR 的登录凭据不通用。仓库提供 [Docker Hub 同步流水线](https://github.com/herozmy/OneDuo/actions/workflows/publish-dockerhub.yml)，配置成功并执行推送后，镜像地址为 `<DockerHub用户名>/oneduo:0.2.8-fnos.1` 和 `:fnos`，同一标签包含 amd64 / arm64。**有工作流不等于镜像已在 Docker Hub 发布；以同步运行结果和实际仓库为准。**

在 GitHub 仓库的 **Settings → Secrets and variables → Actions** 中设置：

- **Variables**：`DOCKERHUB_USERNAME`，Docker Hub 登录用户名。
- **Secrets**：`DOCKERHUB_TOKEN`，Docker Hub 的 Read & Write 访问令牌；不要发到聊天、提交到源码或填到工作流普通输入框。
- 可选 **Variables**：`DOCKERHUB_REPOSITORY`，目标仓库，如 `组织名/oneduo`；不填则使用 `<用户名>/oneduo`。令牌须对该仓库有推送权限。

在 Docker Hub 创建对应的 `oneduo` 仓库；需要免登录拉取时设为 Public。随后在 Actions 手动运行同步工作流，版本填 `v0.2.8-fnos.1`。流程会固定 GHCR 源清单摘要，完整复制两个架构，不重新编译；推送后验证两个目标标签与源镜像的摘要一致。配置好用户名变量后，后续 GHCR 发布成功会自动调用同步；失败不会影响已发布的 GHCR 镜像或 NAS 上正在运行的服务。

同步成功后，可将部署文件的 `ONETAP_IMAGE` 改为该 Docker Hub 镜像地址，其余密码、数据挂载和手机配对配置保持不变。预发布版不自动推送 `latest`。

### 预编译离线适配版

在 [本仓库 Releases](https://github.com/herozmy/OneDuo/releases) 下载 `oneduo-fnos-deploy.zip`，解压到持久目录，运行：

```sh
sudo sh install-fnos-release.sh
sudo cat .env
```

脚本默认使用 `v0.2.8-fnos.1`（可通过 `ONETAP_RELEASE_TAG` 指定后续发布），按架构下载 `oneduo-nas-fnos-{amd64,arm64}.tar.gz`，使用同一 Release 的 `SHA256SUMS` 核对后导入 `oneduo-nas:fnos`，生成网页密码并在 8686 端口启动。只有所有构建通过后 Release 才存在；可在 [Actions](https://github.com/herozmy/OneDuo/actions/workflows/release-fnos.yml) 查看状态。也可手动 `docker load -i` 后在 `.env` 设置 `ONETAP_IMAGE=oneduo-nas:fnos`。

二合一版仍需在 `.env` 配置官方 IPA 的 `ONETAP_LIVECONTAINER_SHA256`，再 `docker compose -p oneduo -f docker-compose.yml up -d`。第二套在 `.env.secondary` 中也设置 `ONETAP_IMAGE=oneduo-nas:fnos`，其余步骤同下文。已有运行实例应先备份、保留原项目名、端口和挂载路径；脚本不会自动接管原镜像配置。

### 上游基础镜像（源码构建的前置步骤）

1. 在飞牛安装并启动 Docker。把本目录的 `install-fnos.sh` 和 `docker-compose.yml` 放在同一个持久目录，例如在自己的存储空间建一个 `docker/oneduo` 文件夹。
2. SSH 登录飞牛，进入该目录，运行 `sudo sh install-fnos.sh`。脚本按处理器选择 amd64 或 arm64，首次下载约 57 MB 并校验 SHA-256，使用 host 网络和端口 8686 启动。再次运行会沿用本目录的密码和数据。
3. 用 `sudo cat .env` 查看一键签访问密码，在可信家庭局域网打开 `http://飞牛IP:8686` 登录。迁移会通过该地址传输配对记录和签名资料，请勿将此 HTTP 端口映射到公网。
4. iPhone 用 USB 连电脑、解锁并点「信任」，同时接入与飞牛同一局域网的 Wi-Fi。用本仓库的电脑版打开「我的手机 → 装到 NAS」，选已安装的飞牛，核对地址，填**一键签网页访问密码**，点「开始搬」。若没有发现设备，选「手动连接已安装的一键签」并填飞牛 IP。
5. 如果使用上游已发布的电脑版，界面可能没有网页密码输入框。也可以在已配对的 Mac 上，从本仓库根目录运行以下命令完成同一迁移，密码在终端中隐藏输入。

   ```sh
   PYTHONPATH=py python3 -c 'from app.nasmove import move; from getpass import getpass; print(move(input("飞牛内网 IP：").strip(), getpass("一键签访问密码：")))'
   ```

6. 在飞牛网页确认能看到手机。在「设置 → 签名方式 → 导入证书」选择自己的 `.p12`、证书密码和覆盖该手机的 `.mobileprovision`，然后到「装 App」选择 IPA 安装。使用免费 Apple ID 的用户无需导入外部证书：选择「免费 Apple ID」，点「一键安装」时登录并完成双重认证，也可迁移桌面登录状态。装好后在「我的手机」开启自动续签。

备份时一起保存本目录的 `data/` 与 `.env`。首次安装需要 Docker Compose v2、可用的 8686 端口及访问上游镜像下载站的网络。

### 用飞牛续签 LiveContainer + SideStore 二合一版

此仓库修改后的 `plumesign` 识别二合一 IPA，并复用专用签名配置。**上面的安装脚本下载的是上游 0.2.5 基础镜像，不包含此源码适配**。首次按上面的步骤导入基础镜像后，在仓库根目录使用本仓库编译的、与 NAS 架构相同的 Linux 静态 `plumesign` 构建适配镜像：

```sh
# 编译方法见下文；将编译产物放到 nas/bin/plumesign
# Docker daemon 中应已存在 oneduo-nas:0.2.5 基础镜像
# 请保持仓库内无个人账号、证书、缓存等数据，只复制源码
# （也可用下文 nas/build.sh 从源码构建完整镜像）
docker build --pull=false -f nas/Dockerfile.livecontainer -t oneduo-nas:0.2.5-livecontainer .
```

在 `nas/.env` 中保留安装脚本生成的 `ONETAP_PASSWORD`，另加 `ONETAP_LIVECONTAINER_SHA256=<官方二合一 IPA 的完整 SHA-256>`。从 [LiveContainer 官方发布记录](https://github.com/LiveContainer/LiveContainer/releases) 核对对应文件摘要；不要仅凭不明来源文件自己算出的摘要信任它。然后在 `nas` 目录切换镜像（已有安装应保持原 Compose 项目名和数据挂载路径）：

```sh
docker compose -p oneduo -f docker-compose.yml -f docker-compose.livecontainer.yml config --quiet
docker compose -p oneduo -f docker-compose.yml -f docker-compose.livecontainer.yml up -d
```

签名流程会先校验原始 IPA 摘要。摘要缺失或不符会拒绝二合一签名；升级 IPA 时要重新核对并更新摘要。二合一签名会将当前签名证书及私钥写入内置 SideStore，因此只应信任核对过的官方 IPA。此流程遇到证书数量上限会失败退出，不会自动撤销已有证书。

先备份现有 LiveContainer 数据，在 OneDuo 选择「免费 Apple ID」，添加原始官方二合一 IPA 并安装。覆盖原安装需沿用原开发团队和包标识，否则可能成为另一个 App。首次打开后可尝试从内置 SideStore 导入证书；若找不到证书，需导出与当前签名身份匹配的 `.p12`，从 LiveContainer 设置直接导入，再运行 JIT-Less Mode Diagnose。**NAS 侧安装和续签已验证；内层 App 启动与免 JIT 诊断需在手机上另行确认。**

在飞牛网页「我的手机」启用总开关和 LiveContainer 条目的「自动」。后续使用 NAS 保存的同一份 IPA，在剩余不足两天且手机可连接时尝试续签；Apple ID 会话过期后仍需手动重新登录。免费签名每台设备同时最多 3 个 App，换 Apple ID 或增加容器不增加名额。

### 第二套 OneDuo：独立 Apple ID

保留第一套不动，第二套使用独立容器、数据目录和网页端口 `18687`。`netmuxd` 的独立 TCP 端口为 `27016`（仅监听回环地址），Unix socket 在各容器内部隔离。第二套关闭重复心跳，第一套继续维护手机心跳。两套都须保持运行，且不要同时向同一台手机安装或续签。

在 `nas` 目录运行（使用上面构建的适配镜像；`18687` 和 `27016` 须未被占用）：

```sh
umask 077
# 首次创建；已有文件不覆盖。此密码不同于第一套及 Apple ID 密码
(set -C; printf 'ONETAP_PASSWORD_SECONDARY=%s\n' "$(openssl rand -hex 16)" > .env.secondary)
mkdir -p data-secondary/lockdown
# 只复制手机配对记录，不复制 app/、config/，避免带入旧账号和续签任务
cp data/lockdown/*.plist data-secondary/lockdown/
docker compose --env-file .env.secondary -p oneduo-secondary -f docker-compose.secondary.yml config --quiet
docker compose --env-file .env.secondary -p oneduo-secondary -f docker-compose.secondary.yml up -d
```

若第二套也签二合一版，在 `.env.secondary` 加入核对过的 `ONETAP_LIVECONTAINER_SHA256` 后重新 `up -d`。用 `http://飞牛IP:18687` 和 `.env.secondary` 的网页密码访问，首次安装时输入新 Apple ID。第一套继续使用原地址、原账号。当前自动续签记录不绑定各自 Apple ID，各实例只管理自己账号签的 App；不要让两套同时维护同一安装。不要为第二套执行完整的「搬到 NAS」，否则会连旧账号和安装记录一起迁入。

备份第二套时保存 `data-secondary/`、`.env.secondary` 和对应 Compose/启动脚本。私钥、`.p12`、配对资料、Apple ID 登录令牌、网页密码均不得提交仓库或映射到公网。

## 用户怎么装

**群晖（全自动）**：手机用数据线连电脑、解锁 → 电脑版一键签 →「我的手机」→「**装到 NAS**」→ 自动找到 NAS → 填 NAS 管理员账号密码 → 开始安装。
电脑会从 dl.oneduo.app 下载 NAS 版（约 57 MB，自动选 x86 / ARM）、传给 NAS、在 Container Manager 里建 `oneduo` 项目并启动，再把手机和 Apple ID 搬过去。约 1–2 分钟，NAS 不用连 Docker Hub。
装好后浏览器打开 `http://NAS地址:8686`。再点一次「装到 NAS」= 升级到最新版，数据保留。

**其他 NAS（手动）**：Docker / Compose 里新建项目，粘贴 `docker-compose.yml`（镜像先 `docker load -i oneduo-nas-<版本>-<arch>.tar.gz`），
然后电脑版点「装到 NAS」→ 选这台 NAS（显示「已经装了一键签 NAS 版」）→ 开始搬。

## 原理

- `netmuxd`（LGPL-2.1，见 `bin/netmuxd-LICENSE.txt`）在家里 Wi‑Fi 里通过 Bonjour 找手机，代替 Mac / Windows 的 usbmuxd。
- 「搬到 NAS」把电脑上的手机配对记录（和访达 / iTunes 是同一份）+ Apple ID 登录令牌（不含密码）+ 安装记录打包传给 NAS，NAS 不需要插数据线。
- 网页和桌面版是同一份 `index.html`，`server-shim.js` 把 pywebview 接口换成 HTTP + SSE。

## 开发者：构建镜像

```sh
# Linux 版 plumesign（静态，musl）
docker run --rm --platform linux/amd64 -v "$PWD:/src" rust:1-alpine sh -c \
  'apk add musl-dev openssl-dev openssl-libs-static pkgconfig perl make cmake g++ git && cd /src && \
   OPENSSL_STATIC=1 CARGO_TARGET_DIR=/src/target-linux-x86_64 cargo build --release --locked -p plumesign'
mkdir -p nas/bin/amd64
cp target-linux-x86_64/release/plumesign nas/bin/amd64/plumesign
# 仅构建 Dockerfile.livecontainer 时，另复制到 nas/bin/plumesign
cp nas/bin/amd64/plumesign nas/bin/plumesign
# netmuxd：github.com/jkcoxson/netmuxd 同样在 rust:1-alpine 里 cargo build --release，产物放 nas/bin/netmuxd
# 放到 nas/bin/amd64/、nas/bin/arm64/（arm64 在 Apple 芯片 Mac 上用 --platform linux/arm64 原生编）
./nas/build.sh        # → dist/nas/oneduo-nas-<版本>-{amd64,arm64}.tar.gz
```

## 回归检查

```sh
python3 nas/test_fnos.py  # 模拟安装成功、重复运行、架构/镜像不匹配、坏摘要、网页未就绪及发现 NAS
python3 nas/test_nas_install.py  # 内置部署、主机密钥、目录保护、迁移认证和失败恢复
# 在已构建适配镜像的 Docker 主机检查 IPA 信任校验；不挂载账号，不连接手机、不访问网络
python3 nas/check_livecontainer.py /path/to/official.ipa <从官方核对的SHA-256>
```

`check_livecontainer.py` 需要 Python 3.11+、Docker 和官方原始二合一 IPA；验证摘要缺失/错误时拒绝，正确时通过文件校验后停在「未登录账号」。手机首装和后台续签仍需单独在已备份的真机上验证。

## 环境变量

- `ONETAP_PORT` 端口（默认 8686）
- `ONETAP_PASSWORD` 网页访问密码，飞牛安装脚本自动生成。即使有密码，也不要将 HTTP 服务映射到公网。
- `ONETAP_LIVECONTAINER_SHA256` 信任的官方二合一 IPA 摘要；仅适配版签名程序使用，默认不信任任何二合一 IPA。

## 给 AI 助手：适配其他 NAS

目标：在用户的 NAS 上跑起 `oneduo-nas` 容器（host 网络、`/data` 持久化），8686 端口能打开，然后用电脑版「装到 NAS」搬手机。

- 容器本身是通用的：`nas/Dockerfile` + `nas/entrypoint.sh`。架构：`amd64` / `arm64`，二进制都是静态链接（musl）。
- 要点：**必须 host 网络**（netmuxd 靠 mDNS `_apple-mobdev2._tcp` 在局域网找手机）；`/data` 挂到持久目录且**目录要事先存在**（群晖不会自动建）。
- 全自动安装按类型分流：`py/app/fnosinstall.py` 提供飞牛 SSH 指纹校验和内置部署；`py/app/nasinstall.py` 保留 `Synology` 类（DSM webapi：`SYNO.API.Auth` 登录 → `SYNO.FileStation.Upload` 上传 → `SYNO.Docker.Image import` → `SYNO.Docker.Project create/update + build_stream`；Docker 系接口的参数要 JSON 编码）。
  适配新 NAS = 照着写一个同样接口的类（例如走 SSH：`docker load` + `docker compose up -d`），在 `install()` 里按 `nasfind.py` 识别到的品牌选用。
- 局域网发现在 `py/app/nasfind.py`（端口探测 + 各家 API 特征），新品牌在 `_probe()` 里加。
- 改完：`./nas/build.sh` 打镜像，桌面版 `cd py && python3 main.py` 测「装到 NAS」，NAS 上打开 `http://NAS:8686` 验证手机能被找到、能装 App。
