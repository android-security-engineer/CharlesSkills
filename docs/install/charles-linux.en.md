# Install Charles Proxy on Linux

This guide covers installing Charles Proxy from scratch on Linux and wiring
it up for `charles-mcp`. For other OSes see [macOS](./charles-macos.en.md) /
[Windows](./charles-windows.en.md).

## Download

Charles is commercial software. Official download page:
<https://www.charlesproxy.com/download/>. The Linux build ships as a `.tar.gz`
(x86_64 / aarch64), and official APT / YUM repositories are provided for
Debian / RedHat families. **The new download page does not expose static
.tar.gz or .deb URLs (a form issues them based on the `os` parameter), so do
not hard-code links like `assets/release/<version>/...` in docs — those 404.**

Preferred order: the official repository first (Option A), tar.gz when the
repository is unreachable (Option B).

## Install

### Option A: official APT repository (Debian / Ubuntu, recommended, verified)

```bash
wget -qO- https://www.charlesproxy.com/packages/apt/charles-repo.asc \
  | sudo tee /etc/apt/keyrings/charles-repo.asc > /dev/null
sudo sh -c 'echo deb [signed-by=/etc/apt/keyrings/charles-repo.asc] https://www.charlesproxy.com/packages/apt/ charles-proxy main > /etc/apt/sources.list.d/charles.list'
sudo apt update && sudo apt install -y charles-proxy5
```

`charles-proxy5` is the Charles 5 package (currently 5.2.3 in the repo;
`charles-proxy` is Charles 4, `charles-proxy5-beta` is the beta track). After
install the `charles` command lives at `/usr/bin/charles`.

> Picking a single deb from the official APT index also works:
> `https://www.charlesproxy.com/packages/apt/pool/main/c/charles-proxy5/charles-proxy5_<version>_amd64.deb`,
> then `sudo apt install ./charles-proxy5_<version>_amd64.deb`. This is far
> more reliable than guessing `assets/release` URLs.

### Option A2: official YUM repository (Fedora / RHEL / CentOS)

See <https://www.charlesproxy.com/documentation/installation/yum-repository/>.
Repository `https://www.charlesproxy.com/packages/yum/`, package name
`charles-proxy5` as well.

### Option B: tar.gz (any distro / no root)

Download the matching architecture (`Linux x86_64` or `Linux Aarch64`) from
<https://www.charlesproxy.com/download/>, then:

```bash
tar xzf charles-*.tar.gz -C /tmp
cd /tmp/charles
./bin/charles
```

To make it globally available:

```bash
sudo mv charles /opt/charles
sudo ln -s /opt/charles/bin/charles /usr/local/bin/charles
```

> The official `.deb` and `.tar.gz` **bundle their own JRE** — no need to
> install Java first. Only if you use a community package or the tar.gz reports
> `No Java`, install `sudo apt install -y openjdk-17-jre` (Debian/Ubuntu) or
> `sudo dnf install -y java-17-openjdk` (Fedora/RHEL).

Charles config file paths probed by `charles-mcp` (verified on Linux):

- `~/.charles.config` (**actual default write location**, confirmed by headless launch)
- `~/.charles/` directory (CA certs `ca/`, `profiles/`, `passwords.keystore`)
- `$XDG_CONFIG_HOME/Charles/charles.config` (fallback candidate; usually absent on Linux)

`charles-mcp` also probes the `charles` CLI executable (`/usr/bin/charles`,
`/opt/charles/bin/charles`, `charles` on `PATH`) for native session conversion;
you can also set `CHARLES_CLI_PATH` explicitly.

## Launch & First-time Setup

Launch Charles from the desktop menu or the `charles` command. On first launch
it asks whether to set itself as the system proxy — choose as needed. If your
desktop environment has no system-proxy setting, set `http_proxy`/`https_proxy`
env vars manually.

### Headless on a desktop-less / server box (recommended for AI automation, verified)

`charles-mcp` only needs Charles' proxy port and control plane, not a GUI. On a
server:

```bash
# Works without a monitor: -headless still initializes AWT, so Xvfb is the safest bet
xvfb-run -a charles -headless --config "$HOME/.charles.config" &
```

Verified notes (Linux + Charles 5.2.3):

- Plain `-headless` also starts in a container with no `DISPLAY`, but
  `xvfb-run -a` was the most reliable locally, avoiding AWT init failures.
- Startup waits ~10 seconds on the EULA prompt, then prints `Ready` and listens
  on `*:8888`.
- First launch generates `~/.charles.config` itself (a minimal ~1.5 KB config).
- Stop it with `TERM` to the java main process
  (`pkill -TERM -f 'charles-proxy5/jdk/bin/java'`); never `kill -9`, or the
  config won't flush to disk.

### Preset the Web Interface via config (no GUI clicks, verified)

There is no menu to click in headless mode, so write the config before launch.
**Use exactly this structure — the flat form did not take effect in testing
(Charles fell back to an "unauthenticated with Web Interface still enabled"
wrong state):**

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

Self-check after launch (reach the control plane through the Charles proxy):

```bash
curl -s -o /dev/null -w 'noauth=%{http_code} ' -x http://127.0.0.1:8888 http://control.charles/
curl -s -o /dev/null -w 'auth=%{http_code}\n' -x http://127.0.0.1:8888 -u admin:123456 http://control.charles/
# Expect: noauth=401 / auth=200 — the correct "enabled and auth-required" state
```

