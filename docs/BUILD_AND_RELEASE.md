# GitHubIndexer 三平台编译与发布操作手册

> 本文记录从提交 `6849e60`（**Add GitHub Actions release workflow and .gitignore**，即「编写 3 平台编译脚本」）到 `v1.0.0` 最终发布的完整过程、最终脚本、每步可执行的命令与故障排查方法。目标是让你以后可以**手动重跑、调整、定位问题**，而不必依赖记忆。

---

## 1. 总览与真实时间线

仓库：`https://github.com/microskynet/GitHubIndexer`（公开仓库）
本地路径：`C:\Users\msuns\OneDrive\文档\MyProjects\GitHubIndexer`

### 1.1 提交链

| 提交 | 时间 (+0800) | 内容 | 对发布的意义 |
|---|---|---|---|
| `f804701` | 2026-12-23 21:05 | Initial commit: GitHubIndexer v1.0.0 | 应用初始代码、`icon.ico`、`make_icon.py` |
| **`6849e60`** | 2026-12-23 21:42 | **Add GitHub Actions release workflow and .gitignore** | **起点**：编写三平台 CI 编译脚本，删除误提交的 `dist/GitHubIndexer.exe` |
| `0d9ddf2` | 2026-12-23 22:23 | CI: use .ico icon only on Windows | 修复 macOS 构建因 `--icon icon.ico` 报错 |
| `60d3e4b` | 2026-12-23 22:38 | CI: build macOS on macos-13 | arm64 runner 排队过久，改用 Intel `macos-13` |
| `b0cb863` | 2026-12-24 04:07 | Docs: English README with Chinese nav, MIT license | 英文 README、`readme_cn.md`、MIT License、清理项目专属字样 |
| `67912f4` | 2026-12-24 04:24 | Add bilingual UI and cross-platform default data paths | 中英双语 UI、三平台数据目录与旧数据迁移 |
| `bfe83d3` | 2026-12-24 06:27 | Add screenshot, macOS/Linux icons, About links | `docs/screenshot.png`、`icon.icns`、`icon.png`、关于弹窗作者与仓库链接 |
| `12ab18d` | 2026-12-24 21:30 | Use macos-15-intel runner and make release upload idempotent | **终点**：`macos-13` 已下线改用 `macos-15-intel`；发布步骤幂等化 |

### 1.2 关键 CI 运行与 Release

| 标识 | 说明 |
|---|---|
| `51346941504` / `51355328460` | `macos-latest`(arm64) 长时间排队，取消 |
| `51358389643` | `macos-13` 排队，取消 |
| `51430189099` | Windows/Linux 成功；`macos-13` 永久排队，取消 |
| `51453349458` (`bfe83d3`) | Windows/Linux 成功；`macos-13` 排队 15 小时后确认为 runner 下线 |
| `51595224832` (`12ab18d`) | **三平台全部成功**，`macos-15-intel` 约 60 秒完成，`workflow_dispatch` 手动触发 |
| Release `v1.0.0` (id `495191954`) | `https://github.com/microskynet/GitHubIndexer/releases/tag/v1.0.0`，最终 9 个附件 |

### 1.3 最终结果（附件与校验）

| 附件 | 大小 (字节) | SHA-256 |
|---|---|---|
| `GitHubIndexer-windows.exe` | 39,415,705 | `49a42ebb3597d3deb9db32cae145595dbf859fe64a434413b55cad02554fc7b2` |
| `GitHubIndexer-windows.tar.gz` | 39,094,351 | `1f9c0cace9af4aa2e3474b88b6b85034e3fa1b6530991c3d3c8fe0413c2d72c0` |
| `GitHubIndexer-macos` | 28,275,504 | `4633f4642f9c92db2068aee1afbaef0dd26b76a69cb15cd78ad577a06e98582f` |
| `GitHubIndexer-macos.tar.gz` | 28,095,856 | `3a3dcdaee89dcc6f9f01af7c7a2e390fdd148e287df203db0b194d8b5adb0547` |
| `GitHubIndexer-linux` | 75,734,816 | `5ada77ee1439661e80a410e089386dd26c022600dfd020e2e00134e5001867ae` |
| `GitHubIndexer-linux.tar.gz` | 75,065,908 | `17ed46e9e988d11a1ea6cc9eb2c4026e00e5d73db443b843df7704c597330195` |
| `icon.ico` | 690 | `5e0e310c3aa9ebd6311d25087467daf5f7e60cf7a885aa087e7ae654945821b6` |
| `icon.icns` | 44,001 | `34ba1780ac747b24a8b2979ce06fdf6cdc625897fc38a773e504c91193a9f6f6` |
| `icon.png` | 8,712 | `6b2ec5e6f7ba8c83ae2142cffbf1d27f5b1998c953835bb8576cfd7d52caf6e8` |

