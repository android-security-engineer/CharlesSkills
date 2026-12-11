# Linux 安装 Charles Proxy 引导

本引导面向 Linux，帮助你从零安装 Charles Proxy 并配置到 `charles-mcp` 可用状态。
其他操作系统请见 [macOS](./charles-macos.md) / [Windows](./charles-windows.md)。

## 下载

Charles 是商用软件，官方下载页：<https://www.charlesproxy.com/download/>。
Linux 版提供 `.tar.gz`（x86_64 / aarch64）下载，并为 Debian / RedHat 系提供
官方 APT / YUM 仓库。**新版下载页的 tar.gz 与 deb 直链不在页面上静态暴露
（由表单按 `os` 参数发放），文档里不要写死形如
`assets/release/<version>/...` 的直链，那类地址会 404。**

推荐顺序：优先用官方仓库（方式 A），仓库不可达时再用 tar.gz（方式 B）。

## 安装

### 方式 A：官方 APT 仓库（Debian / Ubuntu，推荐，已验证）

```bash
wget -qO- https://www.charlesproxy.com/packages/apt/charles-repo.asc \
  | sudo tee /etc/apt/keyrings/charles-repo.asc > /dev/null
sudo sh -c 'echo deb [signed-by=/etc/apt/keyrings/charles-repo.asc] https://www.charlesproxy.com/packages/apt/ charles-proxy main > /etc/apt/sources.list.d/charles.list'
sudo apt update && sudo apt install -y charles-proxy5
```

`charles-proxy5` 是 Charles 5 包名（当前仓库版本 5.2.3；`charles-proxy` 为
Charles 4，`charles-proxy5-beta` 为测试轨）。装完后 `charles` 命令在
`/usr/bin/charles`。

> 直接在官网 APT 索引里挑单个 deb 也行：
> `https://www.charlesproxy.com/packages/apt/pool/main/c/charles-proxy5/charles-proxy5_<version>_amd64.deb`
> 下载后 `sudo apt install ./charles-proxy5_<version>_amd64.deb`。
> 这条路径比"猜 assets/release 直链"可靠。

### 方式 A2：官方 YUM 仓库（Fedora / RHEL / CentOS）

见 <https://www.charlesproxy.com/documentation/installation/yum-repository/>，
仓库地址 `https://www.charlesproxy.com/packages/yum/`，包名同样是 `charles-proxy5`。

### 方式 B：tar.gz（任意发行版 / 无 root）

从 <https://www.charlesproxy.com/download/> 下载对应架构的 tar.gz
（`Linux x86_64` 或 `Linux Aarch64`），然后：

```bash
tar xzf charles-*.tar.gz -C /tmp
cd /tmp/charles
./bin/charles
```

若想全局可用：

```bash
sudo mv charles /opt/charles
sudo ln -s /opt/charles/bin/charles /usr/local/bin/charles
```

> Charles 的官方 `.deb` 与 `.tar.gz` **均自带 JRE**，无需你预装 Java。
> 仅在使用社区打包版或解压启动报 `No Java` 时，补装
> `sudo apt install -y openjdk-17-jre`（Debian/Ubuntu）或
> `sudo dnf install -y java-17-openjdk`（Fedora/RHEL）。

Charles 配置文件路径（`charles-mcp` 探测，已在 Linux 实测）：

- `~/.charles.config`（**实际默认落盘位置**，headless 启动实测确认）
- `~/.charles/` 目录（CA 证书 `ca/`、`profiles/`、`passwords.keystore`）
- `$XDG_CONFIG_HOME/Charles/charles.config`（兜底候选，Linux 上通常不存在）

`charles-mcp` 同时会探测 `charles` 命令行可执行文件（`/usr/bin/charles`、
`/opt/charles/bin/charles`、`PATH` 中的 `charles`）用于 native 会话转换，
也可用 `CHARLES_CLI_PATH` 显式指定。

## 启动与首次配置

从桌面菜单或 `charles` 命令启动。首次启动会提示是否设为系统代理，按需选择。
若发行版桌面环境没有系统代理设置，可手动设 `http_proxy`/`https_proxy` 环境变量。

