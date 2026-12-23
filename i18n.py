"""Interface localization (Simplified Chinese / English)."""

from __future__ import annotations

import locale
from typing import Any, Callable

from PyQt6.QtCore import QLocale, QObject, pyqtSignal

LANGS = ("zh", "en")
DEFAULT_LANG = "zh"

STRINGS: dict[str, dict[str, str]] = {
    "zh": {
        "app_title": "GitHub 项目索引",
        "app_error": "程序出错",
        "ok": "确定",
        "cancel": "取消",
        "close": "关闭",
        "yes": "是",
        "no": "否",
        "all_projects": "全部项目",
        "ungrouped": "未分组",
        "fetching": "抓取中…",
        "main_toolbar": "主工具栏",
        "columns": "作者/项目名称|Star|当前版本|更新日期|简介",
        "csv_headers": "作者/项目名称|GitHub地址|分组|Star|当前版本|更新日期|简介",

        # Toolbar
        "act_add": "＋ 添加项目",
        "tip_add": "添加 GitHub 仓库 (Ctrl+N)",
        "act_del": "－ 删除",
        "tip_del": "删除选中项目 (Delete)",
        "act_refresh": "↻ 刷新选中",
        "tip_refresh": "实时刷新选中项目 (F5)",
        "act_refresh_all": "↻ 刷新全部",
        "tip_refresh_all": "实时刷新全部项目 (Ctrl+F5)",
        "act_new_group": "▤ 新增分组",
        "tip_new_group": "新增分组 (Ctrl+Shift+N)",
        "act_sidebar": "◧ 分组栏",
        "tip_sidebar": "收起 / 展开左侧分组栏 (Ctrl+B)",
        "act_theme": "◐ 主题",
        "tip_theme": "切换深色 / 浅色主题",
        "act_lang": "🌐 中 / EN",
        "tip_lang": "切换界面语言：中文 / English",
        "more_btn": "☰ 更多",
        "search_placeholder": "搜索 作者/项目名称 或 简介…",
        "note_placeholder": "输入简介（建议 {soft} 字以内，最多 {max} 字）",
        "collapse_sidebar_tip": "收起分组栏 (Ctrl+B)",
        "expand_sidebar_tip": "展开分组栏 (Ctrl+B)",
        "sidebar_title": "分组",
        "btn_add_group": "新增",
        "tip_add_group": "新增分组",
        "btn_rename_group": "重命名",
        "tip_rename_group": "重命名当前分组",
        "btn_delete_group": "删除",
        "tip_delete_group": "删除当前分组",

        # More menu
        "menu_language": "语言 / Language",
        "menu_zh": "中文",
        "menu_en": "English",
        "act_startup_refresh": "启动时刷新过期数据（超过 24 小时）",
        "menu_export_csv": "导出 CSV…",
        "menu_open_data_dir": "打开数据目录…",
        "menu_logs": "抓取日志…",
        "menu_about": "关于",

        # AddProjectDialog
        "add_title": "添加 GitHub 项目",
        "repo_address": "仓库地址",
        "repo_placeholder": "owner/repo 或 https://github.com/owner/repo",
        "btn_read_clipboard": "读取剪贴板",
        "tip_read_clipboard": "重新从剪贴板识别仓库地址",
        "group_label": "所属分组",
        "add_tip": "添加后会立即从 GitHub 实时抓取 Star、当前版本与更新日期。",
        "clipboard_filled": "已从剪贴板自动填充：{repo}",
        "clipboard_no_repo": "剪贴板中未识别到 GitHub 仓库地址，可手动输入或粘贴完整链接。",
        "clipboard_empty": "剪贴板为空，可输入 owner/repo 或粘贴仓库链接。",

        # NoteEditDialog
        "edit_note_title": "编辑简介 · {full_name}",
        "note_counter": "{n} / 建议 {soft} 字，最多 {max} 字",
        "note_too_long_title": "超出长度",
        "note_too_long": "简介最多 {max} 个字符。",

        # DataDirDialog
        "data_dir_title": "数据存放目录",
        "data_dir_intro": "数据文件 data.json 保存在以下目录：",
        "btn_browse": "浏览…",
        "tip_browse": "选择其他文件夹",
        "btn_change_dir": "更改目录",
        "tip_change_dir": "把数据迁移到上方目录，并在下次启动时使用该位置",
        "dir_invalid_abs": "请输入完整的绝对路径（例如 {example}）；相对路径不会被当作数据目录。",
        "dir_is_file": "该路径指向一个文件而不是文件夹，请重新选择。",
        "dir_will_create": "「{target}」尚不存在：点「更改目录」会先创建该文件夹再迁移 data.json；点「确定」仅打开现有目录。",
        "dir_changed": "点「更改目录」迁移 data.json 并记住该位置；点「确定」直接打开上方目录。",
        "dir_same": "点「确定」在资源管理器中打开该目录；修改路径或点「浏览…」选择新目录后可启用「更改目录」。",
        "dir_picker_title": "选择数据存放目录",

        # LogDialog
        "log_title": "抓取日志",
        "log_empty": "暂无日志记录。",

        # MainWindow status
        "status_loaded": "已加载 {n} 个项目，双击「简介」可直接编辑",
        "api_unknown": "API 额度：未知",
        "api_remaining": "API 剩余 {remaining}/{limit}",
        "group_all_count": "全部项目  ({n})",
        "group_ungrouped_count": "未分组  ({n})",
        "group_count": "{name}  ({n})",
        "link_tooltip": "点击打开 {url}",
        "fetch_error_tooltip": "上次抓取失败：{error}",
        "note_cell_tooltip": "双击编辑简介",
        "status_note_saved": "已保存「{name}」的简介（{n} 字）",
        "status_group_added": "已新增分组「{name}」",
        "status_queued": "当前正在抓取，已将 {n} 项加入队列",
        "status_fetching_count": "正在从 GitHub 抓取 {n} 个项目…",
        "status_progress": "正在抓取 ({done}/{total})：{name}",
        "status_fetch_done": "刷新完成 · 共 {n} 个项目",
        "status_fetch_failed": "抓取失败 {name}：{message}",
        "status_selection": "已选 {n} 项：{name}{suffix}",
        "status_selection_suffix": "｜简介 {n} 字",
        "status_exported": "已导出到 {path}",
        "status_data_dir_changed": "数据目录已改为：{path}",
        "status_deleted": "已删除 {n} 个项目",

        # Groups
        "dlg_new_group": "新增分组",
        "prompt_group_name": "分组名称：",
        "dlg_cannot_add_group": "无法新增",
        "err_group_invalid": "分组名称为空、重复或与系统分组冲突。",
        "dlg_rename_group": "重命名分组",
        "prompt_new_name": "新名称：",
        "dlg_cannot_rename": "无法重命名",
        "err_rename_invalid": "新名称为空、重复或与系统分组冲突。",
        "info_select_custom_group": "请先在左侧选中一个自定义分组。",
        "dlg_delete_group": "删除分组",
        "confirm_delete_group": "确定删除分组「{name}」吗？",
        "confirm_delete_group_moves": "其中的 {n} 个项目将移至「未分组」，不会被删除。",

        # Table context menu
        "ctx_open_repo": "打开 GitHub 仓库",
        "ctx_refresh_item": "刷新此项目",
        "ctx_edit_note": "编辑简介…",
        "ctx_move_to_group": "移动到分组",
        "ctx_delete_selected": "删除选中（{n} 项）",
        "ctx_add_project": "添加项目…",

        # Project add/delete
        "dlg_invalid_address": "地址格式不正确",
        "err_invalid_address": "请输入 owner/repo 或 GitHub 仓库链接。",
        "dlg_exists": "项目已存在",
        "confirm_update_existing": "「{name}」该项目已存在，是否更新该条目？\n更新后会归入「{group}」并重新抓取实时数据，已编辑的简介会保留。",
        "dlg_delete_project": "删除项目",
        "confirm_delete_projects": "确定从索引中删除选中的 {n} 个项目吗？\n（不会删除 GitHub 上的仓库）",

        # Fetch
        "dlg_refresh_all": "刷新全部",
        "confirm_refresh_all": "即将检查 {n} 个仓库。未变化的仓库只发 1 次条件请求；\n匿名 API 额度为 60 次/小时，额度不足时会自动跳过并提示。\n是否继续？",

        # CSV / Data directory / About
        "dlg_export_csv": "导出 CSV",
        "csv_filter": "CSV 文件 (*.csv)",
        "dlg_export_failed": "导出失败",
        "dlg_busy": "正在抓取",
        "err_busy_change_dir": "请等待当前抓取完成后再更改数据目录。",
        "dlg_invalid_dir": "目录无效",
        "err_invalid_dir": "请输入有效的目录路径。",
        "dlg_dir_not_exists": "目录不存在",
        "err_dir_not_exists": "目录不存在或不是文件夹：{target}\n若要新建目录，请点「更改目录」。",
        "dlg_path_invalid": "路径无效",
        "err_path_is_file": "「{target}」是文件而不是文件夹。",
        "dlg_create_dir": "创建目录",
        "confirm_create_dir": "「{target}」不存在，是否创建该目录并把 data.json 迁移过去？",
        "dlg_target_has_data": "目标目录已有数据文件",
        "confirm_overwrite_data": "「{dest}」已存在。是否用当前数据覆盖它？\n选择「否」将直接加载目标目录中的现有数据。",
        "dlg_change_dir_failed": "更改目录失败",
        "dlg_about_title": "关于 GitHub 项目索引",
        "about_text": (
            "<b>GitHub 项目索引 v1.0</b><br><br>"
            "作者：<a href=\"https://github.com/microskynet\">microskynet</a>　·　"
            "仓库：<a href=\"https://github.com/microskynet/GitHubIndexer\">"
            "github.com/microskynet/GitHubIndexer</a><br><br>"
            "• 左侧分组可随时新增 / 重命名 / 删除<br>"
            "• 点击「作者/项目名称」直达 GitHub 仓库<br>"
            "• Star、当前版本（Release 优先，回退 Tag）、更新日期（最后推送）实时抓取<br>"
            "• 双击「简介」直接编辑，搜索框可检索项目名与简介<br>"
            "• 支持中文 / English 界面切换，数据保存在本地 JSON 文件<br>"
            "• 可在「更多 → 打开数据目录」中打开或更改数据位置"
        ),

        # Errors
        "err_cancelled": "已取消",
        "err_rate_exhausted": "GitHub API 额度已用完，预计 {reset_time} 恢复",
        "err_rate_limited": "GitHub API 请求被限流，请稍后再试",
        "err_not_found": "仓库不存在，或无可用 Release/Tag",
        "err_http": "GitHub 返回 HTTP {status}",
        "err_network": "网络错误：{reason}",
        "err_parse": "响应解析失败：{detail}",
        "err_fetch_exception": "抓取异常：{detail}",
        "err_quota_low": "匿名 API 额度即将用尽，剩余项目已跳过，请稍后刷新",
        "err_read_failed": "读取数据失败：{detail}",
        "err_save_failed": "保存数据失败：{detail}",
        "err_open_browser": "无法打开浏览器",
        "err_open_link": "无法打开链接：{url}",
        "system_label": "系统",
    },
    "en": {
        "app_title": "GitHubIndexer",
        "app_error": "Application Error",
        "ok": "OK",
        "cancel": "Cancel",
        "close": "Close",
        "yes": "Yes",
        "no": "No",
        "all_projects": "All Projects",
        "ungrouped": "Ungrouped",
        "fetching": "Fetching…",
        "main_toolbar": "Main Toolbar",
        "columns": "Owner / Repo|Stars|Latest Version|Updated|Note",
        "csv_headers": "Owner / Repo|GitHub URL|Group|Stars|Latest Version|Updated|Note",

        # Toolbar
        "act_add": "+ Add Repo",
        "tip_add": "Add a GitHub repository (Ctrl+N)",
        "act_del": "− Delete",
        "tip_del": "Delete selected items (Delete)",
        "act_refresh": "↻ Refresh Selected",
        "tip_refresh": "Refresh selected items from GitHub (F5)",
        "act_refresh_all": "↻ Refresh All",
        "tip_refresh_all": "Refresh all items from GitHub (Ctrl+F5)",
        "act_new_group": "▤ New Group",
        "tip_new_group": "Add a new group (Ctrl+Shift+N)",
        "act_sidebar": "◧ Groups",
        "tip_sidebar": "Hide / show the group sidebar (Ctrl+B)",
        "act_theme": "◐ Theme",
        "tip_theme": "Toggle dark / light theme",
        "act_lang": "🌐 中 / EN",
        "tip_lang": "Switch interface language: 中文 / English",
        "more_btn": "☰ More",
        "search_placeholder": "Search repos, versions, or notes…",
        "note_placeholder": "Enter a note (recommended ≤ {soft} chars, max {max})",
        "collapse_sidebar_tip": "Collapse group sidebar (Ctrl+B)",
        "expand_sidebar_tip": "Expand group sidebar (Ctrl+B)",
        "sidebar_title": "Groups",
        "btn_add_group": "Add",
        "tip_add_group": "Add a group",
        "btn_rename_group": "Rename",
        "tip_rename_group": "Rename the selected group",
        "btn_delete_group": "Delete",
        "tip_delete_group": "Delete the selected group",

        # More menu
        "menu_language": "Language / 语言",
        "menu_zh": "中文 (Chinese)",
        "menu_en": "English",
        "act_startup_refresh": "Refresh stale data on startup (older than 24h)",
        "menu_export_csv": "Export CSV…",
        "menu_open_data_dir": "Open Data Directory…",
        "menu_logs": "Fetch Log…",
        "menu_about": "About",

        # AddProjectDialog
        "add_title": "Add GitHub Repository",
        "repo_address": "Repository",
        "repo_placeholder": "owner/repo or https://github.com/owner/repo",
        "btn_read_clipboard": "From Clipboard",
        "tip_read_clipboard": "Detect repository address from clipboard again",
        "group_label": "Group",
        "add_tip": "Stars, latest version, and update date will be fetched from GitHub right after adding.",
        "clipboard_filled": "Auto-filled from clipboard: {repo}",
        "clipboard_no_repo": "No GitHub repository found in clipboard. Enter or paste a link manually.",
        "clipboard_empty": "Clipboard is empty. Enter owner/repo or paste a repository URL.",

        # NoteEditDialog
        "edit_note_title": "Edit Note · {full_name}",
        "note_counter": "{n} / recommended ≤ {soft} chars, max {max}",
        "note_too_long_title": "Note Too Long",
        "note_too_long": "A note can contain at most {max} characters.",

        # DataDirDialog
        "data_dir_title": "Data Directory",
        "data_dir_intro": "Your data.json file is stored in this directory:",
        "btn_browse": "Browse…",
        "tip_browse": "Choose another folder",
        "btn_change_dir": "Change Directory",
        "tip_change_dir": "Migrate data to the folder above and remember it for next launch",
        "dir_invalid_abs": "Enter an absolute path (e.g. {example}); relative paths are not accepted.",
        "dir_is_file": "This path points to a file, not a folder. Choose again.",
        "dir_will_create": "\"{target}\" does not exist: \"Change Directory\" creates it and migrates data.json; \"OK\" only opens an existing folder.",
        "dir_changed": "Click \"Change Directory\" to migrate data.json and remember this location; \"OK\" opens the folder above.",
        "dir_same": "Click \"OK\" to open this folder; edit the path or click \"Browse…\" to enable \"Change Directory\".",
        "dir_picker_title": "Choose Data Directory",

        # LogDialog
        "log_title": "Fetch Log",
        "log_empty": "No log entries yet.",

        # MainWindow status
        "status_loaded": "Loaded {n} items — double-click a Note cell to edit",
        "api_unknown": "API quota: unknown",
        "api_remaining": "API {remaining}/{limit} remaining",
        "group_all_count": "All Projects  ({n})",
        "group_ungrouped_count": "Ungrouped  ({n})",
        "group_count": "{name}  ({n})",
        "link_tooltip": "Click to open {url}",
        "fetch_error_tooltip": "Last fetch failed: {error}",
        "note_cell_tooltip": "Double-click to edit note",
        "status_note_saved": "Saved note for {name} ({n} chars)",
        "status_group_added": "Added group \"{name}\"",
        "status_queued": "Fetch in progress — queued {n} items",
        "status_fetching_count": "Fetching {n} items from GitHub…",
        "status_progress": "Fetching ({done}/{total}): {name}",
        "status_fetch_done": "Refresh complete · {n} items in total",
        "status_fetch_failed": "Fetch failed for {name}: {message}",
        "status_selection": "Selected {n}: {name}{suffix}",
        "status_selection_suffix": " | Note {n} chars",
        "status_exported": "Exported to {path}",
        "status_data_dir_changed": "Data directory changed to: {path}",
        "status_deleted": "Deleted {n} items",

        # Groups
        "dlg_new_group": "New Group",
        "prompt_group_name": "Group name:",
        "dlg_cannot_add_group": "Cannot Add Group",
        "err_group_invalid": "The group name is empty, duplicate, or conflicts with a built-in group.",
        "dlg_rename_group": "Rename Group",
        "prompt_new_name": "New name:",
        "dlg_cannot_rename": "Cannot Rename",
        "err_rename_invalid": "The new name is empty, duplicate, or conflicts with a built-in group.",
        "info_select_custom_group": "Select a custom group in the sidebar first.",
        "dlg_delete_group": "Delete Group",
        "confirm_delete_group": "Delete group \"{name}\"?",
        "confirm_delete_group_moves": "Its {n} items will be moved to \"Ungrouped\" and will not be deleted.",

        # Table context menu
        "ctx_open_repo": "Open GitHub Repository",
        "ctx_refresh_item": "Refresh This Item",
        "ctx_edit_note": "Edit Note…",
        "ctx_move_to_group": "Move to Group",
        "ctx_delete_selected": "Delete Selected ({n})",
        "ctx_add_project": "Add Repo…",

        # Project add/delete
        "dlg_invalid_address": "Invalid Repository Address",
        "err_invalid_address": "Enter owner/repo or a GitHub repository URL.",
        "dlg_exists": "Repository Already Exists",
        "confirm_update_existing": "\"{name}\" is already in your index. Update it?\nIt will be moved to \"{group}\" and refreshed; your edited note will be preserved.",
        "dlg_delete_project": "Delete Items",
        "confirm_delete_projects": "Remove {n} selected items from your index?\n(The GitHub repositories themselves will not be deleted.)",

        # Fetch
        "dlg_refresh_all": "Refresh All",
        "confirm_refresh_all": "This will check {n} repositories. Unchanged repos use one conditional request;\nthe unauthenticated API quota is 60 requests/hour and low quota is handled automatically.\nContinue?",

        # CSV / Data directory / About
        "dlg_export_csv": "Export CSV",
        "csv_filter": "CSV files (*.csv)",
        "dlg_export_failed": "Export Failed",
        "dlg_busy": "Fetch in Progress",
        "err_busy_change_dir": "Wait for the current fetch to finish before changing the data directory.",
        "dlg_invalid_dir": "Invalid Directory",
        "err_invalid_dir": "Enter a valid directory path.",
        "dlg_dir_not_exists": "Directory Not Found",
        "err_dir_not_exists": "Not a folder or does not exist: {target}\nUse \"Change Directory\" to create it.",
        "dlg_path_invalid": "Invalid Path",
        "err_path_is_file": "\"{target}\" is a file, not a folder.",
        "dlg_create_dir": "Create Directory",
        "confirm_create_dir": "\"{target}\" does not exist. Create it and migrate data.json there?",
        "dlg_target_has_data": "Destination Already Has Data",
        "confirm_overwrite_data": "\"{dest}\" already exists. Overwrite it with current data?\nChoose \"No\" to load the existing data there instead.",
        "dlg_change_dir_failed": "Failed to Change Directory",
        "dlg_about_title": "About GitHubIndexer",
        "about_text": (
            "<b>GitHubIndexer v1.0</b><br><br>"
            "Author: <a href=\"https://github.com/microskynet\">microskynet</a>　·　"
            "Repository: <a href=\"https://github.com/microskynet/GitHubIndexer\">"
            "github.com/microskynet/GitHubIndexer</a><br><br>"
            "• Add, rename, and delete groups in the sidebar<br>"
            "• Click Owner / Repo to open the repository on GitHub<br>"
            "• Stars, latest version (Release first, then Tag), and push date are fetched live<br>"
            "• Double-click a Note cell to edit; the search box filters repos and notes<br>"
            "• Switch between 中文 / English at any time; data is stored in a local JSON file<br>"
            "• Use More → Open Data Directory to view or relocate your data"
        ),

        # Errors
        "err_cancelled": "Cancelled",
        "err_rate_exhausted": "GitHub API rate limit exhausted; resets around {reset_time}",
        "err_rate_limited": "GitHub API rate limited; try again later",
        "err_not_found": "Repository not found, or no Release/Tag available",
        "err_http": "GitHub returned HTTP {status}",
        "err_network": "Network error: {reason}",
        "err_parse": "Failed to parse response: {detail}",
        "err_fetch_exception": "Fetch error: {detail}",
        "err_quota_low": "Unauthenticated API quota almost exhausted; remaining items skipped. Refresh later.",
        "err_read_failed": "Failed to read data: {detail}",
        "err_save_failed": "Failed to save data: {detail}",
        "err_open_browser": "Cannot Open Browser",
        "err_open_link": "Could not open link: {url}",
        "system_label": "System",
    },
}


class _LanguageNotifier(QObject):
    changed = pyqtSignal(str)


_notifier = _LanguageNotifier()
_lang = DEFAULT_LANG


def system_language() -> str:
    """Detect the user's system language; default to English if unavailable."""
    try:
        return "zh" if QLocale.system().language() == QLocale.Language.Chinese else "en"
    except Exception:  # noqa: BLE001
        loc = locale.getlocale()[0] or ""
        return "zh" if loc.lower().startswith("zh") else "en"


def language() -> str:
    return _lang


def set_language(lang: str, notify: bool = True) -> None:
    global _lang
    lang = lang if lang in LANGS else DEFAULT_LANG
    if _lang == lang:
        return
    _lang = lang
    if notify:
        _notifier.changed.emit(lang)


def on_language_changed(callback: Callable[[str], None]) -> None:
    _notifier.changed.connect(callback)


def t(key: str, **kwargs: Any) -> str:
    text = STRINGS.get(_lang, {}).get(key)
    if text is None:
        text = STRINGS[DEFAULT_LANG].get(key, key)
    return text.format(**kwargs) if kwargs else text


def t_list(key: str) -> list[str]:
    """Return a pipe-separated translation entry as a list."""
    return t(key).split("|")
