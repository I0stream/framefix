# Frametop screen recovery and controls

Run these commands from the Framefix checkout with SteamVR and Frametop’s screens desktop running. Choose **In the Room** for desktop screens. These controls manage desktop displays only. Floating apps, remote displays and Native Desktop keep their own controls.

- Face forward and run `./reset-link reset`. The main and first secondary display, when available, appear side by side at eye height. Their centres are five feet away. A third display hides. The reset ignores previous positions and keeps widths and curves. Frametop’s own Meta+Shift+R shortcut still uses its original group reset.
- Run `./reset-link controls` in a terminal. Click **×** above the upper right corner of a secondary display to hide it. Apps keep running on that output. Click **+** above the main display’s right corner to reveal the next hidden display. Each change arranges the row again around your current view. The main display has no close button. The plus disappears when all configured displays are visible.
- To use three, save work first. Configure three desktop screens in Frametop Display Settings at a convenient break. Changing the output count restarts the desktop and closes its windows. The helper never performs this restart. Run reset to start with two. With three visible the main screen sits in the middle.
- Stop the buttons with `systemctl --user stop framefix-controls.service`. Reapply a saved layout in Frametop to restore its positions. Unsaved positions are discarded by reset. Use `./reset-link add` to reveal a hidden display without the buttons.

## SteamVR button experiment

Run `./reset-link probe`, wait for Ready and press Reset Position once. Only SteamVR should move. If the probe reports dashboard, try `./reset-link dashboard` and press once after Ready. The listener runs the same fresh arrangement once on a matching event. The other test modes are `standing` and `seated`. These can also fire on unrelated tracking changes. Each listener expires after one minute or stops with `systemctl --user stop framefix-reset.service`. No matching event means the button link is unavailable. Use the manual reset.

No listener starts automatically. Check controller clicks, placement and smoothness on the headset before relying on the controls.
