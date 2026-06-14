# Changelog

## Unreleased

- No changes yet.

## 0.1.1 - 2026-05-31

- Reworked the knob button action to send a native Windows `Play/Pause` key through `SendInput`.
- Fixed the x64 `SendInput` structure size that caused `WinError 87`.
- Added a `keybd_event` fallback for media `Play/Pause`.
- Added a `Knob button` setting: Play/Pause, app mute, or ignore.
- Removed tray notifications for volume/app changes.
- Reworked the tray percentage icon with larger high-contrast text.
- Made media pause dispatch non-blocking to avoid UI hangs.
- Moved audio session refresh and volume changes off the UI thread.
- Added live volume percentage in the tray icon and tooltip.
- Added a test notification when tray notifications are enabled.
- Added update checks through GitHub Releases.
- Added one-click download/install flow for release assets.
- Added a release workflow that uploads `KnobMixer-windows-x64.zip`.
- Changed wheel press / `Mute` handling to send media pause instead of muting the selected app.
- Disabled notifications by default.
- Stopped showing notifications for volume ticks.
- Kept knob interception always on.
- Added the new KnobMixer logo to app assets and package metadata.
- Switched user-facing notifications to in-app toasts instead of Windows tray balloons.
- Reworked update restart to avoid showing a command prompt window.