---

## 2. 环境准备与认证

### 2.1 本地工具

- Git：`C:\Program Files\Git\cmd\git.exe`（本文命令统一用绝对路径，避免与系统其它 git 冲突）
- Python 3.13，依赖：`pip install pyinstaller PyQt6`
- 无 `gh` CLI：Release 与 Actions 操作均通过 GitHub REST API（Python `urllib`）完成
- 图像库：**不需要 Pillow**，`make_icon.py` 用纯 Python 生成 PNG / ICO / ICNS

### 2.2 Git 身份与凭据

```powershell
& 'C:\Program Files\Git\cmd\git.exe' config --global user.name "microskynet"
& 'C:\Program Files\Git\cmd\git.exe' config --global user.email "microskynet@users.noreply.github.com"
```

推送使用 Windows 凭据管理器（wincred）里已有的 OAuth token，**不要新建长期 PAT，也不要把任何 token 写进脚本文件**：

```powershell
# 读取凭据（仅用于内存中的 API 调用，不落盘）
& 'C:\Program Files\Git\cmd\git.exe' credential fill
# 输入：
# protocol=https
# host=github.com
# (空行结束)
```

Python 中安全获取：

```python
import subprocess
cred = subprocess.run(
    [r"C:\Program Files\Git\cmd\git.exe", "credential", "fill"],
    input="protocol=https\nhost=github.com\n", capture_output=True, text=True,
)
TOKEN = next((l[9:] for l in cred.stdout.splitlines() if l.startswith("password=")), "")
assert TOKEN
```

> 若曾经创建过临时精细 PAT，推送后务必到 `Settings → Developer settings → Personal access tokens` 删除；`gho_` 开头的是 Git Credential Manager 的 OAuth token，应保留。

### 2.3 Windows 控制台中文输出

```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
python -X utf8 ...
```

> 本项目的 OneDrive `文档` 中文路径下，部分编辑/搜索工具会操作失败；`read` 与 `write` 工具可用。PowerShell 改名目录时若报「因为它在使用中」，先把 shell 的 `workdir` 切到父目录再执行 `Rename-Item`。

---

## 3. 编译脚本详解

### 3.1 图标生成：`make_icon.py`

同一套纯 Python 绘制逻辑（圆角蓝底 + 白色五角星）按比例输出三平台格式：

| 文件 | 用途 | 说明 |
|---|---|---|
| `icon.ico` | Windows | 64×64 PNG-in-ICO，PyInstaller `--icon` 使用 |
| `icon.icns` | macOS | Apple Icon Image，含 16/32/64/128/256/512/1024 等 11 个 PNG 条目；`ic10` 为 512×512 @2x |
| `icon.png` | Linux | 512×512 RGBA，供 `.desktop` 启动器 / AppImage 使用 |

重新生成（已验证重新生成的 `icon.ico` 与原文件逐字节一致）：

```powershell
python -X utf8 make_icon.py
```

校验 ICNS 结构：

```python
import struct
d = open("icon.icns", "rb").read()
assert d[:4] == b"icns" and struct.unpack_from(">I", d, 4)[0] == len(d)
off = 8
while off < len(d):
    tag, length = d[off:off+4], struct.unpack_from(">I", d, off+4)[0]
    png = d[off+8:off+length]
    w, h = struct.unpack_from(">II", png, 16)
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and w == h
    print(tag.decode(), f"{w}x{h}")
    off += length
```