## Enable the Web Interface

`charles-mcp` drives Charles via the Web Interface control plane, which must
be enabled: menu `Proxy → Web Interface Settings`, confirm:

- Check `Enable web interface`
- Username: `admin`
- Password: `123456`

For headless / no-desktop setups see "Preset the Web Interface via config"
above.

> `admin`/`123456` is the `charles-mcp` convention default (see the project's
> `config.py` and `.env.example`), **not** a Charles default. Charles does not
> enable the Web Interface or preset a password by default. To change them,
> update both the Charles side and the `charles-mcp` env vars
> `CHARLES_USER`/`CHARLES_PASS`.

## Install the SSL Root Certificate

To decrypt HTTPS, the system must trust the Charles root CA. First export the
cert via menu `Help → SSL Proxying → Save Charles Root Certificate` as
`charles-ssl-proxying-certificate.pem`.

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

Also in Charles menu `Proxy → SSL Proxying Settings`, check
`Enable SSL Proxying` and add the `host:port` entries to decrypt (e.g. `*:443`).

> The above only makes the system CA store (curl / openssl / git) trust it.
> Linux Chrome / Firefox have separate stores: Firefox via menu `Help → SSL
> Proxying → Install Charles Root Certificate (Firefox)`; Chrome (NSS) via:
> `certutil -d sql:$HOME/.pki/nssdb -A -t "C,," -n "Charles" -i charles.crt`

## Open Firewall Port 8888

Charles listens on `127.0.0.1:8888` by default (local only) — usually no
firewall rule is needed. If you let other LAN devices proxy through this
machine (Charles bound to `0.0.0.0`):

```bash
# Debian / Ubuntu (ufw)
sudo ufw allow 8888/tcp

# Fedora / RHEL (firewalld)
sudo firewall-cmd --permanent --add-port=8888/tcp
sudo firewall-cmd --reload
```

## System Proxy & Restore

Charles sets itself as the system proxy on launch (if the desktop environment
supports it). Quitting Charles normally restores it. If an abnormal exit leaves
the proxy set and breaks networking, clear `http_proxy`/`https_proxy`/`all_proxy`
env vars or turn off the proxy in your desktop "Network Proxy" settings.

## Trial-version Notes

The unregistered Charles trial auto-disconnects the session / pauses the proxy
roughly 30 minutes after launch, and shows a trial prompt on each start.
Registering (entering a license) removes both. The trial stays usable long
term; it just interrupts every 30 minutes. For long captures, register or
re-enable recording manually after an interruption.

## One-click install script (Debian / Ubuntu)

The script below installs from the **official APT repository** (verified; do
not guess `assets/release/<version>/charles_<version>_amd64.deb` links — those
return 404). **Read it before running**; it needs `sudo` and network access to
`charlesproxy.com`.

```bash
#!/usr/bin/env bash
set -euo pipefail

# 1. Import the official repository key
wget -qO- https://www.charlesproxy.com/packages/apt/charles-repo.asc \
  | sudo tee /etc/apt/keyrings/charles-repo.asc > /dev/null

# 2. Register the repo (charles-proxy is the repo name; charles-proxy5 is the Charles 5 package)
sudo sh -c 'echo deb [signed-by=/etc/apt/keyrings/charles-repo.asc] \
  https://www.charlesproxy.com/packages/apt/ charles-proxy main \
  > /etc/apt/sources.list.d/charles.list'

# 3. Install Charles 5
sudo apt update
sudo apt install -y charles-proxy5

# 4. Verify
command -v charles && charles --version

cat <<'REPORT'
Install complete. Finish these steps manually to wire up charles-mcp:
1. Launch Charles: xvfb-run -a charles -headless & (or the desktop menu)
2. Preset the Web Interface: write remoteControlConfiguration (see the
   "Preset the Web Interface via config" section); username admin, password 123456;
   verify with curl that noauth=401 / auth=200
3. Install the SSL root certificate (see the "Install the SSL Root Certificate" section)
4. Follow the README to add charles-mcp to your MCP client
REPORT
```

## Known Linux limitations (verified)

- **The Web Interface cannot be enabled through the Web API itself**: it must
  be enabled with credentials first, otherwise every `/session/*` and
  `/recording/*` call returns 401. In headless mode, preset it via the config
  file only.
- **Reverse import suffixes**: `reverse_import_session` accepts `.xml` / `.chlsx`
  (Charles 5 XML export) and `.chls` / `.chlz` (native). `charles convert <in>
  <out>` works on Linux (verified `.chlsj → .chlsx`) and can turn a history
  recording into an importable format.
- **Needs a graphics stack**: Charles is a Swing app; `-headless` still
  initializes AWT, so containers without `DISPLAY` should install `xvfb`.
- **Trial interruption**: unregistered Charles interrupts roughly every 30
  minutes; register for long capture sessions.

## Wire up charles-mcp

With the above done, the Charles side meets the `charles-mcp` connection
contract:

- Charles is running
- Web Interface enabled, credentials `admin` / `123456`
- proxy listening on `127.0.0.1:8888`
- control-plane base URL `http://control.charles` (Charles-registered virtual
  host, reached via the `127.0.0.1:8888` proxy)

Then follow [README Quick Start](../README.en.md#quick-start) to add
`charles-mcp` to your MCP client.
