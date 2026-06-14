from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal

from app.config import APP_NAME, APP_VERSION, DATA_DIR, GITHUB_RELEASES_API, is_frozen
from app.services.logger_service import get_logger
from app.ui.i18n import tr


@dataclass(slots=True)
class UpdateInfo:
    version: str
    title: str
    body: str
    page_url: str
    asset_url: str
    asset_name: str


class UpdateService(QObject):
    update_available = pyqtSignal(object)
    update_failed = pyqtSignal(str)
    update_progress = pyqtSignal(int, str)

    def __init__(self) -> None:
        super().__init__()
        self.logger = get_logger(__name__)
        self._checking = False
        self._downloading = False
        self._language = "ru"

    def set_language(self, language: str) -> None:
        self._language = language

    def check_latest(self) -> None:
        if self._checking:
            return
        self._checking = True
        threading.Thread(target=self._check_latest_worker, name="KnobMixerUpdateCheck", daemon=True).start()

    def install_update(self, update: UpdateInfo) -> None:
        if self._downloading:
            return
        self._downloading = True
        threading.Thread(
            target=self._install_update_worker,
            args=(update,),
            name="KnobMixerUpdateInstall",
            daemon=True,
        ).start()

    def _check_latest_worker(self) -> None:
        try:
            request = urllib.request.Request(
                GITHUB_RELEASES_API,
                headers={
                    "Accept": "application/vnd.github+json",
                    "User-Agent": f"{APP_NAME}/{APP_VERSION}",
                },
            )
            with urllib.request.urlopen(request, timeout=8) as response:
                release = json.loads(response.read().decode("utf-8"))

            latest = str(release.get("tag_name") or release.get("name") or "").lstrip("v")
            if not latest or not _is_newer_version(latest, APP_VERSION):
                return

            asset = self._pick_asset(release.get("assets") or [])
            if not asset:
                self.logger.info("Update %s found, but no Windows asset is attached", latest)
                return

            update = UpdateInfo(
                version=latest,
                title=str(release.get("name") or f"v{latest}"),
                body=str(release.get("body") or ""),
                page_url=str(release.get("html_url") or ""),
                asset_url=str(asset.get("browser_download_url") or ""),
                asset_name=str(asset.get("name") or ""),
            )
            self.logger.info("Update available: %s", latest)
            self.update_available.emit(update)
        except Exception as exc:
            self.logger.info("Update check skipped: %s", exc)
        finally:
            self._checking = False

    def _install_update_worker(self, update: UpdateInfo) -> None:
        try:
            if not is_frozen():
                self.update_failed.emit(self._t("update_only_exe"))
                return

            self.update_progress.emit(1, self._t("update_prepare"))
            update_dir = DATA_DIR / "updates"
            update_dir.mkdir(parents=True, exist_ok=True)
            download_path = update_dir / update.asset_name
            self._download(update.asset_url, download_path)

            self.update_progress.emit(92, self._t("update_extracting"))
            exe_path = self._extract_exe(download_path, update_dir)
            if not exe_path.exists():
                raise FileNotFoundError("Downloaded update does not contain KnobMixer.exe")

            self.update_progress.emit(98, self._t("update_restart"))
            script_path = self._write_updater_script(exe_path)
            subprocess.Popen(
                ["wscript.exe", "//B", str(script_path)],
                creationflags=subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS,
            )
            os._exit(0)
        except Exception as exc:
            self.logger.exception("Update install failed")
            self.update_failed.emit(str(exc))
        finally:
            self._downloading = False

    def _pick_asset(self, assets: list[dict]) -> dict | None:
        for asset in assets:
            name = str(asset.get("name") or "").lower()
            if name.endswith(".exe") and "knobmixer" in name:
                return asset
        for asset in assets:
            name = str(asset.get("name") or "").lower()
            if name.endswith(".zip") and "windows" in name:
                return asset
        for asset in assets:
            name = str(asset.get("name") or "").lower()
            if name.endswith(".zip") and "knobmixer" in name:
                return asset
        return None

    def _download(self, url: str, target: Path) -> None:
        self.logger.info("Downloading update: %s", url)
        request = urllib.request.Request(url, headers={"User-Agent": f"{APP_NAME}/{APP_VERSION}"})
        with urllib.request.urlopen(request, timeout=60) as response:
            total = int(response.headers.get("Content-Length") or 0)
            downloaded = 0
            last_percent = -1
            with target.open("wb") as file:
                while True:
                    chunk = response.read(1024 * 512)
                    if not chunk:
                        break
                    file.write(chunk)
                    downloaded += len(chunk)
                    if total > 0:
                        percent = min(90, max(2, round(downloaded / total * 90)))
                        if percent != last_percent:
                            last_percent = percent
                            self.update_progress.emit(
                                percent,
                                self._t("update_download_percent", percent=percent),
                            )
                    elif last_percent != 0:
                        last_percent = 0
                        self.update_progress.emit(0, self._t("update_download_generic"))

    def _extract_exe(self, download_path: Path, update_dir: Path) -> Path:
        if download_path.suffix.lower() == ".exe":
            return download_path

        extract_dir = update_dir / "latest"
        if extract_dir.exists():
            shutil.rmtree(extract_dir)
        extract_dir.mkdir(parents=True, exist_ok=True)

        with zipfile.ZipFile(download_path) as archive:
            archive.extractall(extract_dir)

        for path in extract_dir.rglob("KnobMixer.exe"):
            return path
        return extract_dir / "KnobMixer.exe"

    def _write_updater_script(self, new_exe: Path) -> Path:
        current_exe = Path(sys.executable).resolve()
        script_path = Path(tempfile.gettempdir()) / "KnobMixer_update.vbs"
        script = f"""Option Explicit
Dim fso, shell, newExe, targetExe, attempt
Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
newExe = {_vbs_string(str(new_exe))}
targetExe = {_vbs_string(str(current_exe))}
WScript.Sleep 700
For attempt = 1 To 180
    On Error Resume Next
    fso.CopyFile newExe, targetExe, True
    If Err.Number = 0 Then Exit For
    Err.Clear
    On Error GoTo 0
    WScript.Sleep 500
Next
On Error Resume Next
shell.Run Chr(34) & targetExe & Chr(34), 1, False
"""
        script_path.write_text(script, encoding="utf-16")
        return script_path

    def _t(self, key: str, **values: object) -> str:
        return tr(self._language, key, **values)


def _version_parts(version: str) -> tuple[int, ...]:
    clean = version.strip().lower().lstrip("v")
    clean = clean.split("-", 1)[0]
    parts: list[int] = []
    for part in clean.split("."):
        digits = "".join(ch for ch in part if ch.isdigit())
        parts.append(int(digits or 0))
    return tuple(parts or [0])


def _is_newer_version(latest: str, current: str) -> bool:
    left = list(_version_parts(latest))
    right = list(_version_parts(current))
    length = max(len(left), len(right))
    left.extend([0] * (length - len(left)))
    right.extend([0] * (length - len(right)))
    return tuple(left) > tuple(right)


def _vbs_string(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'