### 3.2 本地 Windows 一键打包：`build.bat`

```bat
@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist icon.ico python make_icon.py

pyinstaller --noconfirm --onefile --windowed --icon icon.ico --name GitHubIndexer main.py
```

### 3.3 跨平台 spec：`GitHubIndexer.spec`

按 `sys.platform` 选择图标，避免同一份 spec 在不同系统用错格式：

```python
import sys
if sys.platform == "win32":
    icon = ["icon.ico"]
elif sys.platform == "darwin":
    icon = ["icon.icns"]
else:
    icon = None
# ... EXE(..., console=False, icon=icon)
```

### 3.4 `.gitignore`

```
dist/
build/
__pycache__/
*.pyc
location.json
```

> 提交前确认 `dist/` 未被跟踪（`git rm --cached dist/GitHubIndexer.exe`），否则会把 36 MB 的本地 exe 提交进仓库。

### 3.5 最终 CI 工作流：`.github/workflows/release.yml`（全文）

```yaml
name: Build & Release

on:
  push:
    tags:
      - "v*"
  workflow_dispatch:

permissions:
  contents: write

jobs:
  build:
    name: Build (${{ matrix.os }})
    strategy:
      fail-fast: false
      matrix:
        include:
          - os: windows-latest
            label: windows
            binary: GitHubIndexer-windows.exe
            icon_file: icon.ico
            icon_flag: "--icon icon.ico"
          - os: macos-15-intel
            label: macos
            binary: GitHubIndexer-macos
            icon_file: icon.icns
            icon_flag: "--icon icon.icns"
          - os: ubuntu-latest
            label: linux
            binary: GitHubIndexer-linux
            icon_file: icon.png
            icon_flag: ""
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"

      - name: Install dependencies
        run: pip install pyinstaller PyQt6

      - name: Build exe
        shell: bash
        run: |
          pyinstaller --noconfirm --onefile --windowed ${{ matrix.icon_flag }} \
            --name GitHubIndexer-${{ matrix.label }} \
            main.py

      - name: Package artifact
        shell: bash
        run: |
          cp "${{ matrix.icon_file }}" dist/
          cd dist
          tar -czf "GitHubIndexer-${{ matrix.label }}.tar.gz" "${{ matrix.binary }}" "${{ matrix.icon_file }}"

      - uses: actions/upload-artifact@v4
        with:
          name: GitHubIndexer-${{ matrix.label }}
          path: |
            dist/${{ matrix.binary }}
            dist/${{ matrix.icon_file }}
            dist/GitHubIndexer-${{ matrix.label }}.tar.gz

  release:
    name: Publish GitHub Release
    needs: build
    if: startsWith(github.ref, 'refs/tags/')
    runs-on: ubuntu-latest
    steps:
      - uses: actions/download-artifact@v4
        with:
          path: release-assets
          merge-multiple: true

      - name: Publish Release
        env:
          GH_TOKEN: ${{ github.token }}
        run: |
          if ! gh release view "$GITHUB_REF_NAME" >/dev/null 2>&1; then
            gh release create "$GITHUB_REF_NAME" --title "$GITHUB_REF_NAME" --generate-notes
          fi
          gh release upload "$GITHUB_REF_NAME" --clobber release-assets/*
```

**设计要点**

1. `fail-fast: false`：某平台失败不影响另两个平台继续构建，便于单独排查。
2. `icon_flag` 放在 matrix 中：最初所有平台都传 `--icon icon.ico`，macOS 构建失败；Linux 的 ELF 不能内嵌图标，因此只传空字符串并随 tar.gz 附带 `icon.png`。
3. `workflow_dispatch`：允许在不打 tag 的情况下手动触发构建，用于验证 CI 修改（如本次 `51595224832`）。
4. `if: startsWith(github.ref, 'refs/tags/')`：只有 tag 触发才发布 Release；手动触发只产出 Artifacts。
5. 幂等发布：先 `gh release view` 判断是否存在，存在则直接 `gh release upload --clobber`，解决「Release already exists」报错，并保证附件内容正确覆盖。