### 无桌面 / 服务器上跑 headless（AI 自动化推荐，已实测）

`charles-mcp` 只需要 Charles 的代理端口与控制面，不需要 GUI。服务器上可以：

```bash
# 无显示器时也能跑：-headless 仍会初始化 AWT，用 Xvfb 兜底最省事
xvfb-run -a charles -headless --config "$HOME/.charles.config" &
```

实测要点（Linux + Charles 5.2.3）：

- 纯 `-headless` 在没有 `DISPLAY` 的容器里也能起来，但本机实测用 `xvfb-run -a`
  最稳，避免 AWT 初始化失败。
- 启动有约 10 秒的 EULA 提示等待，之后打印 `Ready` 并监听 `*:8888`。
- 首次启动会自己生成 `~/.charles.config`（约 1.5 KB 的最小配置）。
- 停止：向 java 主进程发 `TERM`（`pkill -TERM -f 'charles-proxy5/jdk/bin/java'`），
  不要 `kill -9`，否则配置不会落盘。

### 用配置文件预置 Web Interface（免 GUI 点击，已实测）

headless 下没有菜单可点，可直接写配置再启动。**必须用这套结构，扁平写法实测不生效
（会退回"无认证、Web Interface 仍为 enabled"的错误组合）：**

```xml
<?xml version='1.0' encoding='UTF-8' ?>
<?charles serialisation-version='2.0' ?>
<configuration>
  <remoteControlConfiguration enabled="true">
    <users>
      <remoteControlUser username="admin" password="123456" />
    </users>
  </remoteControlConfiguration>
</configuration>
```

启动后自检（经 Charles 代理访问控制面）：

```bash
curl -s -o /dev/null -w 'noauth=%{http_code} ' -x http://127.0.0.1:8888 http://control.charles/
curl -s -o /dev/null -w 'auth=%{http_code}\n' -x http://127.0.0.1:8888 -u admin:123456 http://control.charles/
# 期望：noauth=401 / auth=200 —— 这才是"启用且要求认证"的正确状态
```

## 启用 Web Interface

`charles-mcp` 通过 Charles 的 Web Interface 控制面遥控 Charles，必须启用：

菜单 `Proxy → Web Interface Settings`，确认：

- 勾选 `Enable web interface`
- 用户名填 `admin`
- 密码填 `123456`

headless / 无桌面场景见上文"用配置文件预置 Web Interface"。

> 这组 `admin`/`123456` 是 `charles-mcp` 的约定默认值（见项目 `config.py` 与
> `.env.example`），**不是 Charles 的默认密码**。Charles 默认不启用 Web
> Interface、也不预置密码。如需更换，请同时改 Charles 端与 `charles-mcp`
> 环境变量 `CHARLES_USER`/`CHARLES_PASS`。

## 安装 SSL 根证书

要解 HTTPS 流量必须让系统信任 Charles 根 CA。先在菜单
`Help → SSL Proxying → Save Charles Root Certificate` 导出证书为
`charles-ssl-proxying-certificate.pem`。

### Ubuntu / Debian

```bash
sudo cp charles-ssl-proxying-certificate.pem /usr/local/share/ca-certificates/charles.crt
sudo chmod 644 /usr/local/share/ca-certificates/charles.crt
sudo update-ca-certificates
```

### Fedora / RHEL / CentOS

```bash
sudo cp charles-ssl-proxying-certificate.pem /etc/pki/ca-trust/source/anchors/charles.crt
sudo chmod 644 /etc/pki/ca-trust/source/anchors/charles.crt
sudo update-ca-trust
```

并在 Charles 菜单 `Proxy → SSL Proxying Settings` 勾选 `Enable SSL Proxying`，
按需在 `Include` 列表加入要解的 `host:port`（如 `*:443`）。

> 以上只让系统级 CA 存储（curl / openssl / git）信任。Linux 上
> Chrome / Firefox 有独立证书库：Firefox 用菜单 `Help → SSL Proxying →
> Install Charles Root Certificate (Firefox)`；Chrome（NSS）执行：
> `certutil -d sql:$HOME/.pki/nssdb -A -t "C,," -n "Charles" -i charles.crt`

