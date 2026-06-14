# KnobMixer

[![Build Windows exe](https://github.com/vtaeely/KnobMixer/actions/workflows/build-windows.yml/badge.svg)](https://github.com/vtaeely/KnobMixer/actions/workflows/build-windows.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-lightgrey.svg)](#требования)

<p align="center">
  <img src="app/assets/logo.png" alt="KnobMixer logo" width="620">
</p>

**KnobMixer** — небольшое Windows-приложение, которое заставляет клавиши громкости, `Fn`-комбинации, медиакнопки и поддерживаемые USB-регуляторы менять громкость выбранного приложения, а не общую громкость Windows.

Приложение не привязано к Ajazz AK820. Оно рассчитано на любые клавиатуры и контроллеры, которые отправляют стандартные события громкости Windows или HID Consumer Control.

[English README](README.md)

## Текущая версия

`0.1.1`

В этой версии упор сделан на стабильную кнопку `Play / Pause`, меньше шума от уведомлений, автообновление из приложения и новый читаемый логотип.

## Что делает приложение

Обычно `Volume Up`, `Volume Down` и `Mute` меняют master volume Windows. KnobMixer перехватывает эти события и применяет их к выбранному аудиопроцессу:

```text
Выбрано: Spotify.exe

Volume Up          -> увеличить только Spotify
Volume Down        -> уменьшить только Spotify
Mute / нажатие ручки -> Play/Pause по умолчанию
```

Громкость отдельных приложений меняется через Windows Core Audio API, `pycaw` и `comtypes`. Если у процесса несколько аудиосессий, KnobMixer управляет всеми подходящими сессиями сразу.

## Возможности

- Показывает активные аудиосессии Windows.
- Управляет Spotify, Discord, браузерами, играми и другими приложениями со звуком.
- Поддерживает `VK_VOLUME_UP`, `VK_VOLUME_DOWN` и `VK_VOLUME_MUTE`.
- Поддерживает Raw Input / HID для многих мультимедийных клавиатур, макропадов и USB-регуляторов.
- Держит перехват громкости включённым всё время, пока приложение запущено.
- Позволяет выбрать действие кнопки регулятора: `Play / Pause`, mute выбранного приложения или игнор.
- Поддерживает режим выбранного приложения, активного приложения со звуком и приоритета приложений.
- Показывает текущий процент громкости в иконке трея и tooltip.
- При закрытии окна уходит в трей; полностью закрывается только через пункт `Выход`.
- Использует внутренние уведомления внутри окна, а не Windows-уведомления.
- По умолчанию уведомления выключены, чтобы не было спама и лагов.
- Проверяет обновления через GitHub Releases и умеет скачать/установить новую сборку из приложения.
- Имеет тёмный адаптивный интерфейс на PyQt6.
- Поддерживает русский и английский язык; язык автоматически выбирается по языку Windows, если не задан вручную.

## Требования

- Windows 10 или Windows 11.
- Python 3.11 или 3.12 для запуска из исходников.
- Запуск от администратора может понадобиться, если целевое приложение запущено с повышенными правами или Windows блокирует ввод устройства.

## Запуск из исходников

```bat
git clone https://github.com/vtaeely/KnobMixer.git
cd KnobMixer
py -3.12 -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

Python 3.11 тоже подходит:

```bat
py -3.11 -m venv venv
```

## Сборка EXE

```bat
build.bat
```

Готовый файл появится здесь:

```text
dist\KnobMixer.exe
```

PyInstaller собирает приложение в оконном режиме, поэтому при обычном запуске не должно открываться окно консоли. Обновлятор тоже использует тихий helper для перезапуска без видимого `cmd`.

## Обновления

KnobMixer проверяет последний релиз здесь:

```text
https://github.com/vtaeely/KnobMixer/releases
```

Чтобы обновление в один клик работало, прикрепи к GitHub Release Windows-сборку. Рекомендуемые имена ассетов:

```text
KnobMixer-windows-x64.zip
KnobMixer.exe
```

Если используется `.zip`, внутри должен лежать `KnobMixer.exe`.

## Режимы перехвата

- `Auto`: запускает keyboard hook и Raw Input listener, где это возможно.
- `Keyboard Hook`: ловит обычные события клавиш громкости Windows и чаще всего может подавить изменение master volume.
- `Raw Input / HID`: слушает HID Consumer Control устройства, которые могут не приходить как обычные клавиши.

Windows иногда успевает обработать HID-событие громкости раньше пользовательского приложения. Тогда KnobMixer всё равно может менять громкость выбранного приложения, но master volume Windows тоже может сдвинуться.

## Настройки и логи

Настройки хранятся в JSON.

Запуск из исходников:

```text
settings.json
logs\app.log
```

Собранный `.exe`:

```text
%APPDATA%\KnobMixer\settings.json
%APPDATA%\KnobMixer\logs\app.log
```

Автозапуск записывается в реестр текущего пользователя:

```text
HKCU\Software\Microsoft\Windows\CurrentVersion\Run
```

## Если что-то не работает

Если громкость выбранного приложения меняется, но общая громкость Windows тоже двигается:

1. Попробуй режим `Keyboard Hook`.
2. Перезапусти KnobMixer от имени администратора.
3. Попробуй режим `Raw Input / HID`.
4. Если у устройства есть фирменная программа, переназначь ручку на обычные клавиши громкости.

Если приложения нет в списке, включи в нём звук и обнови список. Windows показывает только процессы, у которых есть активная аудиосессия.

## Важно

Некоторые антивирусы могут ругаться на `.exe`, собранный через PyInstaller, потому что приложение использует keyboard hook и Raw Input. Исходный код открыт, поэтому сборку можно проверить или пересобрать вручную.

## Лицензия

MIT License. Смотри [LICENSE](LICENSE).
