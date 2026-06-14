from __future__ import annotations

import locale


LANGUAGE_MODES = ("auto", "ru", "en")


TRANSLATIONS = {
    "ru": {
        "auto": "Авто",
        "ru": "Русский",
        "en": "English",
        "brand_subtitle": "громкость приложений",
        "side_status_title": "Статус",
        "side_status_body": "Перехват всегда активен. Закрытие окна прячет приложение в трей.",
        "page_title": "Панель управления",
        "page_subtitle": "Выберите приложение, а ручка громкости будет управлять только им.",
        "refresh": "Обновить",
        "current_target": "Сейчас управляется",
        "volume": "Громкость",
        "apps_title": "Активные приложения со звуком",
        "settings_title": "Настройки",
        "selected": "Выбрано",
        "mode": "Режим",
        "step": "Шаг",
        "hook": "Перехват",
        "button": "Кнопка",
        "language": "Язык",
        "intercept_enabled_checkbox": "Включить перехват регулятора",
        "autostart_checkbox": "Запускать вместе с Windows",
        "launch_tray_checkbox": "Запускать сразу в трее",
        "notifications_checkbox": "Показывать уведомления",
        "priority_apps": "Приоритет приложений",
        "test_control": "Проверить управление",
        "not_selected": "Не выбрано",
        "ready": "Готово",
        "choose_app": "Выберите приложение или настройте режим приоритета",
        "app_not_found": "Приложение не найдено: {target}",
        "app_not_found_short": "Приложение не найдено",
        "intercept_on": "Перехват включён",
        "intercept_off": "Перехват выключен",
        "no_sessions": "Нет активных аудиосессий для переключения",
        "knob_button_disabled": "Кнопка регулятора отключена",
        "play_pause_sent": "Отправлена команда Play/Pause",
        "play_pause_failed": "Не удалось отправить Play/Pause",
        "notifications_enabled": "Уведомления включены",
        "mute_state": "{target}: {state} ({changed} сесс.)",
        "volume_changed": "{target}: {percent}% ({changed} сесс.)",
        "update_available_title": "Обновление {version}",
        "update_available_message": "Новая версия готова к установке.",
        "download": "Скачать",
        "downloading": "Загрузка...",
        "preparing_download": "Подготовка загрузки...",
        "downloading_update": "Скачиваю обновление {version}...",
        "update_available_status": "Доступно обновление {version}",
        "update_failed_status": "Не удалось обновиться: {error}",
        "update_failed_title": "Обновление не установлено",
        "retry": "Повторить",
        "update_prepare": "Подготовка обновления...",
        "update_extracting": "Распаковка обновления...",
        "update_restart": "Перезапуск KnobMixer...",
        "update_download_percent": "Загрузка обновления... {percent}%",
        "update_download_generic": "Загрузка обновления...",
        "update_only_exe": "Автообновление работает только в собранном exe.",
        "hook_mode_auto": "Авто",
        "hook_mode_keyboard": "Keyboard Hook",
        "hook_mode_raw_input": "Raw Input / HID",
        "target_mode_selected": "Выбранное приложение",
        "target_mode_active": "Активное приложение со звуком",
        "target_mode_priority": "Приоритет приложений",
        "button_action_play_pause": "Play / Pause",
        "button_action_app_mute": "Mute приложения",
        "button_action_ignore": "Не трогать",
        "tray_open": "Открыть",
        "tray_intercept_on": "Перехват включён",
        "tray_intercept_off": "Перехват выключен",
        "tray_choose_app": "Выбрать приложение",
        "tray_refresh": "Обновить список приложений",
        "tray_exit": "Выход",
        "tray_no_sessions": "Нет активных аудиосессий",
        "tray_audio": "звук",
        "tray_muted": " mute",
        "session_short": "сесс.",
    },
    "en": {
        "auto": "Auto",
        "ru": "Russian",
        "en": "English",
        "brand_subtitle": "per-app volume",
        "side_status_title": "Status",
        "side_status_body": "Interception is always active. Closing the window sends the app to tray.",
        "page_title": "Control panel",
        "page_subtitle": "Pick an app and the volume knob will control only that app.",
        "refresh": "Refresh",
        "current_target": "Current target",
        "volume": "Volume",
        "apps_title": "Active audio apps",
        "settings_title": "Settings",
        "selected": "Selected",
        "mode": "Mode",
        "step": "Step",
        "hook": "Hook",
        "button": "Button",
        "language": "Language",
        "intercept_enabled_checkbox": "Enable volume knob interception",
        "autostart_checkbox": "Start with Windows",
        "launch_tray_checkbox": "Start in tray",
        "notifications_checkbox": "Show notifications",
        "priority_apps": "Priority apps",
        "test_control": "Test control",
        "not_selected": "Not selected",
        "ready": "Ready",
        "choose_app": "Select an app or configure priority mode",
        "app_not_found": "App not found: {target}",
        "app_not_found_short": "App not found",
        "intercept_on": "Interception enabled",
        "intercept_off": "Interception disabled",
        "no_sessions": "No active audio sessions to switch to",
        "knob_button_disabled": "Knob button disabled",
        "play_pause_sent": "Play/Pause command sent",
        "play_pause_failed": "Failed to send Play/Pause",
        "notifications_enabled": "Notifications enabled",
        "mute_state": "{target}: {state} ({changed} sess.)",
        "volume_changed": "{target}: {percent}% ({changed} sess.)",
        "update_available_title": "Update {version}",
        "update_available_message": "A new version is ready to install.",
        "download": "Download",
        "downloading": "Downloading...",
        "preparing_download": "Preparing download...",
        "downloading_update": "Downloading update {version}...",
        "update_available_status": "Update {version} available",
        "update_failed_status": "Update failed: {error}",
        "update_failed_title": "Update was not installed",
        "retry": "Retry",
        "update_prepare": "Preparing update...",
        "update_extracting": "Extracting update...",
        "update_restart": "Restarting KnobMixer...",
        "update_download_percent": "Downloading update... {percent}%",
        "update_download_generic": "Downloading update...",
        "update_only_exe": "Auto-update works only in the packaged exe.",
        "hook_mode_auto": "Auto",
        "hook_mode_keyboard": "Keyboard Hook",
        "hook_mode_raw_input": "Raw Input / HID",
        "target_mode_selected": "Selected app",
        "target_mode_active": "Active audio app",
        "target_mode_priority": "Priority apps",
        "button_action_play_pause": "Play / Pause",
        "button_action_app_mute": "App mute",
        "button_action_ignore": "Ignore",
        "tray_open": "Open",
        "tray_intercept_on": "Interception enabled",
        "tray_intercept_off": "Interception disabled",
        "tray_choose_app": "Choose app",
        "tray_refresh": "Refresh app list",
        "tray_exit": "Exit",
        "tray_no_sessions": "No active audio sessions",
        "tray_audio": "audio",
        "tray_muted": " muted",
        "session_short": "sess.",
    },
}


def detect_system_language() -> str:
    try:
        import ctypes

        language_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        primary_language = language_id & 0x3FF
        if primary_language == 0x19:
            return "ru"
    except Exception:
        pass

    system_locale = locale.getlocale()[0] or locale.getdefaultlocale()[0] or ""
    return "ru" if system_locale.lower().startswith("ru") else "en"


def resolve_language(mode: str | None) -> str:
    if mode == "ru":
        return "ru"
    if mode == "en":
        return "en"
    return detect_system_language()


def tr(language: str, key: str, **values: object) -> str:
    text = TRANSLATIONS.get(language, TRANSLATIONS["en"]).get(key)
    if text is None:
        text = TRANSLATIONS["en"].get(key, key)
    return text.format(**values)
