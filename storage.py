"""本地数据持久化：分组与项目索引。"""

from __future__ import annotations

import copy
import json
import os
import re
import shutil
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

APP_NAME = "GitHubIndexer"
DATA_VERSION = 1
MAX_NOTE_LEN = 200
RESERVED_GROUPS = ("全部", "全部项目", "未分组", "__ALL__")
REPO_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


def config_file() -> Path:
    """仅记录用户自定义的数据目录位置，本身不存项目数据。"""
    base = os.environ.get("APPDATA")
    return (Path(base) if base else Path.home() / ".github_indexer") / APP_NAME / "location.json"


def default_data_dir() -> Path:
    """默认放在 OneDrive 文档下、与「默认项目」平级的 GitHubIndexer 目录。"""
    if getattr(sys, "frozen", False):
        # 打包后的 exe 可能放在任意位置，仍固定写回 OneDrive 的同一份数据
        one_drive = os.environ.get("OneDrive")
        if one_drive:
            return Path(one_drive) / "文档" / APP_NAME
        return Path(r"C:\Users\msuns\OneDrive\文档") / APP_NAME
    # 源码：...\OneDrive\文档\默认项目\GitHubIndexer\storage.py
    return Path(__file__).resolve().parents[2] / APP_NAME


def data_dir() -> Path:
    override = os.environ.get("GITHUB_INDEXER_DATA")
    if override:
        return Path(override)
    cfg = config_file()
    if cfg.exists():
        try:
            cfg_data = json.loads(cfg.read_text(encoding="utf-8"))
            custom = cfg_data.get("data_dir") if isinstance(cfg_data, dict) else None
            if isinstance(custom, str) and custom and Path(custom).is_absolute():
                return Path(custom)
        except (OSError, ValueError, AttributeError):
            pass
    return default_data_dir()