**runner 选择踩坑记录（非常重要）**

- `macos-latest` 当前是 **arm64 (M1)**，但本项目的 macOS 目标是 x86_64；且 arm64 队列经常排很久（`51346941504`、`51355328460` 均因此取消）。
- 曾改用 `macos-13`（Intel），但到 2026-12 该镜像已从 GitHub 官方 runner 列表下线，任务**永久停在 `queued`**，不会报错也不会超时（`51430189099`、`51453349458` 排队 15 小时）。
- 官方当前 Intel macOS 标签为 `macos-15-intel` 或 `macos-26-intel`。本项目采用 **`macos-15-intel`**，约 1 分钟完成构建。
- 排查方法：对照官方支持的 runner 表 <https://docs.github.com/en/actions/reference/runners/github-hosted-runners>；若某标签不在表中，队列永远不会分配机器。

---

## 4. 从提交到发布的完整实操流程

### 步骤 1：发布前本地检查

```powershell
# 语法编译
python -X utf8 -m compileall -q main.py ui.py storage.py github_api.py i18n.py make_icon.py

# 图标重生成（可选，确认三份图标一致）
python -X utf8 make_icon.py

# 无头 Qt 冒烟测试（防止界面改动后 CI 才暴露问题）
$env:QT_QPA_PLATFORM = "offscreen"
python -X utf8 "C:\Users\msuns\AppData\Local\Temp\opencode\check_i18n.py"
python -X utf8 "C:\Users\msuns\AppData\Local\Temp\opencode\test_app.py"
```

检查项：中英文翻译键数量一致、占位符一致、代码中引用的键全部存在；`README.md` 顶部有 `中文` → `readme_cn.md` 入口；无 `v2rayN`、「默认项目」、蓝色无下划线链接、个人硬编码路径。

### 步骤 2：提交并推送到 `main`

```powershell
$g = 'C:\Program Files\Git\cmd\git.exe'
$p = 'C:\Users\msuns\OneDrive\文档\MyProjects\GitHubIndexer'

& $g -C $p status --short
& $g -C $p add -A
& $g -C $p commit -m "描述本次改动"
& $g -C $p push origin main
```

### 步骤 3：打 tag 并推送（触发三平台构建 + 自动发布）

首次发布：

```powershell
& $g -C $p tag v1.0.0
& $g -C $p push origin refs/tags/v1.0.0
```

重新打包同一版本（改了代码但版本号不变时，把 tag 移到最新提交）：

```powershell
& $g -C $p tag -f v1.0.0 <commit-sha>
& $g -C $p push --force origin refs/tags/v1.0.0
```

> 推送 tag 会同时触发 `build` 三平台矩阵和 `release` 发布任务；若此时 `macos` 排队，可先取消运行：
> `POST /repos/microskynet/GitHubIndexer/actions/runs/{run_id}/cancel`。

### 步骤 4：仅验证 CI（不打 tag）

```powershell
# 网页：Actions → Build & Release → Run workflow → 选 main
# 或 API：
POST https://api.github.com/repos/microskynet/GitHubIndexer/actions/workflows/release.yml/dispatches
{"ref": "main"}
```

`workflow_dispatch` 只产生 Artifacts，不会触发 Release。

### 步骤 5：查看任务状态与下载 Artifacts

```python
import json, urllib.request

def get(path):
    req = urllib.request.Request(
        "https://api.github.com" + path,
        headers={"User-Agent": "GitHubIndexer-ops", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

run_id = 51595224832
for j in get(f"/repos/microskynet/GitHubIndexer/actions/runs/{run_id}/jobs")["jobs"]:
    print(j["name"], j["status"], j["conclusion"], j["labels"])
for a in get(f"/repos/microskynet/GitHubIndexer/actions/runs/{run_id}/artifacts")["artifacts"]:
    print(a["name"], a["size_in_bytes"], a["id"])
```

Artifacts 是 zip 压缩包，下载接口 `GET /repos/{owner}/{repo}/actions/artifacts/{id}/zip`（会 302 到 blob 存储）。网络不稳定时用 `Range` 断点续传：