## 防火墙放行 8888

Charles 默认监听 `127.0.0.1:8888`，仅本机访问，通常**无需**放行。
若你要让同局域网其他设备通过本机 Charles 代理（Charles 改监听 `0.0.0.0`）：

```bash
# Debian / Ubuntu (ufw)
sudo ufw allow 8888/tcp

# Fedora / RHEL (firewalld)
sudo firewall-cmd --permanent --add-port=8888/tcp
sudo firewall-cmd --reload
```

## 系统代理与还原

Charles 启动时会把自己设为系统代理（若桌面环境支持）。
退出 Charles 通常会自动还原；若异常退出导致代理残留、断网，
手动清空 `http_proxy`/`https_proxy`/`all_proxy` 环境变量，
或在桌面环境的「网络代理」设置里关闭。

## 试用版注意

未注册的 Charles 试用版会在启动后约 30 分钟自动断开当前会话/暂停代理，
且每次启动弹一次试用提示窗。注册（输入许可证）后断开与弹窗消失。
试用本身长期可用，只是每 30 分钟一次中断。
分析长流量时建议注册，或在中断后手动重新启用录制。

## 一键安装脚本（Debian / Ubuntu）

以下脚本通过**官方 APT 仓库**安装（已验证可用；不要再去拼
`assets/release/<version>/charles_<version>_amd64.deb` 直链，那条链接 404）。
**请先阅读脚本再执行**；需要 `sudo` 权限与网络访问 `charlesproxy.com`。

```bash
#!/usr/bin/env bash
set -euo pipefail

# 1. 导入官方仓库公钥
wget -qO- https://www.charlesproxy.com/packages/apt/charles-repo.asc \
  | sudo tee /etc/apt/keyrings/charles-repo.asc > /dev/null

# 2. 注册仓库（charles-proxy 为仓库名，charles-proxy5 才是 Charles 5 包名）
sudo sh -c 'echo deb [signed-by=/etc/apt/keyrings/charles-repo.asc] \
  https://www.charlesproxy.com/packages/apt/ charles-proxy main \
  > /etc/apt/sources.list.d/charles.list'

# 3. 安装 Charles 5
sudo apt update
sudo apt install -y charles-proxy5

# 4. 校验
command -v charles && charles --version

cat <<'REPORT'
安装完成。请手动完成以下步骤以对接 charles-mcp：
1. 启动 Charles：xvfb-run -a charles -headless &（或桌面菜单）
2. 预置 Web Interface：写 remoteControlConfiguration（见本文"用配置文件预置"小节）
   用户名 admin、密码 123456；启动后用 curl 校验 noauth=401 / auth=200
3. 安装 SSL 根证书（见本文「安装 SSL 根证书」小节）
4. 按 README 把 charles-mcp 配置到 MCP 客户端
REPORT
```

## Linux 已知限制（实测）

- **Web Interface 无法用 Web 接口自我开启**：必须先启用并设好凭据，否则所有
  `/session/*`、`/recording/*` 调用都是 401。headless 下只能靠配置文件预置。
- **反向导入后缀**：`reverse_import_session` 接受 `.xml` / `.chlsx`（Charles 5 的
  XML 导出）与 `.chls` / `.chlz`（native）。`charles convert <in> <out>` 在 Linux
  可用（已验证 `.chlsj → .chlsx`），可用于把历史录包转成可导入格式。
- **需图形栈**：Charles 是 Swing 应用，`-headless` 仍初始化 AWT；无 `DISPLAY` 的
  容器建议装 `xvfb`。
- **试用版中断**：未注册时约 30 分钟中断一次，长流量分析请注册。

## 与 charles-mcp 对接

确认以上步骤完成后，Charles 侧应满足 `charles-mcp` 的连接约定：

- Charles 已启动
- Web Interface 已启用，凭据 `admin` / `123456`
- 代理监听 `127.0.0.1:8888`
- 控制面 base URL 为 `http://control.charles`（Charles 注册的虚拟主机，经 `127.0.0.1:8888` 代理访问）

随后按 [README 快速开始](../README.md#快速开始) 把 `charles-mcp` 配置到你的 MCP 客户端。