def set_data_dir(path: Path) -> None:
    """记住用户指定的数据目录（供下次启动读取）。"""
    cfg = config_file()
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(
        json.dumps({"data_dir": str(path.resolve())}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def reset_data_dir() -> None:
    cfg = config_file()
    if cfg.exists():
        try:
            cfg.unlink()
        except OSError:
            pass


def data_file() -> Path:
    return data_dir() / "data.json"


def legacy_data_file() -> Path:
    base = os.environ.get("APPDATA")
    return Path(base) / APP_NAME / "data.json" if base else Path.home() / ".github_indexer" / "data.json"


def default_data() -> dict[str, Any]:
    return {
        "version": DATA_VERSION,
        "groups": [],
        "items": [],
        "settings": {
            "theme": "dark",
            "startup_refresh": False,
            "sidebar_visible": True,
            "current_group": "__ALL__",
        },
    }


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _safe_str(value: Any, limit: int = 200) -> str:
    if value is None:
        return ""
    return str(value).replace("\r", " ").replace("\n", " ").strip()[:limit]


def _sanitize_group(name: Any) -> str:
    if not isinstance(name, str):
        return ""
    cleaned = _safe_str(name, 60)
    if not cleaned or cleaned in RESERVED_GROUPS or cleaned.startswith("__"):
        return ""
    return cleaned


def _sanitize_item(entry: Any, valid_groups: set[str]) -> dict[str, Any] | None:
    """把任意脏数据整理成合法的条目，单条损坏不影响其他条目。"""
    if not isinstance(entry, dict):
        return None
    full_name = _safe_str(entry.get("full_name"), 200).strip("/")
    if not REPO_NAME_RE.match(full_name):
        return None
    item = new_item(full_name)
    group = _safe_str(entry.get("group"), 60)
    item["group"] = group if group in valid_groups else ""
    stars = entry.get("stars")
    if isinstance(stars, bool):
        stars = None
    elif isinstance(stars, int):
        stars = max(0, stars)
    elif isinstance(stars, (float, str)):
        try:
            stars = max(0, int(str(stars).strip()))
        except ValueError:
            stars = None
    else:
        stars = None
    item["stars"] = stars
    for key, limit in (
        ("version", 100), ("updated_at", 40), ("note", MAX_NOTE_LEN),
        ("pushed_at", 60), ("last_fetch", 60), ("version_checked_at", 60),
        ("fetch_error", 300),
    ):
        item[key] = _safe_str(entry.get(key), limit)
    etags = entry.get("etags")
    item["etags"] = (
        {str(k)[:40]: str(v)[:200] for k, v in list(etags.items())[:8]}
        if isinstance(etags, dict) else {}
    )
    return item


class Store:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or data_file()
        self.on_error: Callable[[str], None] | None = None
        self.last_error = ""
        self._migrate_legacy()
        self.data = self.load()

    def _migrate_legacy(self) -> None:
        """仅在首次使用默认 OneDrive 路径时迁移旧版 %APPDATA% 数据（保留旧文件作备份）。"""
        if self.path.exists() or config_file().exists():
            return
        legacy = legacy_data_file()
        if not legacy.exists():
            return
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(legacy, self.path)
        except OSError:
            pass

    def _backup_corrupt(self, content: bytes = b"") -> None:
        backup = self.path.with_suffix(".json.bak")
        try:
            backup.write_bytes(content or self.path.read_bytes())
        except OSError:
            pass

    def load(self) -> dict[str, Any]:
        if not self.path.exists():
            return default_data()
        raw_bytes = b""
        for attempt in range(2):
            try:
                raw_bytes = self.path.read_bytes()
                break
            except OSError as exc:
                if attempt == 0:
                    time.sleep(0.15)
                    continue
                self.last_error = f"读取数据失败：{exc}"
                if self.on_error:
                    self.on_error(self.last_error)
                return default_data()
        try:
            # utf-8-sig 兼容记事本等编辑器保存的 BOM 文件
            raw = json.loads(raw_bytes.decode("utf-8-sig"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._backup_corrupt(raw_bytes)
            return default_data()

        data = default_data()
        if isinstance(raw, list):
            # 奇葩场景：data.json 被替换成纯数组，尽量抢救其中的条目
            raw = {"items": raw}
        if not isinstance(raw, dict):
            self._backup_corrupt(raw_bytes)
            return data

        raw_groups = raw.get("groups", [])
        if isinstance(raw_groups, list):
            seen: set[str] = set()
            for g in raw_groups:
                cleaned = _sanitize_group(g)
                if cleaned and cleaned not in seen:
                    seen.add(cleaned)
                    data["groups"].append(cleaned)
        valid_groups = set(data["groups"])

        raw_items = raw.get("items", [])
        if isinstance(raw_items, list):
            seen_items: set[str] = set()
            for entry in raw_items:
                item = _sanitize_item(entry, valid_groups)
                if item and item["full_name"].lower() not in seen_items:
                    seen_items.add(item["full_name"].lower())
                    data["items"].append(item)

        settings = raw.get("settings", {})
        if isinstance(settings, dict):
            s = data["settings"]
            if settings.get("theme") in ("dark", "light"):
                s["theme"] = settings["theme"]
            for key in ("startup_refresh", "sidebar_visible"):
                if isinstance(settings.get(key), bool):
                    s[key] = settings[key]
            if isinstance(settings.get("current_group"), str):
                s["current_group"] = _safe_str(settings["current_group"], 60)
        return data

    def save(self) -> bool:
        """原子写入，遇到 OneDrive/杀软短暂锁文件时重试一次，失败仅提示不崩溃。"""
        tmp = None
        for attempt in range(2):
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".data-", suffix=".tmp")
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(self.data, f, ensure_ascii=False, indent=2)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp, self.path)
                tmp = None
                self.last_error = ""
                return True
            except OSError as exc:
                if tmp and os.path.exists(tmp):
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass
                    tmp = None
                if attempt == 0:
                    time.sleep(0.15)
                    continue
                self.last_error = f"保存数据失败：{exc}"
                if self.on_error:
                    self.on_error(self.last_error)
                return False
        return False

    @property
    def groups(self) -> list[str]:
        return self.data["groups"]

    @property
    def items(self) -> list[dict[str, Any]]:
        return self.data["items"]

    def settings(self, key: str, default: Any = None) -> Any:
        return self.data["settings"].get(key, default)

    def set_setting(self, key: str, value: Any) -> None:
        self.data["settings"][key] = value
        self.save()

    def add_group(self, name: str) -> bool:
        name = _sanitize_group(name)
        if not name or name in self.groups:
            return False
        self.groups.append(name)
        self.save()
        return True

    def rename_group(self, old: str, new: str) -> bool:
        new = _sanitize_group(new)
        if not new or new == old or new in self.groups:
            return False
        if old not in self.groups:
            return False
        idx = self.groups.index(old)
        self.groups[idx] = new
        for item in self.items:
            if item["group"] == old:
                item["group"] = new
        self.save()
        return True

    def remove_group(self, name: str) -> None:
        if name not in self.groups:
            return
        self.groups.remove(name)
        for item in self.items:
            if item["group"] == name:
                item["group"] = ""
        self.save()

    def find_item(self, full_name: str) -> dict[str, Any] | None:
        key = full_name.lower()
        for item in self.items:
            if item["full_name"].lower() == key:
                return item
        return None

    def add_item(self, full_name: str, group: str = "", note: str = "") -> dict[str, Any] | None:
        full_name = full_name.strip().strip("/")
        if self.find_item(full_name):
            return None
        item = new_item(full_name, group=group, note=note)
        self.items.append(item)
        self.save()
        return item

    def remove_items(self, full_names: set[str]) -> None:
        keys = {n.lower() for n in full_names}
        self.data["items"] = [i for i in self.items if i["full_name"].lower() not in keys]
        self.save()

    def export_csv(self, path: Path) -> None:
        import csv

        def safe(value: Any) -> str:
            text = "" if value is None else str(value)
            # 防止以 = + - @ 开头的简介被 Excel 当成公式执行
            return "'" + text if text and text[0] in ("=", "+", "-", "@", "\t", "\r") else text

        with path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["作者/项目名称", "GitHub地址", "分组", "Star", "当前版本", "更新日期", "简介"])
            for item in self.items:
                writer.writerow([
                    safe(item["full_name"]),
                    safe(f"https://github.com/{item['full_name']}"),
                    safe(item["group"] or "未分组"),
                    safe(item["stars"] if item["stars"] is not None else ""),
                    safe(item["version"]),
                    safe(item["updated_at"]),
                    safe(item["note"]),
                ])


def new_item(full_name: str, group: str = "", note: str = "") -> dict[str, Any]:
    return {
        "full_name": full_name,
        "group": group,
        "stars": None,
        "version": "",
        "updated_at": "",
        "note": note,
        "pushed_at": "",
        "etags": {},          # 条件请求缓存：repo / release / tags
        "version_checked_at": "",
        "last_fetch": "",
        "fetch_error": "",
    }


def clone_item(item: dict[str, Any]) -> dict[str, Any]:
    return copy.deepcopy(item)
