#!/usr/bin/env python3
"""Mirror the newest stable GitHub releases to Gitee.

The Gitee project keeps only the newest three vX.Y.Z releases, including
their installers, checksums, and update manifest. Drafts and prereleases
are ignored. Assets at or above Gitee's 100 MiB attachment limit fail the
sync instead of being skipped.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Iterable, Mapping

KEEP_RELEASES = 3
MAX_ASSET_BYTES = 100 * 1024 * 1024
STABLE_TAG = re.compile(r"^v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
SUMS_LINE = re.compile(r"^([0-9a-fA-F]{64})\s+\*?(\S+)$")
MIRROR_FOOTER = (
    "\n\n---\n"
    "国内镜像由 GitHub Releases 同步，仅保留最近 3 个稳定版本。"
    "请用同版本 SHA256SUMS 校验安装包。\n"
)
README_TEXT = """# Kyna Player 国内下载镜像

这是 [Kyna Player](https://kyna.fynxlab.com/zh-CN/) 的国内发行镜像，只保留最近 3 个稳定版本。

- 最新版本：https://gitee.com/z4none/kyna-release/releases/latest
- 官方发布页：https://github.com/fynx-lab/kyna-release/releases/latest

每个版本包含 Windows 安装包、`SHA256SUMS` 和 `kyna-update-manifest.json`，内容与 GitHub Releases 一致。更早的版本请到 GitHub Releases 下载。
"""
REPO_DESCRIPTION = "Kyna Player 国内发行镜像，仅保留最近 3 个稳定版本。"
USER_AGENT = "kyna-gitee-mirror"


class SyncError(RuntimeError):
    pass


@dataclass(frozen=True)
class Asset:
    name: str
    size: int
    url: str = ""
    asset_id: str = ""


@dataclass(frozen=True)
class Release:
    tag: str
    name: str
    body: str
    assets: tuple[Asset, ...]
    release_id: str = ""


@dataclass(frozen=True)
class SyncPlan:
    keep: tuple[Release, ...]
    upload_assets: Mapping[str, tuple[str, ...]]
    delete_release_ids: tuple[tuple[str, str], ...]


def stable_version(tag: str | None) -> tuple[int, int, int] | None:
    match = STABLE_TAG.fullmatch(tag or "")
    if match is None:
        return None
    return tuple(int(part) for part in match.groups())


def parse_sha256sums(text: str) -> dict[str, str]:
    sums: dict[str, str] = {}
    for line_number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = SUMS_LINE.fullmatch(line)
        if match is None:
            raise SyncError(f"SHA256SUMS line {line_number} is not 'hash *filename'.")
        name = match.group(2)
        if name in sums:
            raise SyncError(f"SHA256SUMS lists {name} more than once.")
        sums[name] = match.group(1).lower()
    if not sums:
        raise SyncError("SHA256SUMS does not list any files.")
    return sums


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_checksums(directory: Path, sums_name: str = "SHA256SUMS") -> dict[str, str]:
    sums_path = directory / sums_name
    if not sums_path.is_file():
        raise SyncError(f"Missing {sums_name}.")
    sums = parse_sha256sums(sums_path.read_text(encoding="utf-8"))
    for name, expected in sums.items():
        file_path = directory / name
        if not file_path.is_file():
            raise SyncError(f"{sums_name} lists {name}, but that asset was not downloaded.")
        actual = sha256_file(file_path)
        if actual != expected:
            raise SyncError(f"Checksum mismatch for {name}.")
    return sums


def _assets_by_name(release: Release) -> dict[str, Asset]:
    assets: dict[str, Asset] = {}
    for asset in release.assets:
        if asset.name in assets:
            raise SyncError(f"Release {release.tag} has duplicate asset {asset.name}.")
        assets[asset.name] = asset
    return assets


def build_plan(github_releases: Iterable[Release], gitee_releases: Iterable[Release], keep: int = KEEP_RELEASES) -> SyncPlan:
    if keep < 1:
        raise SyncError("The number of mirrored releases must be at least 1.")
    stable = [release for release in github_releases if stable_version(release.tag) is not None]
    stable.sort(key=lambda release: stable_version(release.tag) or (0, 0, 0))
    chosen = tuple(stable[-keep:])
    chosen_by_tag = {release.tag: release for release in chosen}
    gitee_by_tag = {release.tag: release for release in gitee_releases if stable_version(release.tag) is not None}

    upload: dict[str, tuple[str, ...]] = {}
    for release in chosen:
        expected = _assets_by_name(release)
        if not expected:
            raise SyncError(f"GitHub release {release.tag} has no assets.")
        if "SHA256SUMS" not in expected:
            raise SyncError(f"GitHub release {release.tag} is missing SHA256SUMS.")
        for asset in expected.values():
            if asset.size <= 0 or asset.size >= MAX_ASSET_BYTES:
                raise SyncError(
                    f"{release.tag} asset {asset.name} is {asset.size} bytes; "
                    f"Gitee attachments must be smaller than {MAX_ASSET_BYTES} bytes."
                )
        actual = _assets_by_name(gitee_by_tag[release.tag]) if release.tag in gitee_by_tag else {}
        missing = tuple(name for name, asset in expected.items() if name not in actual or actual[name].size != asset.size)
        if missing:
            upload[release.tag] = missing

    delete = tuple(
        (release.release_id, release.tag)
        for tag, release in sorted(gitee_by_tag.items(), key=lambda item: stable_version(item[0]) or (0, 0, 0))
        if tag not in chosen_by_tag
    )
    return SyncPlan(keep=chosen, upload_assets=upload, delete_release_ids=delete)


def redact(text: str) -> str:
    text = re.sub(r"(access_token=)[^&\s\"']+", r"\1REDACTED", text)
    return re.sub(r"(https?://[^\s?]+)\?[^\s]+", r"\1?REDACTED", text)


def _decode_payload(body: bytes) -> object:
    if not body:
        return None
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return body.decode("utf-8", errors="replace")[:500]


def _error_text(status: int, payload: object) -> str:
    if isinstance(payload, dict):
        message = payload.get("message", payload)
        return f"HTTP {status}: {message}"
    return f"HTTP {status}: {payload}"


class ApiClient:
    def __init__(self, opener: urllib.request.OpenerDirector | None = None) -> None:
        self.opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def request(
        self,
        method: str,
        url: str,
        *,
        form: Mapping[str, str] | None = None,
        json_body: Mapping[str, object] | None = None,
        data: object | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: int = 60,
    ) -> tuple[int, object, Mapping[str, str]]:
        merged = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        if headers:
            merged.update(headers)
        body = data
        if form is not None:
            body = urllib.parse.urlencode(form).encode("utf-8")
            merged["Content-Type"] = "application/x-www-form-urlencoded"
        elif json_body is not None:
            body = json.dumps(json_body).encode("utf-8")
            merged["Content-Type"] = "application/json"
        request = urllib.request.Request(url, data=body, headers=merged, method=method)
        try:
            with self.opener.open(request, timeout=timeout) as response:
                payload = response.read()
                status = getattr(response, "status", 200)
                header_map = {key.lower(): value for key, value in response.headers.items()}
        except urllib.error.HTTPError as exc:
            payload = exc.read()
            status = exc.code
            header_map = {key.lower(): value for key, value in exc.headers.items()}
        parsed = _decode_payload(payload)
        if status < 200 or status >= 300:
            raise SyncError(redact(_error_text(status, parsed)))
        return status, parsed, header_map

    def request_json(self, method: str, url: str, **kwargs: object) -> object:
        _status, payload, _headers = self.request(method, url, **kwargs)
        return payload


def _asset_from_json(item: Mapping[str, object]) -> Asset:
    name = str(item.get("name") or item.get("file_name") or "")
    if not name:
        raise SyncError(f"Release asset is missing a name: {item}")
    size = int(item.get("size") or 0)
    browser_url = str(item.get("browser_download_url") or "")
    raw_url = str(item.get("url") or "")
    return Asset(name=name, size=size, url=browser_url or raw_url, asset_id=str(item.get("id") or ""))


def _release_from_json(item: Mapping[str, object], *, include_assets: bool = True) -> Release:
    raw_assets = (item.get("assets") or item.get("attach_files") or []) if include_assets else []
    if not isinstance(raw_assets, list):
        raw_assets = []
    return Release(
        tag=str(item.get("tag_name") or ""),
        name=str(item.get("name") or item.get("tag_name") or ""),
        body=str(item.get("body") or ""),
        assets=tuple(_asset_from_json(asset) for asset in raw_assets if isinstance(asset, dict)),
        release_id=str(item.get("id") or ""),
    )


def github_stable_releases(client: ApiClient, repository: str, token: str) -> list[Release]:
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    releases: list[Release] = []
    page = 1
    while True:
        url = f"https://api.github.com/repos/{repository}/releases?per_page=100&page={page}"
        payload = client.request_json("GET", url, headers=headers, timeout=60)
        if not isinstance(payload, list):
            raise SyncError(f"GitHub releases response was not a list: {payload}")
        if not payload:
            break
        for item in payload:
            if not isinstance(item, dict) or item.get("draft") or item.get("prerelease"):
                continue
            release = _release_from_json(item)
            if stable_version(release.tag) is None:
                continue
            releases.append(release)
        if len(payload) < 100:
            break
        page += 1
    return releases


GITEE_API_BASE = "https://gitee.com/api/v5"


def _gitee_url(owner: str, repo: str, suffix: str, token: str, extra: Mapping[str, str] | None = None) -> str:
    query = {"access_token": token}
    if extra:
        query.update(extra)
    base = f"{GITEE_API_BASE}/repos/{owner}/{repo}/{suffix.lstrip('/')}"
    return f"{base}?{urllib.parse.urlencode(query)}"


def _gitee_repo_url(owner: str, repo: str, suffix: str = "") -> str:
    tail = f"/{suffix.lstrip('/')}" if suffix else ""
    return f"{GITEE_API_BASE}/repos/{owner}/{repo}{tail}"


def gitee_repository(client: ApiClient, owner: str, repo: str, token: str) -> dict[str, object]:
    payload = client.request_json(
        "GET", f"{_gitee_repo_url(owner, repo)}?access_token={urllib.parse.quote(token)}"
    )
    if not isinstance(payload, dict):
        raise SyncError(f"Unexpected Gitee repository response: {payload}")
    return payload


def gitee_releases(client: ApiClient, owner: str, repo: str, token: str) -> list[Release]:
    releases: list[Release] = []
    page = 1
    while True:
        url = _gitee_url(owner, repo, "releases", token, {"page": str(page), "per_page": "100"})
        payload = client.request_json("GET", url, timeout=60)
        if not isinstance(payload, list):
            raise SyncError(f"Gitee releases response was not a list: {payload}")
        if not payload:
            break
        for item in payload:
            if isinstance(item, dict):
                # Gitee's release list omits attachment sizes and mixes in source archives.
                releases.append(_release_from_json(item, include_assets=False))
        if len(payload) < 100:
            break
        page += 1
    return releases


def ensure_gitee_repository(client: ApiClient, owner: str, repo: str, token: str) -> str:
    info = gitee_repository(client, owner, repo, token)
    branch = str(info.get("default_branch") or "")
    if not branch:
        content = README_TEXT.encode("utf-8")
        client.request_json(
            "POST",
            _gitee_repo_url(owner, repo, "contents/README.md"),
            json_body={
                "access_token": token,
                "message": "Describe the domestic release mirror",
                "content": base64.b64encode(content).decode("ascii"),
            },
            timeout=60,
        )
        info = gitee_repository(client, owner, repo, token)
        branch = str(info.get("default_branch") or "")
        if not branch:
            raise SyncError("Gitee repository still has no default branch after creating README.md.")
        print(f"Initialized {owner}/{repo} on branch {branch}.", flush=True)
    description = str(info.get("description") or "")
    if description != REPO_DESCRIPTION:
        client.request(
            "PATCH",
            _gitee_repo_url(owner, repo),
            form={
                "access_token": token,
                "name": str(info.get("name") or repo),
                "description": REPO_DESCRIPTION,
                "homepage": "https://kyna.fynxlab.com/zh-CN/",
            },
            timeout=60,
        )
        print(f"Updated {owner}/{repo} description.", flush=True)
    return branch


def _release_body(body: str) -> str:
    text = (body or "").strip()
    if MIRROR_FOOTER.strip() in text:
        return text + "\n"
    if not text:
        text = "Kyna Player stable release."
    return text + MIRROR_FOOTER


def ensure_gitee_release(client: ApiClient, owner: str, repo: str, token: str, release: Release, branch: str) -> str:
    existing = next((item for item in gitee_releases(client, owner, repo, token) if item.tag == release.tag), None)
    if existing is not None:
        if not existing.release_id:
            raise SyncError(f"Gitee release {release.tag} has no id.")
        return existing.release_id
    payload = client.request_json(
        "POST",
        _gitee_repo_url(owner, repo, "releases"),
        form={
            "access_token": token,
            "tag_name": release.tag,
            "name": release.name or f"Kyna Player {release.tag}",
            "body": _release_body(release.body),
            "target_commitish": branch,
        },
        timeout=60,
    )
    if not isinstance(payload, dict) or not payload.get("id"):
        raise SyncError(f"Gitee did not return a release id for {release.tag}: {payload}")
    print(f"Created Gitee release {release.tag}.", flush=True)
    return str(payload["id"])


class _ChunkReader:
    def __init__(self, parts: Iterable[object], total: int, label: str) -> None:
        self._parts = list(parts)
        self._index = 0
        self._sent = 0
        self._mark = 0
        self.total = total
        self.label = label
        self._notified = False

    def read(self, amount: int = 1024 * 1024) -> bytes:
        if amount <= 0:
            return b""
        chunks: list[bytes] = []
        remaining = amount
        while remaining > 0 and self._index < len(self._parts):
            part = self._parts[self._index]
            if isinstance(part, bytes):
                take = part[:remaining]
                rest = part[remaining:]
                if rest:
                    self._parts[self._index] = rest
                else:
                    self._index += 1
                if not take:
                    continue
            else:
                take = part.read(remaining)
                if not take:
                    self._index += 1
                    continue
            chunks.append(take)
            remaining -= len(take)
        chunk = b"".join(chunks)
        self._sent += len(chunk)
        if chunk and (self._sent - self._mark >= 8 * 1024 * 1024 or self._sent == self.total):
            print(f"Uploading {self.label}: {self._sent}/{self.total} bytes", flush=True)
            self._mark = self._sent
        if chunk and self._sent == self.total and not self._notified:
            self._notified = True
            print(f"Sent all bytes for {self.label}; waiting for Gitee response.", flush=True)
        return chunk


def _post_gitee_asset(client: ApiClient, owner: str, repo: str, token: str, release_id: str, path: Path) -> None:
    name = path.name
    if not re.fullmatch(r"[A-Za-z0-9._+-]+", name):
        raise SyncError(f"Refusing to upload asset with unsafe name: {name}")
    size = path.stat().st_size
    if size <= 0 or size >= MAX_ASSET_BYTES:
        raise SyncError(f"{name} is {size} bytes and cannot be uploaded to Gitee.")
    boundary = f"----kyna{hashlib.sha256(name.encode()).hexdigest()[:16]}"
    head = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="access_token"\r\n\r\n'
        f"{token}\r\n"
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{name}"\r\n'
        f"Content-Type: application/octet-stream\r\n\r\n"
    ).encode("utf-8")
    tail = f"\r\n--{boundary}--\r\n".encode("utf-8")
    total = len(head) + size + len(tail)
    url = _gitee_repo_url(owner, repo, f"releases/{release_id}/attach_files")
    with path.open("rb") as handle:
        reader = _ChunkReader((head, handle, tail), total, name)
        _status, payload, _headers = client.request(
            "POST",
            url,
            data=reader,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}", "Content-Length": str(total)},
            timeout=900,
        )
    if not isinstance(payload, dict) or not (payload.get("id") or payload.get("name") or payload.get("browser_download_url")):
        raise SyncError(f"Gitee upload of {name} returned an unexpected response: {payload}")
    print(f"Uploaded {name} to Gitee release {release_id}.", flush=True)


def upload_gitee_asset(client: ApiClient, owner: str, repo: str, token: str, release_id: str, path: Path) -> None:
    last_error: SyncError | None = None
    for attempt in range(1, 4):
        try:
            _post_gitee_asset(client, owner, repo, token, release_id, path)
            return
        except SyncError as exc:
            last_error = exc
            current = {item.name: item for item in _gitee_assets(client, owner, repo, token, release_id)}
            existing = current.get(path.name)
            if existing is not None and existing.size == path.stat().st_size:
                print(f"Gitee already has {path.name}; treating the upload as complete.", flush=True)
                return
            if attempt == 3:
                raise
            print(f"Retrying upload of {path.name} after: {exc}", flush=True)
    if last_error is not None:
        raise last_error


def delete_gitee_asset(client: ApiClient, owner: str, repo: str, token: str, release_id: str, asset_id: str, name: str) -> None:
    if not asset_id:
        raise SyncError(f"Cannot replace {name} because Gitee did not provide an attachment id.")
    url = _gitee_url(owner, repo, f"releases/{release_id}/attach_files/{asset_id}", token)
    client.request("DELETE", url, timeout=60)
    print(f"Removed outdated Gitee asset {name}.", flush=True)


def delete_gitee_release(client: ApiClient, owner: str, repo: str, token: str, release_id: str, tag: str) -> None:
    client.request("DELETE", _gitee_url(owner, repo, f"releases/{release_id}", token), timeout=60)
    print(f"Deleted Gitee release {tag}.", flush=True)


def orphan_tags(existing: Iterable[str], keep_tags: Iterable[str]) -> tuple[str, ...]:
    keep = set(keep_tags)
    return tuple(sorted({tag for tag in existing if stable_version(tag) is not None and tag not in keep}))


def gitee_tags(client: ApiClient, owner: str, repo: str, token: str) -> list[str]:
    names: list[str] = []
    page = 1
    while True:
        url = _gitee_url(owner, repo, "tags", token, {"page": str(page), "per_page": "100"})
        payload = client.request_json("GET", url, timeout=60)
        if not isinstance(payload, list):
            raise SyncError(f"Gitee tags response was not a list: {payload}")
        if not payload:
            break
        for item in payload:
            if isinstance(item, dict) and item.get("name"):
                names.append(str(item["name"]))
        if len(payload) < 100:
            break
        page += 1
    return names


def delete_gitee_tag(owner: str, repo: str, token: str, tag: str) -> None:
    """Gitee has no tag-deletion API, so drop the ref through a quiet git push."""
    if stable_version(tag) is None:
        raise SyncError(f"Refusing to delete unexpected tag name: {tag}")
    git = shutil.which("git")
    if git is None:
        raise SyncError("git is required to delete Gitee tags.")
    credentials = base64.b64encode(f"{owner}:{token}".encode("utf-8")).decode("ascii")
    env = os.environ.copy()
    env.update(
        {
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "http.extraHeader",
            "GIT_CONFIG_VALUE_0": f"Authorization: Basic {credentials}",
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_ASKPASS": "",
            "GCM_INTERACTIVE": "never",
        }
    )
    with tempfile.TemporaryDirectory(prefix="kyna-tag-drop-") as temp:
        init = subprocess.run(
            [git, "init", "--bare", "-q"],
            cwd=temp,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        if init.returncode != 0:
            raise SyncError(f"git init failed while removing tag {tag}: {redact(init.stderr.strip())}")
        push = subprocess.run(
            [git, "push", f"https://gitee.com/{owner}/{repo}.git", f":refs/tags/{tag}"],
            cwd=temp,
            env=env,
            capture_output=True,
            text=True,
            timeout=300,
        )
    if push.returncode != 0:
        detail = redact((push.stderr or push.stdout).strip())
        raise SyncError(f"Deleting Gitee tag {tag} failed: {detail}")
    print(f"Deleted Gitee tag {tag}.", flush=True)


def prune_orphan_tags(client: ApiClient, owner: str, repo: str, token: str, keep_tags: Iterable[str]) -> None:
    existing = gitee_tags(client, owner, repo, token)
    for tag in orphan_tags(existing, keep_tags):
        delete_gitee_tag(owner, repo, token, tag)


def download_opener() -> urllib.request.OpenerDirector:
    """Build a downloader that honors HTTP(S)_PROXY from the environment."""
    return urllib.request.build_opener()


def download_asset(asset: Asset, directory: Path) -> Path:
    if not asset.url:
        raise SyncError(f"GitHub asset {asset.name} has no download URL.")
    destination = directory / asset.name
    request = urllib.request.Request(
        asset.url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/octet-stream"},
    )
    print(f"Downloading {asset.name} ({asset.size} bytes).", flush=True)
    opener = download_opener()
    try:
        response = opener.open(request, timeout=900)
    except urllib.error.HTTPError as exc:
        raise SyncError(f"Download failed for {asset.name}: HTTP {exc.code}") from None
    except urllib.error.URLError as exc:
        raise SyncError(f"Download failed for {asset.name}: {exc.reason}") from None
    with response:
        status = getattr(response, "status", 200)
        if status != 200:
            raise SyncError(f"Download failed for {asset.name}: HTTP {status}")
        written = 0
        next_report = 8 * 1024 * 1024
        with destination.open("wb") as handle:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                written += len(chunk)
                if written > asset.size:
                    raise SyncError(f"Download of {asset.name} exceeded its GitHub size.")
                handle.write(chunk)
                if written >= next_report:
                    print(f"Downloading {asset.name}: {written}/{asset.size} bytes", flush=True)
                    next_report += 8 * 1024 * 1024
    if written != asset.size:
        raise SyncError(f"Downloaded {asset.name} is {written} bytes; GitHub lists {asset.size}.")
    print(f"Downloaded {asset.name} ({written} bytes).", flush=True)
    return destination


def assert_public_range(client: ApiClient, url: str, expected_size: int) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Range": "bytes=0-0"})
    try:
        response = client.opener.open(request, timeout=60)
    except urllib.error.HTTPError as exc:
        if exc.code not in (200, 206):
            raise SyncError(f"Public download failed for {url}: HTTP {exc.code}") from None
        response = exc
    with response:
        status = getattr(response, "status", 200)
        if status not in (200, 206):
            raise SyncError(f"Public download failed for {url}: HTTP {status}")
        body = response.read(16)
        content_type = response.headers.get("Content-Type", "")
    if body.startswith(b"<!DOCTYPE") or body.startswith(b"<html") or b"access_token" in body:
        raise SyncError(f"Public download for {url} returned a page instead of the file.")
    if "text/html" in content_type.lower():
        raise SyncError(f"Public download for {url} returned HTML.")
    if expected_size <= 0:
        raise SyncError(f"Refusing to accept an empty public asset at {url}.")
    if not body.startswith(b"M"):
        raise SyncError(f"Public installer download did not start with an executable header: {body[:8]!r}")
    print(f"Public range download ok: {url}", flush=True)


def _attachments(client: ApiClient, owner: str, repo: str, token: str, release_id: str) -> tuple[Asset, ...]:
    payload = client.request_json("GET", _gitee_url(owner, repo, f"releases/{release_id}/attach_files", token))
    if not isinstance(payload, list):
        raise SyncError(f"Could not list Gitee attachments for release {release_id}.")
    return tuple(_asset_from_json(item) for item in payload if isinstance(item, dict))


def hydrate_gitee_releases(client: ApiClient, owner: str, repo: str, token: str, releases: Iterable[Release]) -> list[Release]:
    hydrated: list[Release] = []
    for release in releases:
        if not release.release_id:
            hydrated.append(release)
            continue
        hydrated.append(replace(release, assets=_attachments(client, owner, repo, token, release.release_id)))
    return hydrated


def _gitee_assets(client: ApiClient, owner: str, repo: str, token: str, release_id: str) -> tuple[Asset, ...]:
    for item in hydrate_gitee_releases(client, owner, repo, token, gitee_releases(client, owner, repo, token)):
        if item.release_id == release_id:
            return item.assets
    return _attachments(client, owner, repo, token, release_id)


def sync_release_assets(
    client: ApiClient,
    owner: str,
    repo: str,
    token: str,
    github_release: Release,
    release_id: str,
    names: Iterable[str],
) -> None:
    expected = _assets_by_name(github_release)
    wanted = tuple(names)
    with tempfile.TemporaryDirectory(prefix=f"kyna-{github_release.tag}-") as temp:
        directory = Path(temp)
        for name in sorted(expected, key=lambda item: (expected[item].size, item)):
            download_asset(expected[name], directory)
        verify_checksums(directory)
        current = {asset.name: asset for asset in _gitee_assets(client, owner, repo, token, release_id)}
        for name in wanted:
            existing = current.get(name)
            if existing is not None and existing.size != expected[name].size:
                delete_gitee_asset(client, owner, repo, token, release_id, existing.asset_id, name)
            if existing is None or existing.size != expected[name].size:
                upload_gitee_asset(client, owner, repo, token, release_id, directory / name)
    confirmed = {asset.name: asset for asset in _gitee_assets(client, owner, repo, token, release_id)}
    for name, asset in expected.items():
        mirrored = confirmed.get(name)
        if mirrored is None or mirrored.size != asset.size:
            raise SyncError(f"Gitee release {github_release.tag} is missing {name} after upload.")
    installer = next((asset for asset in expected.values() if asset.name.endswith(".exe")), None)
    if installer is not None:
        mirrored = confirmed[installer.name]
        public_url = mirrored.url or (
            f"https://gitee.com/{owner}/{repo}/releases/download/{github_release.tag}/{urllib.parse.quote(installer.name)}"
        )
        assert_public_range(client, public_url, installer.size)


def prune_old_releases(client: ApiClient, owner: str, repo: str, token: str, plan: SyncPlan) -> None:
    for release_id, tag in plan.delete_release_ids:
        if not release_id:
            raise SyncError(f"Cannot delete Gitee release {tag} because it has no id.")
        delete_gitee_release(client, owner, repo, token, release_id, tag)


def execute_sync(
    client: ApiClient,
    *,
    github_repository: str,
    github_token: str,
    gitee_owner: str,
    gitee_repo: str,
    gitee_token: str,
    requested_tag: str,
    dry_run: bool,
) -> SyncPlan:
    if requested_tag and stable_version(requested_tag) is None:
        print(f"Skip Gitee sync: {requested_tag} is not a stable vX.Y.Z release.", flush=True)
        return SyncPlan(keep=(), upload_assets={}, delete_release_ids=())
    github = github_stable_releases(client, github_repository, github_token)
    if dry_run:
        gitee: list[Release] = []
        try:
            gitee = hydrate_gitee_releases(
                client, gitee_owner, gitee_repo, gitee_token, gitee_releases(client, gitee_owner, gitee_repo, gitee_token)
            )
        except SyncError as exc:
            if "HTTP 404" not in str(exc):
                raise
        plan = build_plan(github, gitee)
        branch = ""
    else:
        branch = ensure_gitee_repository(client, gitee_owner, gitee_repo, gitee_token)
        gitee = hydrate_gitee_releases(
            client, gitee_owner, gitee_repo, gitee_token, gitee_releases(client, gitee_owner, gitee_repo, gitee_token)
        )
        plan = build_plan(github, gitee)
    keep_tags = ", ".join(release.tag for release in plan.keep) or "(none)"
    print(f"Keeping {keep_tags}.", flush=True)
    if requested_tag and requested_tag not in {release.tag for release in plan.keep}:
        print(f"{requested_tag} is outside the newest {KEEP_RELEASES} stable releases and will not be mirrored.", flush=True)
    for tag, names in plan.upload_assets.items():
        print(f"Need to upload {tag}: {', '.join(names)}", flush=True)
    for _release_id, tag in plan.delete_release_ids:
        print(f"Will delete old Gitee release {tag}.", flush=True)
    if dry_run:
        print("Dry run only; Gitee was not changed.", flush=True)
        return plan
    if not plan.keep:
        raise SyncError("GitHub has no stable vX.Y.Z release to mirror.")
    by_tag = {release.tag: release for release in plan.keep}
    for release in plan.keep:
        if release.tag not in plan.upload_assets:
            continue
        release_id = ensure_gitee_release(client, gitee_owner, gitee_repo, gitee_token, release, branch)
        sync_release_assets(
            client,
            gitee_owner,
            gitee_repo,
            gitee_token,
            by_tag[release.tag],
            release_id,
            plan.upload_assets[release.tag],
        )
    # Refresh the plan so a release created above is not deleted, and ids stay current.
    refreshed = build_plan(
        github,
        hydrate_gitee_releases(
            client, gitee_owner, gitee_repo, gitee_token, gitee_releases(client, gitee_owner, gitee_repo, gitee_token)
        ),
    )
    incomplete = [release.tag for release in refreshed.keep if release.tag in refreshed.upload_assets]
    if incomplete:
        raise SyncError(f"Gitee mirror is still missing assets for {', '.join(incomplete)}.")
    prune_old_releases(client, gitee_owner, gitee_repo, gitee_token, refreshed)
    prune_orphan_tags(client, gitee_owner, gitee_repo, gitee_token, (release.tag for release in refreshed.keep))
    print("Gitee mirror is up to date.", flush=True)
    return refreshed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sync the newest stable Kyna releases to Gitee.")
    parser.add_argument("--dry-run", action="store_true", help="Print the sync plan without uploading or deleting.")
    args = parser.parse_args(argv)
    gitee_token = os.environ.get("GITEE_TOKEN", "").strip()
    if not gitee_token:
        raise SyncError("GITEE_TOKEN is required.")
    github_repository = os.environ.get("GITHUB_REPOSITORY", "fynx-lab/kyna-release").strip()
    if github_repository.count("/") != 1:
        raise SyncError(f"GITHUB_REPOSITORY must be owner/repo, got {github_repository!r}.")
    execute_sync(
        ApiClient(),
        github_repository=github_repository,
        github_token=(os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "").strip(),
        gitee_owner=os.environ.get("GITEE_OWNER", "z4none").strip(),
        gitee_repo=os.environ.get("GITEE_REPO", "kyna-release").strip(),
        gitee_token=gitee_token,
        requested_tag=os.environ.get("RELEASE_TAG", "").strip(),
        dry_run=args.dry_run,
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SyncError as exc:
        print(f"error: {redact(str(exc))}", file=sys.stderr)
        raise SystemExit(1)
