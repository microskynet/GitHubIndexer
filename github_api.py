"""GitHub REST API live fetching in a background thread, with ETag conditional requests."""

from __future__ import annotations

import json
import re
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from PyQt6.QtCore import QObject, QThread, pyqtSignal, pyqtSlot

from i18n import t

API_ROOT = "https://api.github.com"
USER_AGENT = "GitHubIndexer/1.0 (cross-platform desktop tool)"
TIMEOUT = 15
REPO_NAME_RE = re.compile(r"^([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)$")


@dataclass
class FetchJob:
    full_name: str
    etags: dict[str, str] = field(default_factory=dict)
    pushed_at: str = ""
    version: str = ""
    version_checked_at: str = ""
    force_version: bool = False


class ApiError(Exception):
    def __init__(
        self, message: str = "", status: int = 0, headers: Any = None,
        key: str = "", **params: Any,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.headers = headers or {}
        self.key = key
        self.params = params

    def text(self) -> str:
        return t(self.key, status=self.status, **self.params) if self.key else str(self)


def parse_repo_input(text: str) -> str | None:
    """接受 owner/repo、github.com/owner/repo 或完整仓库 URL，返回 owner/repo。"""
    text = text.strip()
    if not text:
        return None
    text = re.sub(r"^https?://", "", text, flags=re.IGNORECASE)
    text = re.sub(r"^www\.", "", text, flags=re.IGNORECASE)
    parts = [p for p in text.strip("/").split("/") if p]
    if parts and parts[0].lower() == "github.com":
        parts = parts[1:]
    if len(parts) < 2:
        return None
    owner, repo = parts[0], parts[1]
    if repo.endswith(".git"):
        repo = repo[:-4]
    full = f"{owner}/{repo}"
    return full if REPO_NAME_RE.match(full) else None


GITHUB_RESERVED_PATHS = {
    "orgs", "topics", "marketplace", "sponsors", "settings", "search", "login",
    "signup", "features", "pricing", "explore", "notifications", "pulls", "issues",
    "apps", "collections", "events", "about", "enterprise", "security", "contact",
    "site", "account", "codespaces", "discussions",
}


def extract_repo_input(text: str) -> str | None:
    """从整段剪贴板文本中取出仓库地址：先整体解析，再从中截取 github.com/owner/repo。"""
    direct = parse_repo_input(text)
    if direct:
        owner = direct.split("/", 1)[0].lower()
        return None if owner in GITHUB_RESERVED_PATHS else direct
    match = re.search(
        r"(?:https?://)?(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)",
        text,
        flags=re.IGNORECASE,
    )
    if not match:
        return None
    owner = match.group(1)
    repo = match.group(2).rstrip(".")
    if repo.lower().endswith(".git"):
        repo = repo[:-4]
    if owner.lower() in GITHUB_RESERVED_PATHS or not repo:
        return None
    full = f"{owner}/{repo}"
    return full if REPO_NAME_RE.match(full) else None


def _rate_limit_headers(headers: Any) -> tuple[int | None, int | None, int | None]:
    try:
        remaining = int(headers.get("X-RateLimit-Remaining", -1))
        limit = int(headers.get("X-RateLimit-Limit", -1))
        reset = int(headers.get("X-RateLimit-Reset", -1))
    except (TypeError, ValueError):
        return None, None, None
    return (
        remaining if remaining >= 0 else None,
        limit if limit >= 0 else None,
        reset if reset >= 0 else None,
    )


def _request(path: str, etag: str = "", cancel: threading.Event | None = None) -> tuple[int, Any, Any]:
    if cancel is not None and cancel.is_set():
        raise ApiError(key="err_cancelled")
    url = f"{API_ROOT}{path}"
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if etag:
        headers["If-None-Match"] = etag
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            data = json.loads(body) if body.strip() else None
            return resp.status, data, resp.headers
    except urllib.error.HTTPError as exc:
        headers_out = exc.headers
        if exc.code == 304:
            return 304, None, headers_out
        detail = ""
        try:
            err = json.loads(exc.read().decode("utf-8", errors="replace"))
            detail = str(err.get("message", ""))
        except Exception:
            pass
        if exc.code in (403, 429):
            remaining, _, reset = _rate_limit_headers(headers_out)
            if remaining == 0 and reset:
                reset_time = datetime.fromtimestamp(reset).strftime("%H:%M")
                raise ApiError(
                    t("err_rate_exhausted", reset_time=reset_time), exc.code, headers_out
                ) from exc
            raise ApiError(
                detail or t("err_rate_limited"), exc.code, headers_out,
                key="" if detail else "err_rate_limited",
            ) from exc
        if exc.code == 404:
            raise ApiError("", 404, headers_out, key="err_not_found") from exc
        raise ApiError("", exc.code, headers_out, key="err_http", status=exc.code) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ApiError(
            "", key="err_network",
            reason=exc.reason if hasattr(exc, "reason") else exc,
        ) from exc
    except json.JSONDecodeError as exc:
        raise ApiError("", key="err_parse", detail=str(exc)) from exc


def _need_version_check(job: FetchJob, repo_updated: bool, now_ts: float) -> bool:
    if job.force_version or not job.version:
        return True
    if not job.version_checked_at:
        return True
    try:
        checked = datetime.fromisoformat(job.version_checked_at.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return True
    if now_ts - checked > 7 * 86400:
        return True
    # 仓库数据变化时复查版本；304 未变化且近期查过则跳过
    return repo_updated


def fetch_one(job: FetchJob, cancel: threading.Event | None = None) -> dict[str, Any]:
    """抓取单个仓库，返回用于更新本地条目的补丁字典。"""
    full_name = job.full_name
    etags = dict(job.etags)
    patch: dict[str, Any] = {"full_name": full_name, "etags": etags}

    status, repo, headers = _request(f"/repos/{full_name}", etags.get("repo", ""), cancel)
    remaining, limit, reset = _rate_limit_headers(headers)
    patch["rate"] = (remaining, limit, reset)
    repo_updated = status != 304
    if status == 200 and isinstance(repo, dict):
        stars = repo.get("stargazers_count")
        patch["stars"] = stars if isinstance(stars, int) and not isinstance(stars, bool) else None
        patch["pushed_at"] = str(repo.get("pushed_at") or "")[:60]
        if patch["pushed_at"]:
            try:
                dt = datetime.fromisoformat(patch["pushed_at"].replace("Z", "+00:00")).astimezone()
                patch["updated_at"] = dt.strftime("%Y-%m-%d")
            except ValueError:
                pass
        if repo.get("description"):
            patch["description"] = str(repo["description"]).strip()[:200]
        canonical = str(repo.get("full_name") or "")
        if REPO_NAME_RE.match(canonical):
            patch["full_name"] = canonical
        if headers.get("ETag"):
            etags["repo"] = headers["ETag"]

    now_ts = time.time()
    if _need_version_check(job, repo_updated, now_ts):
        try:
            r_status, rel, r_headers = _request(
                f"/repos/{full_name}/releases/latest", etags.get("release", ""), cancel
            )
            patch["rate"] = _rate_limit_headers(r_headers)
            if r_status == 200 and isinstance(rel, dict) and rel.get("tag_name"):
                patch["version"] = str(rel["tag_name"])[:100]
                if r_headers.get("ETag"):
                    etags["release"] = r_headers["ETag"]
                etags.pop("tags", None)
                patch["version_checked_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            elif r_status == 304 and job.version:
                patch["version"] = job.version
                patch["version_checked_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
            else:
                raise ApiError("no release", 404)
        except ApiError as exc:
            if exc.status not in (404, 304):
                raise
            # 没有 Release 时回退到最新 Tag
            try:
                t_status, tags, t_headers = _request(
                    f"/repos/{full_name}/tags?per_page=1", etags.get("tags", ""), cancel
                )
                patch["rate"] = _rate_limit_headers(t_headers)
                first_tag = tags[0] if isinstance(tags, list) and tags and isinstance(tags[0], dict) else None
                if t_status == 200 and first_tag and first_tag.get("name"):
                    patch["version"] = str(first_tag["name"])[:100]
                    if t_headers.get("ETag"):
                        etags["tags"] = t_headers["ETag"]
                    etags.pop("release", None)
                    patch["version_checked_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
                elif t_status == 304 and job.version:
                    patch["version"] = job.version
                    patch["version_checked_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
                else:
                    patch["version"] = job.version  # 保留旧值，无标签则留空
            except ApiError as tag_exc:
                if tag_exc.status not in (404, 304):
                    raise

    patch["etags"] = etags
    patch["last_fetch"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    patch["fetch_error"] = ""
    return patch


class FetchWorker(QObject):
    """在 QThread 中顺序处理抓取任务，避免并发打爆匿名 API 额度。"""

    fetched = pyqtSignal(dict)
    failed = pyqtSignal(str, str)
    rate_limit = pyqtSignal(int, int, int)
    progress = pyqtSignal(int, int, str)
    batch_done = pyqtSignal()

    def __init__(self) -> None:
        super().__init__()
        self._cancel = threading.Event()

    def cancel(self) -> None:
        self._cancel.set()

    @pyqtSlot(list)
    def fetch_batch(self, jobs: list[dict[str, Any]]) -> None:
        self._cancel.clear()
        total = len(jobs)
        for idx, raw in enumerate(jobs, start=1):
            if self._cancel.is_set():
                break
            job = FetchJob(**raw)
            self.progress.emit(idx, total, job.full_name)
            try:
                patch = fetch_one(job, self._cancel)
                rate = patch.pop("rate", None)
                if rate and rate[0] is not None:
                    self.rate_limit.emit(rate[0], rate[1] or 60, rate[2] or 0)
                self.fetched.emit(patch)
                if rate and rate[0] is not None and rate[0] <= 1 and idx < total:
                    self.failed.emit("", t("err_quota_low"))
                    break
            except ApiError as exc:
                rate = _rate_limit_headers(exc.headers)
                if rate[0] is not None:
                    self.rate_limit.emit(rate[0], rate[1] or 60, rate[2] or 0)
                self.failed.emit(job.full_name, exc.text())
                if exc.status in (403, 429):
                    # 额度用完或限流时不再继续请求
                    break
            except Exception as exc:  # noqa: BLE001
                self.failed.emit(job.full_name, t("err_fetch_exception", detail=str(exc)))
        self._cancel.clear()
        self.batch_done.emit()


class FetchManager(QObject):
    """管理后台线程生命周期，供主窗口调用。"""

    request_fetch = pyqtSignal(list)
    fetched = pyqtSignal(dict)
    failed = pyqtSignal(str, str)
    rate_limit = pyqtSignal(int, int, int)
    progress = pyqtSignal(int, int, str)
    batch_done = pyqtSignal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.thread = QThread(self)
        self.worker = FetchWorker()
        self.worker.moveToThread(self.thread)
        self.request_fetch.connect(self.worker.fetch_batch)
        self.worker.fetched.connect(self.fetched)
        self.worker.failed.connect(self.failed)
        self.worker.rate_limit.connect(self.rate_limit)
        self.worker.progress.connect(self.progress)
        self.worker.batch_done.connect(self.batch_done)
        self.thread.finished.connect(self.worker.deleteLater)
        self.thread.start()

    def submit(self, jobs: list[dict[str, Any]]) -> None:
        if jobs:
            self.request_fetch.emit(jobs)

    def cancel(self) -> None:
        self.worker.cancel()

    def shutdown(self) -> None:
        self.cancel()
        self.thread.quit()
        # 正常等待网络请求收尾；若代理/网络卡死则强制结束，避免关不掉窗口
        if not self.thread.wait(2500):
            self.thread.terminate()
            self.thread.wait(1000)