```python
headers = {"User-Agent": "ps"}
if pos > 0:
    headers["Range"] = f"bytes={pos}-"
# r.status == 206 → 以 "ab" 追加；否则 "wb" 从头写
```

解压后得到每平台三个文件，例如 `GitHubIndexer-macos` 工件包含：
`GitHubIndexer-macos`、`icon.icns`、`GitHubIndexer-macos.tar.gz`。

### 步骤 6：校验二进制文件头与 SHA-256

这一步能直接发现「上传内容被污染」类问题：

```python
import hashlib, struct

# Windows: MZ + PE\0\0 + Machine 0x8664 (x86_64)
w = open("GitHubIndexer-windows.exe", "rb").read(1024)
pe = struct.unpack_from("<I", w, 0x3c)[0]
assert w[:2] == b"MZ" and w[pe:pe+4] == b"PE\x00\x00"
print("win machine:", hex(struct.unpack_from("<H", w, pe+4)[0]))

# macOS: 0xfeedfacf (Mach-O 64) + cputype 0x01000007 (x86_64)
m = open("GitHubIndexer-macos", "rb").read(4096)
print("mac magic:", hex(struct.unpack_from("<I", m, 0)[0]),
      "cpu:", hex(struct.unpack_from("<I", m, 4)[0]))

# Linux: \x7fELF, class 2 (64-bit), machine 0x3e (x86_64)
l = open("GitHubIndexer-linux", "rb").read(20)
print("linux:", l[:4], l[4], hex(struct.unpack_from("<H", l, 18)[0]))

# 任意文件
print(hashlib.sha256(open("GitHubIndexer-windows.exe", "rb").read()).hexdigest())
```

然后对比 CI 解压出的文件与 GitHub Release API 返回的 `asset["digest"]`（形如 `sha256:...`）以及 `asset["size"]`，三者必须完全一致。

### 步骤 7：创建 / 更新 Release

**推荐（有 `gh` CLI 时）**：CI 的 `release` job 已自动完成；本地补传用：

```powershell
gh release view v1.0.0
gh release upload v1.0.0 --clobber release-assets/*
```

**无 `gh` CLI 时的 API 手动方式（本次实际采用）**：

1. `GET /repos/microskynet/GitHubIndexer/releases/tags/v1.0.0` 取 `upload_url`（去掉 `{?name,label}` 后缀）和现有 `assets`；
2. 删除旧附件：`DELETE /repos/microskynet/GitHubIndexer/releases/assets/{asset_id}`；
3. 上传新附件：`POST https://uploads.github.com/repos/microskynet/GitHubIndexer/releases/{release_id}/assets?name={文件名}`；
4. **关键：请求体必须是文件的原始二进制字节**，`Content-Type: application/octet-stream` + `Content-Length: len(content)`。

> ⚠️ **本次最严重的坑**：最初手工拼接 `multipart/form-data` 上传时，GitHub 把整个请求头与边界符（229 字节）一并保存为 exe 内容，导致 Windows 弹「若要找到适用于你电脑的版本 请咨询软件发布者」。用 114 字节探针文件测试即可区分：
> `raw` 模式 `size == 114`、`digest == sha256(probe)` 正确；`multipart` 模式 `size > 114` 即损坏。
> 因此务必使用 `gh release upload`，或 API 的 `application/octet-stream` 原始流上传，**不要自己拼 multipart**。

网络排查：`uploads.github.com` / `release-assets.githubusercontent.com` 偶发 DNS 或连接重置，可加代理隧道（本次使用 `127.0.0.1:10808`）与重试；上传后逐项校验 `digest`。

### 步骤 8：仓库 About 与页面素材

About 用 API 更新（英文，与英文 README 一致）：

