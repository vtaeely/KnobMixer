from __future__ import annotations

import threading
import time

import psutil
from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, QSize, Qt, QTimer, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFrame,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.config import ICON_PATH
from app.models.audio_app import AudioApp, process_names_match
from app.services.audio_service import AudioService
from app.services.autostart_service import AutostartService
from app.services.keyboard_hook_service import KeyboardHookService
from app.services.logger_service import get_logger
from app.services.media_control_service import MediaControlService
from app.services.raw_input_service import RawInputService
from app.services.settings_service import SettingsService
from app.services.tray_service import TrayService
from app.services.update_service import UpdateInfo, UpdateService
from app.ui.i18n import LANGUAGE_MODES, resolve_language, tr
from app.ui.styles import DARK_STYLE

HOOK_MODES = {
    "auto": "hook_mode_auto",
    "keyboard": "hook_mode_keyboard",
    "raw_input": "hook_mode_raw_input",
}

TARGET_MODES = {
    "selected": "target_mode_selected",
    "active": "target_mode_active",
    "priority": "target_mode_priority",
}

BUTTON_ACTIONS = {
    "play_pause": "button_action_play_pause",
    "app_mute": "button_action_app_mute",
    "ignore": "button_action_ignore",
}


class MainWindow(QMainWindow):
    sessions_loaded = pyqtSignal(object)
    volume_change_finished = pyqtSignal(object)
    app_mute_finished = pyqtSignal(object)

    def __init__(
        self,
        settings: SettingsService,
        audio_service: AudioService,
        keyboard_service: KeyboardHookService,
        raw_input_service: RawInputService,
        media_control_service: MediaControlService,
        autostart_service: AutostartService,
        update_service: UpdateService,
    ) -> None:
        super().__init__()
        self.settings = settings
        self.audio_service = audio_service
        self.keyboard_service = keyboard_service
        self.raw_input_service = raw_input_service
        self.media_control_service = media_control_service
        self.autostart_service = autostart_service
        self.update_service = update_service
        self.logger = get_logger(__name__)

        self.language_mode = str(self.settings.get("language", "auto"))
        self.language = resolve_language(self.language_mode)
        self._setting_labels: dict[str, QLabel] = {}
        self.apps: list[AudioApp] = []
        self._is_exiting = False
        self._last_event_action = ""
        self._last_event_time = 0.0
        self._last_button_time = 0.0
        self._last_notification_time = 0.0
        self._update_installing = False
        self._pending_update: UpdateInfo | None = None
        self._refresh_running = False
        self._volume_lock = threading.Lock()
        self._volume_pending_target: str | None = None
        self._volume_pending_delta = 0.0
        self._volume_pending_source = ""
        self._volume_worker_running = False
        self._volume_animation: QPropertyAnimation | None = None
        self._update_card_animation: QPropertyAnimation | None = None
        self._update_progress_animation: QPropertyAnimation | None = None
        self._toast_animation: QPropertyAnimation | None = None
        self._toast_effect: QGraphicsOpacityEffect | None = None
        self._toast_hide_timer: QTimer | None = None
        self._window_animation: QPropertyAnimation | None = None
        self._compact_body_layout = False

        self.setWindowTitle("KnobMixer")
        self.resize(1080, 820)
        self.setMinimumSize(820, 620)
        self.setStyleSheet(DARK_STYLE)

        self._build_ui()
        self._toast_hide_timer = QTimer(self)
        self._toast_hide_timer.setSingleShot(True)
        self._toast_hide_timer.timeout.connect(self._hide_toast)
        self.tray_service = TrayService(self)
        self.tray_service.set_language(self.language)
        self._connect_signals()
        self._load_settings_into_ui()
        self._apply_language()
        self.tray_service.lock_intercept_enabled()
        self.tray_service.show()

        self.refresh_sessions()
        self._apply_intercept_mode()

        self.status_timer = QTimer(self)
        self.status_timer.timeout.connect(self.update_target_status)
        self.status_timer.start(2500)

        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.refresh_sessions)
        self.refresh_timer.start(12000)

        QTimer.singleShot(3500, self.update_service.check_latest)

    def _build_ui(self) -> None:
        central = QWidget(self)
        central.setObjectName("AppRoot")
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(252)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(24, 24, 24, 24)
        sidebar_layout.setSpacing(16)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(12)
        logo = QLabel()
        logo.setObjectName("LogoBadge")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setFixedSize(44, 44)
        if ICON_PATH.exists():
            pixmap = QPixmap(str(ICON_PATH))
            logo.setPixmap(
                pixmap.scaled(
                    38,
                    38,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
        else:
            logo.setText("KM")
        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        self.brand_title = QLabel("KnobMixer")
        self.brand_title.setObjectName("BrandTitle")
        self.brand_subtitle = QLabel(self._t("brand_subtitle"))
        self.brand_subtitle.setObjectName("MutedLabel")
        title_box.addWidget(self.brand_title)
        title_box.addWidget(self.brand_subtitle)
        brand_row.addWidget(logo)
        brand_row.addLayout(title_box, 1)
        sidebar_layout.addLayout(brand_row)

        line = QFrame()
        line.setObjectName("Divider")
        line.setFrameShape(QFrame.Shape.HLine)
        sidebar_layout.addWidget(line)

        language_card = QFrame()
        language_card.setObjectName("LanguageCard")
        language_layout = QVBoxLayout(language_card)
        language_layout.setContentsMargins(14, 12, 14, 12)
        language_layout.setSpacing(8)
        self.language_card_title = QLabel(self._t("language"))
        self.language_card_title.setObjectName("SectionLabel")
        self.language_combo = QComboBox()
        self.language_combo.setObjectName("LanguageCombo")
        for value in LANGUAGE_MODES:
            self.language_combo.addItem(self._t(value), value)
        language_layout.addWidget(self.language_card_title)
        language_layout.addWidget(self.language_combo)
        sidebar_layout.addWidget(language_card)

        self.update_card = QFrame()
        self.update_card.setObjectName("UpdateCard")
        self.update_card.setVisible(False)
        update_layout = QVBoxLayout(self.update_card)
        update_layout.setContentsMargins(14, 12, 14, 12)
        update_layout.setSpacing(8)

        self.update_title_label = QLabel(self._t("update_available_title", version=""))
        self.update_title_label.setObjectName("UpdateTitle")
        self.update_message_label = QLabel("")
        self.update_message_label.setObjectName("MutedLabel")
        self.update_message_label.setWordWrap(True)
        self.update_progress_bar = QProgressBar()
        self.update_progress_bar.setObjectName("UpdateProgress")
        self.update_progress_bar.setRange(0, 100)
        self.update_progress_bar.setValue(0)
        self.update_progress_bar.setTextVisible(False)
        self.update_progress_bar.setVisible(False)
        self.update_button = QPushButton(self._t("download"))
        self.update_button.setObjectName("PrimaryButton")

        update_layout.addWidget(self.update_title_label)
        update_layout.addWidget(self.update_message_label)
        update_layout.addWidget(self.update_progress_bar)
        update_layout.addWidget(self.update_button)
        sidebar_layout.addWidget(self.update_card)

        sidebar_layout.addStretch(1)

        sidebar_card = QFrame()
        sidebar_card.setObjectName("SidebarCard")
        sidebar_card_layout = QVBoxLayout(sidebar_card)
        sidebar_card_layout.setContentsMargins(16, 16, 16, 16)
        sidebar_card_layout.setSpacing(8)
        self.sidebar_status_title = QLabel(self._t("side_status_title"))
        self.sidebar_status_title.setObjectName("CardTitle")
        self.sidebar_status_text = QLabel(self._t("side_status_body"))
        self.sidebar_status_text.setObjectName("MutedLabel")
        self.sidebar_status_text.setWordWrap(True)
        sidebar_card_layout.addWidget(self.sidebar_status_title)
        sidebar_card_layout.addWidget(self.sidebar_status_text)
        sidebar_layout.addWidget(sidebar_card)

        root_layout.addWidget(sidebar)

        self.main_panel = QWidget()
        self.main_panel.setObjectName("MainPanel")
        self.main_panel.setMinimumWidth(520)
        main_layout = QVBoxLayout(self.main_panel)
        main_layout.setContentsMargins(28, 20, 28, 20)
        main_layout.setSpacing(12)

        header_layout = QHBoxLayout()
        header_text = QVBoxLayout()
        header_text.setSpacing(4)
        self.breadcrumb_label = QLabel("Audio / Mixer")
        self.breadcrumb_label.setObjectName("BreadcrumbLabel")
        self.page_title = QLabel(self._t("page_title"))
        self.page_title.setObjectName("TitleLabel")
        self.page_subtitle = QLabel(self._t("page_subtitle"))
        self.page_subtitle.setObjectName("MutedLabel")
        header_text.addWidget(self.breadcrumb_label)
        header_text.addWidget(self.page_title)
        header_text.addWidget(self.page_subtitle)

        self.refresh_button = QPushButton(self._t("refresh"))
        self.refresh_button.setObjectName("PrimaryButton")
        header_layout.addLayout(header_text, 1)
        header_layout.addWidget(self.refresh_button)
        main_layout.addLayout(header_layout)

        hero_card = QFrame()
        hero_card.setObjectName("HeroCard")
        hero_card.setMaximumHeight(128)
        hero_layout = QHBoxLayout(hero_card)
        hero_layout.setContentsMargins(20, 14, 20, 14)
        hero_layout.setSpacing(18)

        current_box = QVBoxLayout()
        current_box.setSpacing(5)
        self.current_target_label = QLabel(self._t("current_target"))
        self.current_target_label.setObjectName("SectionLabel")
        self.controlled_label = QLabel(self._t("not_selected"))
        self.controlled_label.setObjectName("HeroValue")
        self.status_label = QLabel(self._t("ready"))
        self.status_label.setObjectName("StatusLabel")
        self.status_label.setWordWrap(True)
        current_box.addWidget(self.current_target_label)
        current_box.addWidget(self.controlled_label)
        current_box.addWidget(self.status_label)
        hero_layout.addLayout(current_box, 1)

        volume_box = QVBoxLayout()
        volume_box.setSpacing(6)
        self.volume_caption = QLabel(self._t("volume"))
        self.volume_caption.setObjectName("SectionLabel")
        self.volume_label = QLabel("-")
        self.volume_label.setObjectName("VolumeValue")
        self.volume_bar = QProgressBar()
        self.volume_bar.setObjectName("VolumeBar")
        self.volume_bar.setRange(0, 100)
        self.volume_bar.setTextVisible(False)
        volume_box.addWidget(self.volume_caption)
        volume_box.addWidget(self.volume_label)
        volume_box.addWidget(self.volume_bar)
        hero_layout.addLayout(volume_box)
        main_layout.addWidget(hero_card)

        self.body_layout = QGridLayout()
        self.body_layout.setSpacing(16)

        self.apps_panel = QFrame()
        self.apps_panel.setObjectName("PanelCard")
        self.apps_panel.setMinimumWidth(260)
        apps_layout = QVBoxLayout(self.apps_panel)
        apps_layout.setContentsMargins(18, 18, 18, 18)
        apps_layout.setSpacing(12)
        self.apps_title = QLabel(self._t("apps_title"))
        self.apps_title.setObjectName("CardTitle")
        self.apps_list = QListWidget()
        self.apps_list.setObjectName("AppsList")
        apps_layout.addWidget(self.apps_list, 1)
        apps_layout.insertWidget(0, self.apps_title)
        self.body_layout.addWidget(self.apps_panel, 0, 0)

        self.selected_label = QLabel(self._t("not_selected"))
        self.selected_label.setObjectName("ValueLabel")

        self.target_mode_combo = QComboBox()
        for value, label in TARGET_MODES.items():
            self.target_mode_combo.addItem(self._t(label), value)

        self.step_combo = QComboBox()
        for step in (1, 2, 5, 10):
            self.step_combo.addItem(f"{step}%", step)

        self.hook_mode_combo = QComboBox()
        for value, label in HOOK_MODES.items():
            self.hook_mode_combo.addItem(self._t(label), value)

        self.button_action_combo = QComboBox()
        for value, label in BUTTON_ACTIONS.items():
            self.button_action_combo.addItem(self._t(label), value)

        self.intercept_checkbox = QCheckBox(self._t("intercept_enabled_checkbox"))
        self.autostart_checkbox = QCheckBox(self._t("autostart_checkbox"))
        self.launch_to_tray_checkbox = QCheckBox(self._t("launch_tray_checkbox"))
        self.notifications_checkbox = QCheckBox(self._t("notifications_checkbox"))
        self.priority_edit = QPlainTextEdit()
        self.priority_edit.setObjectName("PriorityEdit")
        self.priority_edit.setPlaceholderText("Spotify.exe\nDiscord.exe\nchrome.exe")
        self.priority_edit.setMaximumHeight(54)
        self.priority_edit.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.priority_edit.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)

        self.test_button = QPushButton(self._t("test_control"))
        self.test_button.setObjectName("PrimaryButton")

        self.settings_panel = QFrame()
        self.settings_panel.setObjectName("PanelCard")
        self.settings_panel.setMinimumWidth(300)
        self.settings_panel.setMaximumWidth(390)
        settings_layout = QVBoxLayout(self.settings_panel)
        settings_layout.setContentsMargins(16, 16, 16, 16)
        settings_layout.setSpacing(10)
        self.settings_title = QLabel(self._t("settings_title"))
        self.settings_title.setObjectName("CardTitle")
        settings_layout.addWidget(self.settings_title)

        settings_scroll = QScrollArea()
        settings_scroll.setObjectName("SettingsScroll")
        settings_scroll.setWidgetResizable(True)
        settings_scroll.setFrameShape(QFrame.Shape.NoFrame)
        settings_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        settings_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        settings_content = QWidget()
        settings_content.setObjectName("SettingsContent")
        settings_content_layout = QVBoxLayout(settings_content)
        settings_content_layout.setContentsMargins(0, 0, 0, 0)
        settings_content_layout.setSpacing(9)

        info_grid = QGridLayout()
        info_grid.setHorizontalSpacing(12)
        info_grid.setVerticalSpacing(4)
        self._add_setting_row(info_grid, 0, "selected", self.selected_label)
        self._add_setting_row(info_grid, 1, "mode", self.target_mode_combo)
        self._add_setting_row(info_grid, 2, "step", self.step_combo)
        self._add_setting_row(info_grid, 3, "hook", self.hook_mode_combo)
        self._add_setting_row(info_grid, 4, "button", self.button_action_combo)
        info_grid.setColumnStretch(1, 1)
        settings_content_layout.addLayout(info_grid)

        switch_box = QFrame()
        switch_box.setObjectName("SwitchBox")
        switch_layout = QVBoxLayout(switch_box)
        switch_layout.setContentsMargins(8, 8, 8, 8)
        switch_layout.setSpacing(3)
        switch_layout.addWidget(self.intercept_checkbox)
        switch_layout.addWidget(self.autostart_checkbox)
        switch_layout.addWidget(self.launch_to_tray_checkbox)
        switch_layout.addWidget(self.notifications_checkbox)
        settings_content_layout.addWidget(switch_box)

        self.priority_label = QLabel(self._t("priority_apps"))
        self.priority_label.setObjectName("SectionLabel")
        settings_content_layout.addWidget(self.priority_label)
        settings_content_layout.addWidget(self.priority_edit)
        settings_scroll.setWidget(settings_content)
        settings_layout.addWidget(settings_scroll, 1)
        settings_layout.addWidget(self.test_button)

        self.body_layout.addWidget(self.settings_panel, 0, 1)
        self.body_layout.setColumnStretch(0, 5)
        self.body_layout.setColumnStretch(1, 4)
        main_layout.addLayout(self.body_layout, 1)

        self.main_scroll = QScrollArea()
        self.main_scroll.setObjectName("MainScroll")
        self.main_scroll.setWidgetResizable(True)
        self.main_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.main_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.main_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.main_scroll.setWidget(self.main_panel)
        root_layout.addWidget(self.main_scroll, 1)
        self.setCentralWidget(central)

        self.toast_frame = QFrame(central)
        self.toast_frame.setObjectName("ToastFrame")
        self.toast_frame.setFixedWidth(320)
        toast_layout = QVBoxLayout(self.toast_frame)
        toast_layout.setContentsMargins(14, 12, 14, 12)
        toast_layout.setSpacing(4)
        self.toast_title = QLabel("KnobMixer")
        self.toast_title.setObjectName("ToastTitle")
        self.toast_message = QLabel("")
        self.toast_message.setObjectName("ToastMessage")
        self.toast_message.setWordWrap(True)
        toast_layout.addWidget(self.toast_title)
        toast_layout.addWidget(self.toast_message)
        self._toast_effect = QGraphicsOpacityEffect(self.toast_frame)
        self._toast_effect.setOpacity(0.0)
        self.toast_frame.setGraphicsEffect(self._toast_effect)
        self.toast_frame.hide()

        QTimer.singleShot(0, self._update_responsive_layout)

    def _add_setting_row(self, layout: QGridLayout, row: int, title_key: str, widget: QWidget) -> None:
        label = QLabel(self._t(title_key))
        label.setObjectName("SettingLabel")
        self._setting_labels[title_key] = label
        layout.addWidget(label, row, 0)
        layout.addWidget(widget, row, 1)

    def _connect_signals(self) -> None:
        self.refresh_button.clicked.connect(self.refresh_sessions)
        self.apps_list.itemSelectionChanged.connect(self._on_app_selection_changed)
        self.step_combo.currentIndexChanged.connect(self._save_volume_step)
        self.hook_mode_combo.currentIndexChanged.connect(self._save_hook_mode)
        self.button_action_combo.currentIndexChanged.connect(self._save_button_action)
        self.target_mode_combo.currentIndexChanged.connect(self._save_target_mode)
        self.language_combo.currentIndexChanged.connect(self._save_language)
        self.intercept_checkbox.toggled.connect(self._on_intercept_toggled)
        self.autostart_checkbox.toggled.connect(self._on_autostart_toggled)
        self.launch_to_tray_checkbox.toggled.connect(
            lambda value: self.settings.set("launch_to_tray", bool(value))
        )
        self.notifications_checkbox.toggled.connect(
            self._on_notifications_toggled
        )
        self.priority_edit.textChanged.connect(self._save_priorities)
        self.test_button.clicked.connect(lambda: self._perform_control("up", "test", require_intercept=False))

        self.keyboard_service.volume_event.connect(self.handle_volume_event)
        self.keyboard_service.switch_requested.connect(self.select_next_app)
        self.keyboard_service.status_changed.connect(self._set_status)
        self.keyboard_service.error.connect(self._set_status)
        self.raw_input_service.volume_event.connect(self.handle_volume_event)
        self.raw_input_service.status_changed.connect(self._set_status)
        self.raw_input_service.error.connect(self._set_status)
        self.update_service.update_available.connect(self._on_update_available)
        self.update_service.update_failed.connect(self._on_update_failed)
        self.update_service.update_progress.connect(self._on_update_progress)
        self.update_button.clicked.connect(self._install_pending_update)
        self.sessions_loaded.connect(self._on_sessions_loaded)
        self.volume_change_finished.connect(self._on_volume_change_finished)
        self.app_mute_finished.connect(self._on_app_mute_finished)

        self.tray_service.open_requested.connect(self.show_from_tray)
        self.tray_service.exit_requested.connect(self.exit_application)
        self.tray_service.refresh_requested.connect(self.refresh_sessions)
        self.tray_service.intercept_toggled.connect(self._on_tray_intercept_toggled)
        self.tray_service.app_selected.connect(self.select_app_by_process)

    def _load_settings_into_ui(self) -> None:
        self.settings.set("intercept_enabled", True)
        self.intercept_checkbox.setChecked(True)
        self.intercept_checkbox.setEnabled(False)
        self.autostart_checkbox.setChecked(self.autostart_service.is_enabled())
        self.launch_to_tray_checkbox.setChecked(self.settings.get_bool("launch_to_tray"))
        self.notifications_checkbox.setChecked(self.settings.get_bool("show_notifications", False))

        self._select_combo_data(self.step_combo, int(self.settings.get("volume_step", 5)))
        self._select_combo_data(self.hook_mode_combo, self.settings.get("hook_mode", "auto"))
        self._select_combo_data(self.target_mode_combo, self.settings.get("target_mode", "selected"))
        self._select_combo_data(self.language_combo, self.language_mode)
        button_action = self._normalize_button_action(self.settings.get("knob_button_action", "play_pause"))
        self.button_action_combo.blockSignals(True)
        self._select_combo_data(self.button_action_combo, button_action)
        self.button_action_combo.blockSignals(False)
        self.settings.set("knob_button_action", button_action)

        priorities = self.settings.get("priority_apps", [])
        self.priority_edit.setPlainText("\n".join(str(item) for item in priorities))
        self._update_selected_label()

    def refresh_sessions(self) -> None:
        if self._refresh_running:
            return
        self._refresh_running = True
        threading.Thread(
            target=self._refresh_sessions_worker,
            name="KnobMixerSessionRefresh",
            daemon=True,
        ).start()

    def _refresh_sessions_worker(self) -> None:
        try:
            self.sessions_loaded.emit(self.audio_service.list_audio_apps())
        except Exception:
            self.logger.exception("Failed to refresh audio sessions")
            self.sessions_loaded.emit([])

    @pyqtSlot(object)
    def _on_sessions_loaded(self, apps: list[AudioApp]) -> None:
        self._refresh_running = False
        self.apps = apps
        selected_process = self.settings.get("selected_process", "")

        self.apps_list.blockSignals(True)
        self.apps_list.clear()
        for app in self.apps:
            item = QListWidgetItem(self._format_app_item(app))
            item.setData(Qt.ItemDataRole.UserRole, app.process_name)
            item.setToolTip(self._format_app_tooltip(app))
            item.setSizeHint(QSize(0, 62))
            self.apps_list.addItem(item)
            if process_names_match(app.process_name, selected_process):
                item.setSelected(True)
                self.apps_list.setCurrentItem(item)
        self.apps_list.blockSignals(False)

        self.tray_service.update_app_menu(self.apps, selected_process)
        self._update_selected_label()
        self.update_target_status()

    def update_target_status(self) -> None:
        target = self._resolve_target_process()
        self.controlled_label.setText(target or self._t("not_selected"))

        if not target:
            self.volume_label.setText("-")
            self._animate_volume_bar(0)
            self.tray_service.set_volume_status(None, "", False)
            self._set_status(self._t("choose_app"))
            return

        app = self._find_cached_app(target)
        if app is None or app.volume_percent is None:
            self.volume_label.setText("-")
            self._animate_volume_bar(0)
            self.tray_service.set_volume_status(None, target, False)
            self._set_status(self._t("app_not_found", target=target))
            return

        percent = app.volume_percent
        muted = " mute" if app.muted else ""
        self.volume_label.setText(f"{percent}%{muted}")
        self._animate_volume_bar(percent)
        self.tray_service.set_volume_status(percent, target, app.muted)
        self._set_status(self._t("intercept_on" if self.intercept_checkbox.isChecked() else "intercept_off"))

    @pyqtSlot(str, str)
    def handle_volume_event(self, action: str, source: str) -> None:
        if not self.intercept_checkbox.isChecked():
            return

        now = time.monotonic()
        debounce = 1.2 if action == "mute" else 0.08
        if action == self._last_event_action and now - self._last_event_time < debounce:
            return
        self._last_event_action = action
        self._last_event_time = now

        self._perform_control(action, source, require_intercept=True)

    @pyqtSlot()
    def select_next_app(self) -> None:
        if not self.apps:
            self.refresh_sessions()
        if not self.apps:
            self._set_status(self._t("no_sessions"))
            return

        current = self.settings.get("selected_process", "")
        next_index = 0
        for index, app in enumerate(self.apps):
            if process_names_match(app.process_name, current):
                next_index = (index + 1) % len(self.apps)
                break

        target = self.apps[next_index].process_name
        self.select_app_by_process(target)

    @pyqtSlot(str)
    def select_app_by_process(self, process_name: str) -> None:
        self.settings.set("selected_process", process_name)
        self.logger.info("Selected application: %s", process_name)
        self._select_combo_data(self.target_mode_combo, "selected")
        self.settings.set("target_mode", "selected")
        self._update_selected_label()

        self.apps_list.blockSignals(True)
        for row in range(self.apps_list.count()):
            item = self.apps_list.item(row)
            item.setSelected(process_names_match(item.data(Qt.ItemDataRole.UserRole), process_name))
            if item.isSelected():
                self.apps_list.setCurrentItem(item)
        self.apps_list.blockSignals(False)

        self.tray_service.update_app_menu(self.apps, process_name)
        self.update_target_status()

    def show_from_tray(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def showEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().showEvent(event)
        self._animate_window_in()

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt override
        super().resizeEvent(event)
        if hasattr(self, "main_scroll"):
            self._update_responsive_layout()
        if hasattr(self, "toast_frame"):
            self._position_toast()

    def exit_application(self) -> None:
        self._is_exiting = True
        self.keyboard_service.stop()
        self.raw_input_service.stop()
        self.tray_service.hide()
        QApplication.quit()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        if self._is_exiting:
            event.accept()
            return
        event.ignore()
        self.hide()

    def _perform_control(self, action: str, source: str, require_intercept: bool) -> None:
        if require_intercept and not self.intercept_checkbox.isChecked():
            return

        if action == "mute":
            button_action = self._normalize_button_action(self.settings.get("knob_button_action", "play_pause"))
            now = time.monotonic()
            if now - self._last_button_time < 1.2:
                return
            self._last_button_time = now

            if button_action == "ignore":
                self._set_status(self._t("knob_button_disabled"))
                self.logger.debug("Knob button ignored from %s", source)
                return

            target = self._resolve_target_process()
            if button_action == "app_mute":
                if not target:
                    self._set_status(self._t("app_not_found_short"))
                    return
                threading.Thread(
                    target=self._app_mute_worker,
                    args=(target, source),
                    name="KnobMixerAppMuteWorker",
                    daemon=True,
                ).start()
                return

            if button_action == "play_pause" and self.media_control_service.press_play_pause():
                self._set_status(self._t("play_pause_sent"))
                self.logger.info("Play/Pause command sent from %s", source)
            else:
                self._set_status(self._t("play_pause_failed"))
            return

        target = self._resolve_target_process()
        if not target:
            self._set_status(self._t("app_not_found_short"))
            return

        step = int(self.settings.get("volume_step", 5)) / 100.0
        if action == "up":
            self._queue_volume_change(target, step, source)
        elif action == "down":
            self._queue_volume_change(target, -step, source)

    def _resolve_target_process(self) -> str | None:
        mode = self.settings.get("target_mode", "selected")
        if mode == "active":
            active = self._foreground_process_name()
            if active and self._find_cached_app(active):
                return active
        if mode == "priority":
            for priority in self._priority_apps():
                app = self._find_cached_app(priority)
                if app:
                    return app.process_name
        selected = self.settings.get("selected_process", "")
        return selected or None

    def _on_app_selection_changed(self) -> None:
        selected_items = self.apps_list.selectedItems()
        if not selected_items:
            return
        process_name = selected_items[0].data(Qt.ItemDataRole.UserRole)
        self.select_app_by_process(process_name)

    def _on_intercept_toggled(self, enabled: bool) -> None:
        if not enabled:
            self.intercept_checkbox.blockSignals(True)
            self.intercept_checkbox.setChecked(True)
            self.intercept_checkbox.blockSignals(False)
            enabled = True

        self.settings.set("intercept_enabled", True)
        self.tray_service.set_intercept_enabled(True)
        self._apply_intercept_mode()
        self.update_target_status()

    def _on_tray_intercept_toggled(self, enabled: bool) -> None:
        if not enabled:
            self.tray_service.set_intercept_enabled(True)
        self._on_intercept_toggled(True)

    def _on_autostart_toggled(self, enabled: bool) -> None:
        if self.autostart_service.set_enabled(bool(enabled)):
            self.settings.set("autostart_enabled", bool(enabled))
        else:
            self.autostart_checkbox.blockSignals(True)
            self.autostart_checkbox.setChecked(not enabled)
            self.autostart_checkbox.blockSignals(False)

    def _on_notifications_toggled(self, enabled: bool) -> None:
        self.settings.set("show_notifications", bool(enabled))
        if enabled:
            self._notify("KnobMixer", self._t("notifications_enabled"), force=True)

    def _save_volume_step(self) -> None:
        self.settings.set("volume_step", int(self.step_combo.currentData()))

    def _save_hook_mode(self) -> None:
        self.settings.set("hook_mode", self.hook_mode_combo.currentData())
        self._apply_intercept_mode()

    def _save_button_action(self) -> None:
        self.settings.set("knob_button_action", self._normalize_button_action(self.button_action_combo.currentData()))

    def _save_target_mode(self) -> None:
        self.settings.set("target_mode", self.target_mode_combo.currentData())
        self.update_target_status()

    def _save_language(self) -> None:
        language_mode = str(self.language_combo.currentData() or "auto")
        if language_mode not in LANGUAGE_MODES:
            language_mode = "auto"
        self.language_mode = language_mode
        self.language = resolve_language(language_mode)
        self.settings.set("language", language_mode)
        self._apply_language()

    def _save_priorities(self) -> None:
        self.settings.set("priority_apps", self._priority_apps())

    def _apply_intercept_mode(self) -> None:
        enabled = True
        mode = self.settings.get("hook_mode", "auto")
        suppress = bool(self.settings.get("suppress_system_volume", True))

        if not enabled:
            self.keyboard_service.stop()
            self.raw_input_service.stop()
            return

        if mode in ("auto", "keyboard"):
            self.keyboard_service.start(suppress_system_volume=suppress)
        else:
            self.keyboard_service.stop()

        if mode in ("auto", "raw_input"):
            self.raw_input_service.start()
        else:
            self.raw_input_service.stop()

    def _priority_apps(self) -> list[str]:
        return [
            line.strip()
            for line in self.priority_edit.toPlainText().splitlines()
            if line.strip()
        ]

    def _update_selected_label(self) -> None:
        selected = self.settings.get("selected_process", "")
        self.selected_label.setText(selected or self._t("not_selected"))
        if hasattr(self, "tray_service"):
            self.tray_service.set_intercept_enabled(self.intercept_checkbox.isChecked())

    def _set_status(self, message: str) -> None:
        self.status_label.setText(message)

    def _notify(self, title: str, message: str, force: bool = False) -> None:
        if not force and not self.settings.get_bool("show_notifications", False):
            return
        now = time.monotonic()
        if not force and now - self._last_notification_time < 1.5:
            return
        self._last_notification_time = now
        self._show_toast(title, message)

    def _queue_volume_change(self, target: str, delta: float, source: str) -> None:
        with self._volume_lock:
            if self._volume_pending_target and not process_names_match(self._volume_pending_target, target):
                self._volume_pending_delta = 0.0
            self._volume_pending_target = target
            self._volume_pending_delta += delta
            self._volume_pending_source = source

            if self._volume_worker_running:
                return
            self._volume_worker_running = True

        threading.Thread(
            target=self._volume_worker,
            name="KnobMixerVolumeWorker",
            daemon=True,
        ).start()

    def _volume_worker(self) -> None:
        while True:
            with self._volume_lock:
                target = self._volume_pending_target
                delta = self._volume_pending_delta
                source = self._volume_pending_source
                self._volume_pending_target = None
                self._volume_pending_delta = 0.0
                self._volume_pending_source = ""

                if not target or abs(delta) < 0.0001:
                    self._volume_worker_running = False
                    return

            try:
                result = self.audio_service.change_app_volume(target, delta)
                if result is None:
                    payload = {"ok": False, "target": target}
                else:
                    volume, changed = result
                    payload = {
                        "ok": True,
                        "target": target,
                        "volume": volume,
                        "changed": changed,
                        "source": source,
                    }
            except Exception as exc:
                self.logger.exception("Volume worker failed")
                payload = {"ok": False, "target": target, "error": str(exc)}

            self.volume_change_finished.emit(payload)

    @pyqtSlot(object)
    def _on_volume_change_finished(self, payload: dict) -> None:
        target = str(payload.get("target") or "")
        if not payload.get("ok"):
            self._set_status(self._t("app_not_found", target=target))
            self.tray_service.set_volume_status(None, target, False)
            return

        volume = float(payload["volume"])
        changed = int(payload["changed"])
        percent = round(volume * 100)
        app = self._find_cached_app(target)
        if app:
            app.volume = volume
            self._update_app_row(app)

        self.volume_label.setText(f"{percent}%")
        self._animate_volume_bar(percent)
        self.tray_service.set_volume_status(percent, target, app.muted if app else False)
        self._set_status(self._t("volume_changed", target=target, percent=percent, changed=changed))
        self.logger.info("Volume changed from %s for %s to %s%%", payload.get("source"), target, percent)

    def _app_mute_worker(self, target: str, source: str) -> None:
        try:
            result = self.audio_service.toggle_app_mute(target)
            if result is None:
                payload = {"ok": False, "target": target}
            else:
                muted, changed = result
                payload = {
                    "ok": True,
                    "target": target,
                    "muted": muted,
                    "changed": changed,
                    "source": source,
                }
        except Exception as exc:
            self.logger.exception("App mute worker failed")
            payload = {"ok": False, "target": target, "error": str(exc)}
        self.app_mute_finished.emit(payload)

    @pyqtSlot(object)
    def _on_app_mute_finished(self, payload: dict) -> None:
        target = str(payload.get("target") or "")
        if not payload.get("ok"):
            self._set_status(self._t("app_not_found", target=target))
            return

        muted = bool(payload["muted"])
        changed = int(payload["changed"])
        app = self._find_cached_app(target)
        if app:
            app.muted = muted
            self._update_app_row(app)
            self.tray_service.set_volume_status(app.volume_percent, target, muted)

        state = "mute" if muted else "unmute"
        self._set_status(self._t("mute_state", target=target, state=state, changed=changed))
        self.logger.info("Mute changed from %s for %s to %s", payload.get("source"), target, muted)

    @pyqtSlot(object)
    def _on_update_available(self, update: UpdateInfo) -> None:
        self._pending_update = update
        self._update_installing = False
        self.update_title_label.setText(self._t("update_available_title", version=update.version))
        self.update_message_label.setText(self._t("update_available_message"))
        self.update_progress_bar.setRange(0, 100)
        self.update_progress_bar.setValue(0)
        self.update_progress_bar.setVisible(False)
        self.update_button.setText(self._t("download"))
        self.update_button.setEnabled(True)
        self._show_update_card()
        self._set_status(self._t("update_available_status", version=update.version))

    @pyqtSlot()
    def _install_pending_update(self) -> None:
        if not self._pending_update or self._update_installing:
            return
        update = self._pending_update
        self._update_installing = True
        self.update_button.setEnabled(False)
        self.update_button.setText(self._t("downloading"))
        self.update_progress_bar.setRange(0, 0)
        self.update_progress_bar.setVisible(True)
        self.update_message_label.setText(self._t("preparing_download"))
        self._set_status(self._t("downloading_update", version=update.version))
        self.update_service.install_update(update)

    @pyqtSlot(int, str)
    def _on_update_progress(self, percent: int, message: str) -> None:
        self._show_update_card()
        self.update_progress_bar.setVisible(True)
        if percent <= 0:
            self.update_progress_bar.setRange(0, 0)
        else:
            self.update_progress_bar.setRange(0, 100)
            self._animate_update_progress(percent)
        self.update_message_label.setText(message)
        self._set_status(message)

    @pyqtSlot(str)
    def _on_update_failed(self, error: str) -> None:
        self._set_status(self._t("update_failed_status", error=error))
        if self._update_installing:
            self._update_installing = False
        self._show_update_card()
        self.update_title_label.setText(self._t("update_failed_title"))
        self.update_message_label.setText(error)
        self.update_progress_bar.setVisible(False)
        self.update_button.setText(self._t("retry"))
        self.update_button.setEnabled(self._pending_update is not None)

    def _apply_language(self) -> None:
        if hasattr(self, "tray_service"):
            self.tray_service.set_language(self.language)
            self.tray_service.update_app_menu(self.apps, self.settings.get("selected_process", ""))
        if hasattr(self.update_service, "set_language"):
            self.update_service.set_language(self.language)

        self.brand_subtitle.setText(self._t("brand_subtitle"))
        self.language_card_title.setText(self._t("language"))
        self.sidebar_status_title.setText(self._t("side_status_title"))
        self.sidebar_status_text.setText(self._t("side_status_body"))
        self.page_title.setText(self._t("page_title"))
        self.page_subtitle.setText(self._t("page_subtitle"))
        self.refresh_button.setText(self._t("refresh"))
        self.current_target_label.setText(self._t("current_target"))
        self.volume_caption.setText(self._t("volume"))
        self.apps_title.setText(self._t("apps_title"))
        self.settings_title.setText(self._t("settings_title"))
        self.priority_label.setText(self._t("priority_apps"))
        self.test_button.setText(self._t("test_control"))
        self.intercept_checkbox.setText(self._t("intercept_enabled_checkbox"))
        self.autostart_checkbox.setText(self._t("autostart_checkbox"))
        self.launch_to_tray_checkbox.setText(self._t("launch_tray_checkbox"))
        self.notifications_checkbox.setText(self._t("notifications_checkbox"))

        for key, label in self._setting_labels.items():
            label.setText(self._t(key))

        self._rebuild_combo(self.target_mode_combo, TARGET_MODES, self.settings.get("target_mode", "selected"))
        self._rebuild_combo(self.hook_mode_combo, HOOK_MODES, self.settings.get("hook_mode", "auto"))
        self._rebuild_combo(
            self.button_action_combo,
            BUTTON_ACTIONS,
            self._normalize_button_action(self.settings.get("knob_button_action", "play_pause")),
        )
        self._rebuild_combo(
            self.language_combo,
            {mode: mode for mode in LANGUAGE_MODES},
            self.language_mode,
        )

        if self._pending_update:
            if self._update_installing:
                self.update_button.setText(self._t("downloading"))
            else:
                self.update_title_label.setText(
                    self._t("update_available_title", version=self._pending_update.version)
                )
                self.update_message_label.setText(self._t("update_available_message"))
                self.update_button.setText(self._t("download"))
        else:
            self.update_title_label.setText(self._t("update_available_title", version=""))
            self.update_button.setText(self._t("download"))

        self._update_selected_label()
        self.update_target_status()

    def _update_responsive_layout(self) -> None:
        if not hasattr(self, "main_scroll"):
            return

        compact = self.width() < 1000
        if compact == self._compact_body_layout:
            return

        self._compact_body_layout = compact
        self.body_layout.removeWidget(self.apps_panel)
        self.body_layout.removeWidget(self.settings_panel)

        if compact:
            self.main_panel.setMinimumWidth(520)
            self.apps_panel.setMinimumWidth(300)
            self.settings_panel.setMinimumWidth(300)
            self.settings_panel.setMaximumWidth(16777215)
            self.body_layout.addWidget(self.apps_panel, 0, 0)
            self.body_layout.addWidget(self.settings_panel, 1, 0)
            self.body_layout.setColumnStretch(0, 1)
            self.body_layout.setColumnStretch(1, 0)
        else:
            self.main_panel.setMinimumWidth(520)
            self.apps_panel.setMinimumWidth(260)
            self.settings_panel.setMinimumWidth(300)
            self.settings_panel.setMaximumWidth(390)
            self.body_layout.addWidget(self.apps_panel, 0, 0)
            self.body_layout.addWidget(self.settings_panel, 0, 1)
            self.body_layout.setColumnStretch(0, 5)
            self.body_layout.setColumnStretch(1, 4)

    def _animate_window_in(self) -> None:
        self._window_animation = QPropertyAnimation(self, b"windowOpacity", self)
        self._window_animation.setDuration(160)
        self._window_animation.setStartValue(0.0)
        self._window_animation.setEndValue(1.0)
        self._window_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._window_animation.start()

    def _show_update_card(self) -> None:
        if self.update_card.isVisible():
            return
        effect = QGraphicsOpacityEffect(self.update_card)
        self.update_card.setGraphicsEffect(effect)
        self.update_card.setVisible(True)
        self._update_card_animation = QPropertyAnimation(effect, b"opacity", self)
        self._update_card_animation.setDuration(180)
        self._update_card_animation.setStartValue(0.0)
        self._update_card_animation.setEndValue(1.0)
        self._update_card_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._update_card_animation.start()

    def _animate_volume_bar(self, value: int) -> None:
        target = max(0, min(100, int(value)))
        self._volume_animation = QPropertyAnimation(self.volume_bar, b"value", self)
        self._volume_animation.setDuration(140)
        self._volume_animation.setStartValue(self.volume_bar.value())
        self._volume_animation.setEndValue(target)
        self._volume_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._volume_animation.start()

    def _animate_update_progress(self, value: int) -> None:
        target = max(0, min(100, int(value)))
        self._update_progress_animation = QPropertyAnimation(self.update_progress_bar, b"value", self)
        self._update_progress_animation.setDuration(160)
        self._update_progress_animation.setStartValue(self.update_progress_bar.value())
        self._update_progress_animation.setEndValue(target)
        self._update_progress_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._update_progress_animation.start()

    def _show_toast(self, title: str, message: str) -> None:
        if not hasattr(self, "toast_frame") or self._toast_effect is None or self._toast_hide_timer is None:
            return

        self.toast_title.setText(title)
        self.toast_message.setText(message)
        self.toast_frame.adjustSize()
        self._position_toast()
        self.toast_frame.show()
        self.toast_frame.raise_()

        if self._toast_animation:
            self._toast_animation.stop()

        self._toast_animation = QPropertyAnimation(self._toast_effect, b"opacity", self)
        self._toast_animation.setDuration(140)
        self._toast_animation.setStartValue(self._toast_effect.opacity())
        self._toast_animation.setEndValue(1.0)
        self._toast_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._toast_animation.start()
        self._toast_hide_timer.start(2200)

    def _hide_toast(self) -> None:
        if not hasattr(self, "toast_frame") or self._toast_effect is None:
            return

        if self._toast_animation:
            self._toast_animation.stop()

        self._toast_animation = QPropertyAnimation(self._toast_effect, b"opacity", self)
        self._toast_animation.setDuration(180)
        self._toast_animation.setStartValue(self._toast_effect.opacity())
        self._toast_animation.setEndValue(0.0)
        self._toast_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._toast_animation.finished.connect(self.toast_frame.hide)
        self._toast_animation.start()

    def _position_toast(self) -> None:
        if not hasattr(self, "toast_frame") or self.centralWidget() is None:
            return

        margin = 18
        width = min(320, max(240, self.centralWidget().width() - margin * 2))
        self.toast_frame.setFixedWidth(width)
        self.toast_frame.adjustSize()
        x = self.centralWidget().width() - self.toast_frame.width() - margin
        y = margin
        self.toast_frame.move(max(margin, x), y)

    def _rebuild_combo(self, combo: QComboBox, labels: dict[str, str], selected_value) -> None:
        combo.blockSignals(True)
        combo.clear()
        for value, key in labels.items():
            combo.addItem(self._t(key), value)
        self._select_combo_data(combo, selected_value)
        combo.blockSignals(False)

    def _t(self, key: str, **values: object) -> str:
        return tr(self.language, key, **values)

    def _select_combo_data(self, combo: QComboBox, value) -> None:
        index = combo.findData(value)
        if index >= 0:
            combo.setCurrentIndex(index)

    def _format_app_item(self, app: AudioApp) -> str:
        volume = f"{app.volume_percent}%" if app.volume_percent is not None else "-"
        muted = " muted" if app.muted else ""
        title = app.display_name or app.process_name
        if title.lower() == app.process_name.lower():
            title = app.process_name
        details = f"{app.process_name}  |  {volume}{muted}  |  {app.session_count} {self._t('session_short')}"
        return f"{title}\n{details}"

    def _format_app_tooltip(self, app: AudioApp) -> str:
        pids = ", ".join(str(pid) for pid in app.pids) if app.pids else "-"
        return f"Process: {app.process_name}\nPID: {pids}\nSessions: {app.session_count}"

    def _find_cached_app(self, process_name: str | None) -> AudioApp | None:
        for app in self.apps:
            if process_names_match(app.process_name, process_name):
                return app
        return None

    def _normalize_button_action(self, action: str | None) -> str:
        if action == "pause":
            return "play_pause"
        if action in BUTTON_ACTIONS:
            return str(action)
        return "play_pause"

    def _update_app_row(self, app: AudioApp) -> None:
        for row in range(self.apps_list.count()):
            item = self.apps_list.item(row)
            if process_names_match(item.data(Qt.ItemDataRole.UserRole), app.process_name):
                item.setText(self._format_app_item(app))
                item.setToolTip(self._format_app_tooltip(app))
                return

    def _foreground_process_name(self) -> str | None:
        try:
            import win32gui
            import win32process

            hwnd = win32gui.GetForegroundWindow()
            if not hwnd:
                return None
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            if not pid:
                return None
            return psutil.Process(pid).name()
        except Exception:
            self.logger.debug("Failed to resolve foreground process", exc_info=True)
            return None
