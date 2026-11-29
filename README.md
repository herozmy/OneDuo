<p align="center"><img src="py/packaging/icon-fullbleed-1024.png" width="128" alt="一键签"></p>

<h1 align="center">一键签</h1>

<p align="center">用自己的 Apple ID 免费签名，或导入证书签名，把 App 一键装到 iPhone / iPad。<br>支持添加软件源，到期前自动续签，有新版自动更新，同一个 Wi‑Fi 下不用插线。</p>

<p align="center">
  <a href="https://oneduo.app/#download"><b>官网下载（Windows / Mac）</b></a> ·
  <a href="https://oneduo.app"><b>oneduo.app</b></a>
</p>

> ⭐ **点个 Star，再关注 [@81199000](https://github.com/81199000)，避免走失。** 官网 **[oneduo.app](https://oneduo.app)** 是长期固定入口，以后仓库再搬家也能从官网找到。

> **本仓库为飞牛 fnOS 适配分支**，保留上游 Windows / Mac 使用教程。飞牛已验证 Wi-Fi 安装、LiveContainer 二合一版后台续签及双实例连接手机；从[飞牛 fnOS 使用方法](#飞牛-fnos-使用方法)开始。官网发布的安装包及基础镜像不包含本分支新增适配。

## 飞牛适配版下载

本分支的 Windows 安装包、Mac（Intel / Apple 芯片）ZIP、Docker（amd64 / arm64）离线镜像及部署文件统一发布在 **[本仓库 Releases](https://github.com/herozmy/OneDuo/releases)**。上方官网链接指向上游版本，不代表已包含飞牛适配。

**电脑版 0.2.9**：[Windows / Mac 下载](https://github.com/herozmy/OneDuo/releases/tag/desktop-v0.2.9-fnos.1)新增飞牛 / 群晖选择和内置飞牛部署，无需手动执行脚本。Mac 通用包在本地编译，Windows x64 安装包通过单独的 Actions 构建并验证启动。Docker Hub amd64 已更新到 `0.2.9-fnos.1-amd64`；GHCR 双架构镜像仍为 `0.2.8-fnos.1`。下载后用同一 Release 的 `SHA256SUMS` 核对文件。

- **Windows x64（0.2.9）**：`OneDuo-0.2.9-fnos.1-windows-x64-setup.exe`，未做商业代码签名。
- **Apple 芯片 Mac / Intel Mac（0.2.9）**：下载 `OneDuo-0.2.9-fnos.1-macos-universal.zip`，一个包支持两种芯片；只有 ad-hoc 签名，**未经过 Apple 公证**，上游教程中“已公证”的说明不适用于此 ZIP。
- **Docker 在线镜像**：`ghcr.io/herozmy/oneduo:0.2.8-fnos.1`，同时支持 `linux/amd64` / `linux/arm64`；`fnos` 标签跟随最近推送的飞牛版。
- **Docker 离线安装**：下载 `oneduo-nas-fnos-amd64.tar.gz` / `oneduo-nas-fnos-arm64.tar.gz`；或解压 `oneduo-fnos-deploy.zip` 到持久目录，运行 `sudo sh install-fnos-release.sh`。

在线拉取（Docker 会自动选择 CPU 架构）：

```sh
docker pull ghcr.io/herozmy/oneduo:0.2.8-fnos.1
```

使用仓库的 Compose 时，在对应 `.env` 或 `.env.secondary` 将 `ONETAP_IMAGE` 设置为上述完整镜像地址，再执行对应项目的 `docker compose pull` 和 `up -d`。密码、二合一 IPA 摘要和数据挂载仍按 [NAS 文档](nas/README.md) 配置；已有部署先备份并保留原项目名、端口和数据路径，不能直接用默认配置替换。

**Docker Hub（本地编译推送）**：飞牛 amd64 可直接使用 `herozmy/oneduo:0.2.9-fnos.1-amd64` 或 `herozmy/oneduo:fnos-amd64`；arm64 使用上面的 GHCR 镜像。拉取公开镜像不需要发布令牌。可选的 [Actions 同步及发布凭据设置](nas/README.md#docker-hub-同步需配置发布凭据)仅供维护者使用。

为避免飞牛适配被上游包覆盖，本分支关闭了上游安装器的自身更新提示和自动更新；软件源与已安装 App 的更新不受影响。更新本分支请从本仓库 Releases 手动下载。

## 同系列项目

- **[DouDuo](https://github.com/81199000/DouDuo)**：第三方抖音客户端，原生 SwiftUI，适配折叠屏内屏 / iPad，推荐、评论、私信、直播都能用。
- **[GuoDuo](https://github.com/81199000/GuoDuo)**：红果短剧第三方客户端，原生播放，适配折叠屏 / iPad，和 GuoDuo TV 联动。
- **[GuoDuo TV](https://github.com/81199000/GuoDuo-TV)**：GuoDuo 的安卓电视 / 投影仪版：遥控器刷剧，手机扫码当遥控器，和手机版互相接着看。
- **[一键签 OneDuo](https://github.com/81199000/OneDuo)**（本项目）：Windows / Mac 装机工具，用自己的 Apple ID 免费把上面这些 App 签名装到手机，到期自动续签、有新版自动更新。
- 官网 **[oneduo.app](https://oneduo.app)**：所有项目的统一下载入口。

![一键签主界面](docs/tutorial/01-home.png)

---

## 使用教程

### 1. 下载安装

到官网 **[oneduo.app](https://oneduo.app/#download)** 下载对应系统的安装包（下载慢可以用 [Gitee 备用下载](https://gitee.com/remon8/oneduo/releases)）。

**Windows 10 / 11（64 位）**：

1. 下载 `OneDuo-x.y.z-windows-x64-setup.exe`，双击运行。
2. 弹出蓝色的「**Windows 已保护你的电脑**」：点左边的 **更多信息**，再点出现的 **仍要运行**。
   > 一键签没有购买微软代码签名证书，所以 Windows 会提示一次，不是病毒。只有第一次安装会出现。
3. 弹出「你要允许此应用对你的设备进行更改吗？」：点 **是**。
4. 按安装向导点 **下一步** 到完成。建议保留「开机自动启动」，自动续签要靠它。

安装时会自动装好苹果手机驱动和 Bonjour（Wi‑Fi 找手机用），不需要另装 iTunes。

> 如果浏览器提示「不常下载」并拦住了下载：Edge 点下载列表里的 **⋯ → 保留 → 仍然保留**；Chrome 点 **保留**。
>
> 如果杀毒软件（360、火绒等）拦截，选 **允许** 或把它加入信任，再重新运行安装包。

**Mac（Apple 芯片和 Intel 都支持，macOS 11 及以上）**：下载 `OneDuo-x.y.z-macos-universal.zip`，解压后把「一键签」拖进「应用程序」，双击打开。已通过苹果公证，不会被系统拦截。

### 2. 连接手机

用数据线把 iPhone / iPad 连到电脑，解锁手机。弹出「要信任此电脑吗？」点 **信任**，输入锁屏密码。

连上后，窗口底部会显示手机名字。

### 3. 选 App，点一键安装

左边选要装的 App，右边点 **一键安装**。

![选择 App](docs/tutorial/02-app-selected.png)

### 4. 登录 Apple ID

第一次安装要登录 Apple ID，之后会记住，不用每次输入。

![登录 Apple ID](docs/tutorial/03-login.png)

- 账号密码只发给苹果官方，不经过我们，也不保存密码。
- **建议用 Apple ID 小号**：免费签名会在账号里生成开发证书，用小号不影响主号的 iCloud 和购买记录。

### 5. 输入验证码

开了双重认证的账号会要验证码。苹果会推送到**登录着这个 Apple ID 的 iPhone / iPad / Mac**，在那台设备上点「允许」后会显示 6 位数字。

![输入验证码](docs/tutorial/04-2fa.png)

- 没弹出来：点 **重新发送到设备**。
- 小号没有登录在任何设备上：点 **改用短信发到尾号 xx**。

### 6. 等它装完

下载、签名、安装都是自动的，一般十几秒到一分钟。装的时候保持手机解锁，别拔线。

![安装中](docs/tutorial/05-installing.png)

### 7. 在手机上信任

装完后第一次打开 App 前，在手机上：

1. **设置 → 通用 → VPN 与设备管理**，点你的 Apple ID，点 **信任**。
2. 如果提示需要开发者模式：**设置 → 隐私与安全性 → 开发者模式**，打开后按提示重启。

![安装完成](docs/tutorial/06-done.png)

### 8. 自动续签、自动更新

免费 Apple ID 签的 App 只能用 **7 天**。一键签会记住你装过什么，在「我的手机」里显示每个 App 还剩几天。

![我的手机](docs/tutorial/07-my-phones.png)

- **到期前 2 天自动重新签名**，App 里的数据不会丢。
- **有新版本自动装上**，也可以点「检查更新」马上查。
- **不用插线**：用数据线装过一次后，一键签会自动打开手机的「通过 Wi‑Fi 连接」。之后手机和电脑在同一个 Wi‑Fi 下就能续签。
- **开机自动启动**（安装时默认勾选）：电脑开着它就在后台挂着，续签不会漏。

### 9. 装自己的 IPA

不在列表里的 App，可以点左下角 **＋ 添加自己的 IPA**，或者直接把 `.ipa` 文件拖进窗口，然后同样点一键安装。

![拖入 IPA](docs/tutorial/08-drop-ipa.png)

---

### 10. 添加软件源

和全能签的「软件源」用法一样。打开 **软件源与证书**，把源地址粘进去点 **添加**，源里的 App 就会出现在「装 App」列表里（按源分组，可以搜索），点一键安装自动下载、签名、装上。

![软件源](docs/tutorial/09-sources.png)

![添加软件源](docs/tutorial/10-add-source.png)

- 支持全能签 / ESign / AltStore / SideStore 的软件源格式。
- 「一键签官方源」（DouDuo）是默认源，固定在第一位，不能删除。
- 装过的 App 有新版本，会和官方 App 一样在后台自动更新。
- 需要解锁码的 App、网盘链接的 App 会显示「不支持」，不能直接装。

### 11. 用证书签名（全能签模式）

有证书的话（证书提供方给的 **.p12 证书 + 密码 + .mobileprovision 描述文件**），可以不用 Apple ID：

1. **软件源与证书 → 签名方式 → ＋ 导入证书**，选 .p12、填密码、选描述文件，点 **导入**。

   ![导入证书](docs/tutorial/11-import-cert.png)

2. 一键签会检查证书和描述文件是否配套、有没有过期，导入后自动切到这张证书。可以随时在免费 Apple ID 和证书之间切换。

   ![选择签名方式](docs/tutorial/12-cert-selected.png)

3. 之后点一键安装就用证书签名（不用登录 Apple ID）。证书签的 App 跟着证书到期（一般一年），没有 7 天和同时 3 个的限制；有新版本照样自动更新。

   ![用证书安装](docs/tutorial/13-install-with-cert.png)

注意：

- 描述文件里要有你的手机。页面底部会显示当前手机的 UDID，发给证书提供方加进去。
- 描述文件绑定的是 **通配符（*）** 才能保持 App 原包名；只绑定了某一个 App 的，装任何 App 都会像全能签一样改用那个包名，**后装的会覆盖手机上同包名的 App**。
- 证书被苹果吊销（掉签）后 App 会打不开，这是证书本身的问题，换一张证书重装即可。证书和密码只保存在你自己的电脑上。

### 12. 装到 NAS（电脑关机也能自动续签）

家里有 NAS 的话，可以把一键签装到 NAS 上。NAS 24 小时开着，手机回家连上 Wi‑Fi 就自动续签、自动更新，电脑可以关机。

#### 群晖：电脑版自动安装

1. 手机用数据线连电脑、解锁。打开一键签 →「我的手机」→ 最下面 **装到 NAS**。

   ![装到 NAS](docs/tutorial/14-nas-entry.png)

2. 一键签会自动找到家里的群晖（找不到就手动填 NAS 的 IP）。填 **NAS 的管理员账号和密码**，点 **开始安装**。开了两步验证的会再让你输验证码。

   ![填 NAS 账号](docs/tutorial/15-nas-login.png)

3. 等 1–2 分钟。一键签会自动：下载 NAS 版（约 57 MB，自动选 x86 / ARM）→ 传给 NAS → 在 Container Manager 里建 `oneduo` 项目并启动 → 把手机配对、Apple ID 登录、已装的 App 记录一起搬过去。NAS 不需要连 Docker Hub。

   ![自动安装中](docs/tutorial/16-nas-installing.png)

4. 装好后会自动打开 `http://NAS地址:8686`。以后在电脑或手机的浏览器里打开这个地址，装 App、看续签都在这里，界面和电脑版一样。

说明：

- **NAS 管理员账号密码只用来这一次自动安装**，不保存。网页使用 `ONETAP_PASSWORD` 设置访问密码；仅在可信局域网使用，不要将 HTTP 服务映射到公网。
- 再点一次「装到 NAS」→「升级 / 重装」就是升级到最新版，数据保留。
- 需要 NAS 支持 Container Manager（Docker）。入门款（如部分 j / play 系列）不支持就装不了，继续用电脑版即可。
- 第一次必须用数据线连电脑：苹果要求手机先「信任」一台设备，这一步绕不开。之后就不用线了。

> **已实测群晖（DS923+，DSM 7.4）和飞牛 fnOS（amd64）。** 当前源码的电脑版已新增飞牛 SSH 自动安装；旧版安装包仍只支持群晖自动安装。飞牛也可使用下面的 Docker 部署步骤。其他 NAS 可参考手动安装。
>
> 其他 NAS 可以手动装：下载 [`dl.oneduo.app/oneduo/nas/`](https://dl.oneduo.app/oneduo/nas/latest.json) 里对应架构的镜像，`docker load -i oneduo-nas-<版本>-<amd64|arm64>.tar.gz`，再用 [`nas/docker-compose.yml`](nas/docker-compose.yml) 启动（必须 `network_mode: host`），然后在电脑版点「装到 NAS」选这台 NAS 搬手机。
>
> **装不了？** 一键签是开源的。
> - 到 **抖音搜「一键签」** 给我们留言反馈：NAS 品牌型号、系统版本、卡在哪一步、报错截图。
> - 也可以让 AI 编程助手（Claude Code、Codex、Cursor 等）读本仓库的 [`nas/README.md`](nas/README.md) 和 [`py/app/nasinstall.py`](py/app/nasinstall.py)，按你的 NAS 改好后自己编译安装。改通了欢迎提 PR，让更多人能用。

### 飞牛 fnOS 使用方法

**前提**：飞牛已安装并启动 Docker，支持 Docker Compose v2；通过 SSH 操作，手机与飞牛在同一局域网。amd64 已实测，arm64 飞牛真机未验证。

#### 电脑版内置部署（0.2.9 起）

> 使用 [Windows / Mac 0.2.9](https://github.com/herozmy/OneDuo/releases/tag/desktop-v0.2.9-fnos.1)或当前源码；`v0.2.8-fnos.1` 的旧安装包没有本次新增入口。

在电脑版打开 **「我的手机 → 装到 NAS」**，先选择 **「飞牛 fnOS」或「群晖 DSM」**，再选择：

- **自动安装并迁移**：飞牛填写 IP、SSH 账号和密码；展开「飞牛部署选项」可设置 SSH 端口、持久目录、网页端口和可选的二合一 IPA 摘要。开启 SSH 并准备好 root / sudo 管理员后，程序内置完成镜像拉取、配置创建、启动与迁移，**用户不需要手动执行 sh**。群晖仍走管理员登录及 Container Manager 流程，保留两步验证码支持。
- **仅迁移到已安装的一键签**：填写已有管理地址（含自定义端口）和网页密码，不需要 SSH 账号，也不重建容器。

飞牛首次 SSH 连接会要求核对主机指纹，密钥变化时拒绝连接。检测到已有运行中的 OneDuo 时复用其端口和网页密码，直接迁移，不覆盖部署；检测到目录、容器或端口冲突时停止。新建服务自动生成网页密码，完成页会显示一次供保存。即使部署成功后手机迁移失败，也会保留管理地址和网页密码以便重试。SSH 密码不写入配置或日志；只在可信局域网内迁移签名资料。

下面保留在线镜像和脚本安装，作为无电脑版时的备用方式。

#### 1. 安装服务

**优先使用预编译适配版**：从上面的 Releases 下载 `oneduo-fnos-deploy.zip`，解压到飞牛的持久目录后，运行 `sudo sh install-fnos-release.sh`。脚本按 CPU 架构下载本分支镜像、校验 SHA-256，生成独立网页密码并启动服务，无需编译 Rust。默认地址为 `http://飞牛IP:8686`，密码见本目录的 `.env`。已有部署先备份，沿用原项目名、数据路径和端口，不能直接覆盖；脚本会拒绝接管未选择分支镜像的旧 `.env`。

下面是**从源码部署基础镜像**的备用方法，和下载适配版不是同一条路径：

在飞牛上选一个持久目录存放仓库；已安装的用户不要重复克隆部署，更不要修改现有数据挂载路径。

```sh
# 需要 Git；也可下载本仓库 ZIP 后解压到持久目录
git clone https://github.com/herozmy/OneDuo.git
cd OneDuo/nas
sudo sh install-fnos.sh
sudo cat .env  # 查看自动生成的网页访问密码，不要分享或提交到 Git
```

脚本会下载匹配 CPU 架构的上游 0.2.5 基础镜像、校验 SHA-256，并启动容器。默认打开 `http://飞牛IP:8686`，用 `.env` 中的 `ONETAP_PASSWORD` 登录。数据保存在该目录的 `data/` 中，重复运行会保留密码与数据。

> **基础服务不等于 LiveContainer 适配版。** 要使用本分支的二合一签名能力，还需按下文构建适配镜像；预编译适配镜像需从本仓库 Releases 下载，不能使用上游镜像替代。

#### 2. 配对手机、登录并安装

1. iPhone 先用数据线连电脑，解锁并选择「信任」，保持与飞牛连接同一局域网。
2. 使用本分支电脑版的「我的手机 → 装到 NAS」，选择已安装的飞牛，输入**一键签网页密码**并「开始搬」。未发现时选择「手动连接已安装的一键签」；自定义端口要填写完整地址。上游电脑版若没有密码输入框，可用 [NAS 文档中的 Mac 迁移命令](nas/README.md#飞牛-fnos)。
3. 在飞牛网页确认能看到手机，选择「免费 Apple ID」，添加 IPA 并点击「一键安装」。首次登录时输入 Apple ID、密码和验证码；不要把它们提供给他人。
4. 按手机提示信任开发者、开启开发者模式。在「我的手机」启用自动续签总开关和 App 旁的「自动」。

免费签名有效期为 7 天，后台会在剩余不足两天且手机可连接时尝试续签。保持飞牛服务运行、手机能在局域网中连接；Apple ID 登录过期后需重新登录。导入外部证书签名的方法见上面的「用证书签名」。

#### 3. LiveContainer + SideStore 二合一版

使用预编译适配版（`ONETAP_IMAGE=oneduo-nas:fnos`）的用户无需再次编译，在部署目录 `.env` 加入核对过的 `ONETAP_LIVECONTAINER_SHA256`，再运行 `docker compose -p oneduo -f docker-compose.yml up -d`。

从源码构建的用户，先按 [二合一版构建与部署说明](nas/README.md#用飞牛续签-livecontainer--sidestore-二合一版) 编译本仓库的 Linux `plumesign`，使用 [`nas/Dockerfile.livecontainer`](nas/Dockerfile.livecontainer) 构建 `oneduo-nas:0.2.5-livecontainer` 镜像。在 `.env` 配置从官方发布记录核对的 `ONETAP_LIVECONTAINER_SHA256`，再从 `nas` 目录启动：

```sh
# 已有部署须沿用原 Compose 项目名；首次使用安装脚本的默认项目名是 oneduo
docker compose -p oneduo -f docker-compose.yml -f docker-compose.livecontainer.yml config --quiet
docker compose -p oneduo -f docker-compose.yml -f docker-compose.livecontainer.yml up -d
```

- 先备份手机内的 LiveContainer 数据，再在网页添加**原始官方二合一 IPA**，使用原 Apple ID 安装；覆盖安装还需沿用原开发团队和包标识。
- IPA 摘要缺失或不符会拒绝签名；更换 IPA 时重新核对并更新摘要。签名会把证书和私钥嵌入内置 SideStore，只信任核对过的官方文件。
- 安装后可在 LiveContainer 设置中尝试「从 SideStore 导入证书」，找不到时需导入与当前签名匹配的 `.p12`；再运行免 JIT 模式诊断并测试内层 App。
- 后续由飞牛给外层 LiveContainer 自动续签，无需再靠 SideStore 手动刷新。**外层安装与后台续签已验证，内层 App 和免 JIT 状态需在手机上确认。**

#### 4. 两个 Apple ID：运行第二套实例

使用 [`nas/docker-compose.secondary.yml`](nas/docker-compose.secondary.yml) 和 [`nas/entrypoint-secondary.sh`](nas/entrypoint-secondary.sh)，按 [第二套部署步骤](nas/README.md#第二套-oneduo独立-apple-id) 创建独立密码与 `data-secondary/`；使用预编译版时在 `.env.secondary` 加 `ONETAP_IMAGE=oneduo-nas:fnos`。仅复制手机配对记录，不复制第一套账号和安装记录；新实例默认访问 `http://飞牛IP:18687`，首次安装时登录新 Apple ID。

- 原实例保留旧账号，继续给原 App 续签；第二套只维护新账号签的 App。不要让两套同时向同一台手机安装或续签。
- 第二套使用独立 `netmuxd` TCP 端口 `27016` 并关闭重复心跳，第一套继续维护心跳，两套服务都要保持运行。
- **增加实例或 Apple ID 不会增加同一台 iPhone 的 3 个免费自签 App 名额。**

备份请保存各实例的数据目录和对应 `.env` 文件。证书、私钥、手机配对资料和账号令牌不得提交仓库，HTTP 服务不得映射到公网。完整操作、构建方法与回归检查见 [NAS 部署文档](nas/README.md)。

## 常见问题

**App 打开就闪退**
签名过期了。打开一键签，在「我的手机」里点 **立即全部续签**。

**提示「同时最多 3 个」/ 装不上第 4 个**
免费 Apple ID 最多同时装 3 个自签 App。先在手机上删掉一个不用的，再装。

**提示「7 天内最多 10 个 App ID」**
免费 Apple ID 每 7 天最多给 10 个不同的 App 签名。过几天再装，或换一个 Apple ID。

**签名失败 / 验证失败**
先在手机 Safari 打开 [icloud.com](https://www.icloud.com)，用同一个 Apple ID 登录一次（同意条款、完成双重认证），再回来重新安装。

**找不到手机**
- 换一根数据线，或换个 USB 口。
- 手机解锁，重新点一次「信任」。
- Windows：重新运行一次安装包（会修复驱动）；还不行就重启电脑。

**装好的 App 跟原来的不是同一个**
免费签名时苹果要求包名加上你的团队后缀，所以会作为新 App 装上，跟别处装的原版并存。

---

## 自己编译

需要 Rust 和 Python 3.12+。

```bash
# Mac
cd py && ./build_mac.sh

# Windows 版签名组件（在 Mac 上交叉编译）
cargo build --release -p plumesign --target x86_64-pc-windows-gnu
# 然后在 Windows 上：
powershell -ExecutionPolicy Bypass -File py\packaging\build_win.ps1
```

应用列表在 [`catalog/apps.json`](catalog/apps.json)，加一个 App 只要往里加一条，不用改程序。

## 致谢

签名核心基于 [Impactor](https://github.com/claration/Impactor)（MIT 协议），感谢原作者。