```python
import json, subprocess, urllib.request
cred = subprocess.run([r"C:\Program Files\Git\cmd\git.exe", "credential", "fill"],
                      input="protocol=https\nhost=github.com\n", capture_output=True, text=True)
tok = next((l[9:] for l in cred.stdout.splitlines() if l.startswith("password=")), "")
desc = ("Green, portable index tool for categorizing and collecting the GitHub projects you follow, "
        "with grouping, live fetching, editable notes, and multi-platform releases.")
body = json.dumps({"description": desc}).encode("utf-8")
req = urllib.request.Request(
    "https://api.github.com/repos/microskynet/GitHubIndexer", data=body, method="PATCH",
    headers={"Authorization": "Bearer " + tok, "User-Agent": "GitHubIndexer-ops",
             "Accept": "application/vnd.github+json", "Content-Type": "application/json"},
)
with urllib.request.urlopen(req, timeout=30) as r:
    print(json.load(r)["description"])
```

截图放置于 `docs/screenshot.png`，已插入 `README.md` 与 `readme_cn.md` 首段简介下方；GitHub 仓库主页会自动渲染 README 中的图片。

---

## 5. 故障排查速查表

| 现象 | 原因 | 处理 |
|---|---|---|
| Windows 弹「若要找到适用于你电脑的版本 请咨询软件发布者」 | 附件内容损坏（multipart 头被当成文件内容），不是架构问题 | 检查首字节 `MZ`、PE 偏移、`asset["size"]` 与本地文件大小及 SHA-256；改用 `gh release upload --clobber` 或 `application/octet-stream` 原始流重传 |
| macOS job 长期 `queued`，无报错 | 使用了已下线的 runner（如 `macos-13`），或 arm64 容量紧张 | 对照官方 runner 表，改用 `macos-15-intel`（Intel x86_64）；取消旧 run |
| `Publish GitHub Release` 报 Release already exists | `gh release create` 不幂等 | 用 `gh release view` 判断，已存在则跳过 create，仅 `gh release upload --clobber` |
| macOS 构建报图标格式错误 | 全平台都传了 `--icon icon.ico` | 把 `icon_flag` 放进 matrix：Windows `icon.ico`、macOS `icon.icns`、Linux 空 |
| Windows SmartScreen「未知发布者」 | 未购买代码签名证书 | 点「更多信息 → 仍要运行」；如需消除提示须签名 |
| macOS Gatekeeper 拦截 | 未公证/未签名 | `xattr -d com.apple.quarantine GitHubIndexer-macos` |
| Linux 运行报缺 Qt 库 | 目标机未装 Qt6/XCB | 安装发行版对应 `qt6` / `libxcb` 运行库；`icon.png` 可用于 `.desktop` 启动器 |
| `uploads.github.com` DNS 失败 / `ConnectionResetError` | 网络抖动 | 加代理隧道 + `Range` 断点续传 + 重试 5~15 次 |
| 本地目录改名报「因为它在使用中」 | shell 的当前工作目录在该目录内 | 将 shell `workdir` 设为父目录后再 `Rename-Item` |
| 中文输出乱码 | PowerShell 默认编码 | `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8` + `python -X utf8` |

---

## 6. 每次发布的核对清单

**发布前**
- [ ] `python -m compileall` 通过，双语 i18n 检查与无头 Qt 测试通过
- [ ] `README.md` / `readme_cn.md` 的下载表、runner 名称、图标说明与实际一致
- [ ] `docs/screenshot.png` 已随提交入库
- [ ] `git status` 干净，`dist/` 未被跟踪，仓库内无临时 PAT 或个人信息

**CI 期间**
- [ ] 三个 build job 全部 `success`（关注 macOS 是否长时间 `queued`）
- [ ] Artifacts 包含每平台二进制、对应图标、`tar.gz`

**发布后**
- [ ] Release 附件齐全（本次为 9 个），每个 `asset["size"]` 与 `asset["digest"]` 与 CI 产物一致
- [ ] Windows exe 首字节 `MZ` + PE x86_64；macOS `0xfeedfacf` + x86_64；Linux `\x7fELF` + 0x3e；`icon.icns` 头为 `icns`
- [ ] 实际下载一次 Windows 版并双击运行，确认「关于」弹窗中的作者与仓库链接可点
- [ ] GitHub About 语言与 README 一致，临时 PAT 已删除
