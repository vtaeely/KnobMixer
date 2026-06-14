from __future__ import annotations

from PyQt6.QtCore import QObject, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QFont, QIcon, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QMenu, QSystemTrayIcon, QWidget

from app.config import ICON_PATH
from app.models.audio_app import AudioApp, process_names_match
from app.services.logger_service import get_logger
from app.ui.i18n import tr


class TrayService(QObject):
    open_requested = pyqtSignal()
    exit_requested = pyqtSignal()
    refresh_requested = pyqtSignal()
    intercept_toggled = pyqtSignal(bool)
    app_selected = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.logger = get_logger(__name__)
        self._tray = QSystemTrayIcon(parent)
        self._volume_percent: int | None = None
        self._volume_process = ""
        self._volume_muted = False
        self._language = "ru"
        self._fallback_icon = QIcon(str(ICON_PATH)) if ICON_PATH.exists() else QIcon()
        self.set_volume_status(None, "", False)

        self._menu = QMenu(parent)
        self._app_menu = QMenu(self._t("tray_choose_app"), self._menu)

        self._open_action = QAction(self._t("tray_open"), self._menu)
        self._intercept_action = QAction(self._t("tray_intercept_on"), self._menu)
        self._intercept_action.setCheckable(True)
        self._refresh_action = QAction(self._t("tray_refresh"), self._menu)
        self._exit_action = QAction(self._t("tray_exit"), self._menu)

        self._menu.addAction(self._open_action)
        self._menu.addAction(self._intercept_action)
        self._menu.addMenu(self._app_menu)
        self._menu.addAction(self._refresh_action)
        self._menu.addSeparator()
        self._menu.addAction(self._exit_action)

        self._tray.setContextMenu(self._menu)
        self._tray.activated.connect(self._on_activated)
        self._open_action.triggered.connect(self.open_requested.emit)
        self._intercept_action.toggled.connect(self.intercept_toggled.emit)
        self._refresh_action.triggered.connect(self.refresh_requested.emit)
        self._exit_action.triggered.connect(self.exit_requested.emit)

    def set_language(self, language: str) -> None:
        self._language = language
        self._open_action.setText(self._t("tray_open"))
        self._app_menu.setTitle(self._t("tray_choose_app"))
        self._refresh_action.setText(self._t("tray_refresh"))
        self._exit_action.setText(self._t("tray_exit"))
        self.set_intercept_enabled(self._intercept_action.isChecked())
        self.set_volume_status(self._volume_percent, self._volume_process, self._volume_muted)

    def show(self) -> None:
        if QSystemTrayIcon.isSystemTrayAvailable():
            self._tray.show()
            self.logger.info("Tray icon shown")
        else:
            self.logger.error("System tray is not available")

    def hide(self) -> None:
        self._tray.hide()

    def set_intercept_enabled(self, enabled: bool) -> None:
        self._intercept_action.blockSignals(True)
        self._intercept_action.setChecked(enabled)
        self._intercept_action.setText(self._t("tray_intercept_on" if enabled else "tray_intercept_off"))
        self._intercept_action.blockSignals(False)

    def lock_intercept_enabled(self) -> None:
        self.set_intercept_enabled(True)
        self._intercept_action.setEnabled(False)

    def update_app_menu(self, apps: list[AudioApp], selected_process: str) -> None:
        self._app_menu.clear()
        if not apps:
            action = QAction(self._t("tray_no_sessions"), self._app_menu)
            action.setEnabled(False)
            self._app_menu.addAction(action)
            return

        for app in apps:
            action = QAction(app.process_name, self._app_menu)
            action.setCheckable(True)
            action.setChecked(process_names_match(app.process_name, selected_process))
            action.triggered.connect(lambda _checked=False, process=app.process_name: self.app_selected.emit(process))
            self._app_menu.addAction(action)

    def set_volume_status(self, percent: int | None, process_name: str = "", muted: bool = False) -> None:
        self._volume_percent = percent
        self._volume_process = process_name
        self._volume_muted = muted

        if percent is None:
            tooltip = "KnobMixer"
        else:
            mute_text = self._t("tray_muted") if muted else ""
            tooltip = f"KnobMixer • {process_name or self._t('tray_audio')} • {percent}%{mute_text}"

        self._tray.setToolTip(tooltip)
        self._tray.setIcon(self._make_volume_icon(percent, muted))

    def show_message(self, title: str, message: str) -> bool:
        self.logger.debug("Tray message skipped in favor of in-app toast: %s - %s", title, message)
        return False

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.open_requested.emit()

    def _make_volume_icon(self, percent: int | None, muted: bool) -> QIcon:
        if percent is None and not self._fallback_icon.isNull():
            return self._fallback_icon

        size = 64
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        background = QColor("#e84b5f") if muted else QColor("#2563eb")
        border = QColor("#ffffff")
        painter.setPen(QPen(border, 3))
        painter.setBrush(background)
        painter.drawRoundedRect(3, 8, 58, 48, 13, 13)

        text = "M" if muted else "--" if percent is None else str(percent)
        font_size = 26 if len(text) >= 3 else 34
        font = QFont("Segoe UI", font_size, QFont.Weight.Bold)
        painter.setFont(font)
        painter.setPen(QColor("#07111f"))
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            painter.drawText(pixmap.rect().adjusted(dx, dy, dx, dy), Qt.AlignmentFlag.AlignCenter, text)
        painter.setPen(QColor("#f4f7fb"))
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, text)
        painter.end()
        return QIcon(pixmap)

    def _t(self, key: str, **values: object) -> str:
        return tr(self._language, key, **values)
