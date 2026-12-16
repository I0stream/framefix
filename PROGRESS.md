# Framefix verification log

## SteamOS VR 0.5.11 · SteamVR 2.19.5 · Frametop 0.4.2

- Verified the release archive, embedded image and speech models. User services installed and autostart dry run passed.
- Confirmed two 1920×1080 KWin outputs across a 3840×1080 desktop. A live test switched to Focus, verified a floating test dialog and returned to Work. An intermittent desktop lookup error needs further testing.
- Verified temporary hiding of both desktop panels through Frametop. The service loaded HEY FRAME with sounds enabled and reported the microphone open.
- 47 upstream and 8 Framefix tests passed. Tests include direct voice dispatch, isolated layout seeding and mock Codex session resume.
- Pending physical checks include wake detection and audible feedback, controller dictation, persistence after restart and reboot, and camera passthrough. Live Codex execution and spoken responses remain unverified.

## Browser and playback
Verified that Open Browser activated an existing floating Chromium window without creating a new one. Desktop panels stayed concealed. Pause Spotify resolved to a playing native desktop Chromium session in a dry run. No playback change was sent.
