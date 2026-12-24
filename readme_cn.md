# GitHubIndexer

> **语言 / Language：** 中文 ｜ [English](README.md)

[![Build & Release](https://github.com/microskynet/GitHubIndexer/actions/workflows/release.yml/badge.svg)](https://github.com/microskynet/GitHubIndexer/actions/workflows/release.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![平台](https://img.shields.io/badge/平台-Windows%20%7C%20macOS%20%7C%20Linux-blue)](readme_cn.md)

一个跨平台桌面工具，像 Excel 表格一样整理你关注的 GitHub 仓库，分组管理、实时抓取、简介自由编辑。支持 Windows、macOS、Linux 三平台独立打包发布。

![GitHubIndexer 运行截图](docs/screenshot.png)

## 下载与运行

预编译版本发布在 [Releases](https://github.com/microskynet/GitHubIndexer/releases) 页面，由 GitHub Actions 在推送 `v*` 标签时自动为三个平台构建：

| 平台 | 文件名 | 运行方式 |
| --- | --- | --- |
| Windows (x86_64) | `GitHubIndexer-windows.exe`（另附 `.tar.gz`，含 `icon.ico`） | 双击 `.exe` 即可运行；无控制台窗口、内嵌应用图标，可直接放到桌面或开始菜单（未签名程序可能触发 SmartScreen 提示） |
| macOS (x86_64) | `GitHubIndexer-macos`（另附 `.tar.gz`，含 `icon.icns`） | 执行 `chmod +x GitHubIndexer-macos` 后运行；构建于 `macos-15-intel`（Intel）并内嵌 macOS 标准 `.icns` 图标，Apple Silicon 可通过 Rosetta 2 运行；若被 Gatekeeper 拦截，可执行 `xattr -d com.apple.quarantine GitHubIndexer-macos` |
| Linux (x86_64) | `GitHubIndexer-linux`（另附 `.tar.gz`，含 `icon.png`） | 执行 `chmod +x GitHubIndexer-linux` 后在桌面环境（X11/Wayland）中运行；随包附 512×512 `icon.png`，可用于 `.desktop` 启动器或 AppImage；若提示缺少 Qt 运行库，请安装发行版对应的 Qt6/XCB 包 |

## 从源码运行与打包

需要 Python 3.13 与图形桌面环境：

```bash
pip install PyQt6 pyinstaller
python main.py          # 直接运行源码
```

使用 PyInstaller 打包为单文件、无控制台窗口的可执行程序：

- **Windows**：双击 `build.bat`，或在命令提示符 / PowerShell 中执行 `pyinstaller --noconfirm --onefile --windowed --icon icon.ico --name GitHubIndexer main.py`，生成 `dist\GitHubIndexer.exe`
- **macOS**：执行 `pyinstaller --noconfirm --onefile --windowed --icon icon.icns --name GitHubIndexer main.py`（使用 macOS 标准 `.icns` 图标）
- **Linux**：执行 `pyinstaller --noconfirm --onefile --windowed --name GitHubIndexer main.py`（ELF 可执行文件不内嵌图标，随包提供 `icon.png` 供桌面启动器使用）

三种图标格式（`icon.ico`、`icon.icns`、`icon.png`）均由同一套绘制代码生成，运行 `python make_icon.py` 即可重新生成。

CI 工作流 [`.github/workflows/release.yml`](.github/workflows/release.yml) 会在 `windows-latest`、`macos-15-intel`、`ubuntu-latest` 上执行相同的构建，并将各平台可执行文件与 `.tar.gz` 压缩包一并发布到 GitHub Release；也支持手动触发。

## 功能

| 栏位 | 说明 |
| --- | --- |
| 作者/项目名称 | 可点击的链接，单击打开默认浏览器直达 `https://github.com/作者/项目` |
| Star | 从 GitHub API 实时抓取，按数字排序 |
| 当前版本 | 最新 Release 标签；无 Release 时回退最新 Tag；都没有显示 `—` |
| 更新日期 | 仓库最后推送时间（`pushed_at`），按本地日期 `YYYY-MM-DD` 显示 |
| 简介 | 首次添加时自动带入 GitHub 仓库描述，之后完全由你编辑（建议约 100 字，上限 200 字）；双击单元格直接编辑，右键可打开大输入框 |

- **分组**：左侧可收起的分组栏，可用工具栏「◧ 分组栏」或 `Ctrl+B` 向左收起 / 向右展开，收起后点击左边缘窄条亦可展开；左侧分组栏与右侧表格之间分割线上的「◂」也可收起分组栏，收起后左边缘的「▸」可再次展开。开关状态与当前激活分组均会在下次启动时恢复。可随时「新增 / 重命名 / 删除」分组，每个项目归属一个分组，可在表格右键「移动到分组」，删除分组时其中的项目会安全移至「未分组」。
- **搜索**：顶部搜索框实时过滤当前分组内的项目名、版本与简介。
- **添加/删除**：`＋ 添加项目` 打开时自动读取剪贴板并识别 `owner/repo`、`github.com/owner/repo` 或任意文本中的完整 GitHub 仓库链接；所属分组默认是当前激活的分组，添加后立即实时刷新该条数据；若项目已存在会询问「该项目已存在，是否更新该条目？」，确认后按弹窗所选分组更新并重新抓取，保留已编辑的简介；选中行按 `Delete` 删除索引条目（不会动 GitHub 仓库）。
- **刷新**：`F5` 刷新选中，`Ctrl+F5` 刷新全部，行右键可单独刷新；后台线程顺序请求，支持 ETag 条件请求，额度不足会自动跳过并提示。
- **中英文界面**：工具栏 `🌐 中 / EN` 按钮或「更多 → 语言 / Language」可随时切换中文 / English；首次启动自动匹配系统语言，并记住你的选择。菜单、弹窗、提示、状态栏、错误信息与 CSV 表头均随当前语言变化。
- **主题与数据**：工具栏可切换深色/浅色；「更多」菜单可导出 CSV、打开数据目录…、查看抓取日志、开启启动时自动刷新过期数据。
- **健壮性**：同时只允许一个实例（重复启动会激活已有窗口，避免多进程抢写同一份数据）；数据损坏时自动备份并逐条抢救合法条目，兼容带 BOM 的 JSON，遇到云盘同步/杀软短暂锁文件会重试并提示；抓取途中新增或刷新会排队执行，编辑简介时后台刷新不会打断输入；网络卡死时也能正常关闭窗口。

## 数据存储

数据以本地 `data.json` 保存，采用原子写入；文件损坏时会自动备份为 `data.json.bak` 并尽量保留仍可解析的条目。默认目录按操作系统自动选择：

| 平台 | 默认数据目录 |
| --- | --- |
| Windows | `%OneDrive%\Documents\GitHubIndexer`（无 OneDrive 时为用户目录下的 `Documents\GitHubIndexer` 或 `GitHubIndexer`） |
| macOS | `~/Library/Application Support/GitHubIndexer` |
| Linux / 其他 | `$XDG_DATA_HOME/GitHubIndexer`（默认 `~/.local/share/GitHubIndexer`） |

首次运行时会自动把旧版 Windows 位置（`%APPDATA%\GitHubIndexer\data.json` 或 OneDrive 文档目录）的数据复制过来，旧文件保留作备份。通过「更多 → 打开数据目录…」可打开数据所在文件夹，或输入 / 选择其他文件夹后点「更改目录」把数据迁过去，位置会记住在各平台配置目录的 `location.json` 中（Windows `%APPDATA%\GitHubIndexer\`、macOS `~/Library/Application Support/GitHubIndexer/`、Linux `$XDG_CONFIG_HOME/GitHubIndexer/`）；也可以通过环境变量 `GITHUB_INDEXER_DATA` 指定数据目录。CSV 导出会转义以 `= + - @` 开头的文本，防止 Excel 公式注入。

## API 额度说明

程序使用 GitHub 未认证 REST API（每小时 60 次请求），无需 Token。状态栏会显示剩余额度。未变化的仓库只发 1 次条件请求，版本信息在仓库未变动且 7 天内查过时不会重复请求，因此日常刷新很省额度。若确实需要更高额度，可在 GitHub 设置中生成只读 Token 并自行扩展 `github_api.py` 的请求头。

## 文件结构

- `main.py` — 程序入口与单实例控制
- `ui.py` — 主窗口、分组树、表格、对话框与样式
- `github_api.py` — GitHub API 客户端与后台抓取线程
- `storage.py` — JSON 持久化、跨平台数据路径与分组/条目管理
- `i18n.py` — 中英文词条与运行时语言切换
- `make_icon.py` / `icon.ico`、`icon.icns`、`icon.png` — 图标生成脚本与三平台图标（Windows / macOS / Linux）
- `docs/screenshot.png` — 应用运行截图
- `build.bat` — Windows PyInstaller 打包脚本
- `GitHubIndexer.spec` — PyInstaller 配置文件
- `.github/workflows/release.yml` — 跨平台构建与发布工作流

## 许可协议

本项目采用 [MIT 许可协议](LICENSE)，可自由使用、修改与分发。

---

**中文** ｜ [English](README.md)
