# FRAMEFIX 🚀

**[Voice command sheet](COMMANDS.md)** · [Setup](#build-it) · [Roadmap](ROADMAP.md)
### Two monitors. Zero monitor arms. An absolutely insufferable team of visionaries.

We looked at the Steam Frame, looked at the empty air in front of us, and had a thought so profound we had to sit down. **What if that was our entire desk?**

Now we can hang two 1080p displays in midair, float a window off the desktop, switch workspaces by voice, and ask Codex a question without keeping a terminal open. Then we say **“Frame”**, hear the chime, say **“hide screens”**, and our entire monitor budget disappears.

Yes, we put a voice command on the thing we just spent hours building so we could make it go away. **Visionaries.** Please allow a moment for the applause to die down.

## What actually works

We’ve run two independent outputs, switched Work → Focus → Work, and verified a floating window on Steam Frame. The local wake detector and chime are configured. The Codex bridge is a read-only prototype. Physical wake accuracy, reboot restoration and Arcturus compatibility still need headset testing. Remote networking, depth occlusion and spatial speakers are on the [roadmap](ROADMAP.md). Even geniuses need a backlog.

## Christmas snow experiment

Live snow is disabled after a reported headset reset during preview. Both preview and December 25 start exit before building or contacting SteamVR. There is no login job. Use `./snow stop` for an existing transient service. After a reset no stop is needed.

Run `bash test-snow` to check the launcher lockout in isolation. It exits silently on success. `./snow test` checks synthetic geometry and motion with g++, Frametop headers and the installed OpenVR library. Neither check verifies headset stability.

## Build it

On a Steam Frame with SteamOS VR, SteamVR, Python 3, Podman, curl and unzip, clone this repository into a permanent location. Review [install](install) before running it. It downloads the pinned Frametop release and local models, sets the desktop launcher, registers a pointer driver and enables user services. Budget several GB of free space. Save your work before restarting SteamVR.

```bash
git clone https://github.com/I0stream/framefix.git
cd framefix
./install
./configure
./check ~/.local/share/frametop/releases/current
```

Restart SteamVR to load the input relay and driver. A fresh configuration enables local microphone listening. The first two profiles are created only when no layout exists.

## The other visionaries

| Project | Role in the build |
| --- | --- |
| [Frametop v0.4.2](https://github.com/Frametop/frametop/tree/v0.4.2) | The foundation. Desktop, compositor for the desktop panels, profiles, pointer, voice daemon, sounds and settings. Our installer downloads its official release. |
| [Podman](https://github.com/containers/podman) and [Distrobox](https://github.com/89luca89/distrobox) | Rootless container runtime and integration used by Frametop |
| [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), [Parakeet](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3), [Silero VAD](https://github.com/snakers4/silero-vad) and [whisper.cpp](https://github.com/ggml-org/whisper.cpp) | Local speech components supplied through Frametop |
| [Framecorder](https://github.com/coah80/framecorder) and [FFmpeg](https://ffmpeg.org/) | Optional capture tools. Install Framecorder separately with its panel helper. Framefix uses its CLI at `~/.local/bin/framecorder` and the system FFmpeg for screenshots. |
| [OpenAI Codex](https://github.com/openai/codex) | Optional. Install and sign in separately. The bridge expects the CLI at `~/.local/bin/codex`. |
| [Frametop Mac host kit](https://github.com/Frametop/frametop/tree/v0.4.2/host/macos) and [Windows host kit](https://github.com/Frametop/frametop/tree/v0.4.2/host/windows) | Optional upstream companions for remote displays. Keep hosts private. |

The [research list](ROADMAP.md) covers Tailscale, FrameDock, Arcturus and experimental passthrough projects. Third-party code and models remain under their respective licenses.

## Your impossibly excellent desktop

Frametop Settings is the control panel for displays, layout profiles, voice, controller bindings and power. Native Desktop remains available under Launch a program. Work starts with two 1080p panels in an arc. Focus centers one and hides the second. Save changes with Layout & profiles, including any floating apps you want reopened. Profiles use head-relative placement. Work is the startup profile until changed.

## Offline command sheet

Say **Frame**, wait for the chime, then say **show commands** or **open command sheet**. The sheet detaches from the dashboard grid so you can move it with the grab bar. **Show commands** preserves the position of a free-floating sheet. Say **center commands** to bring it back about a metre in front of you. The **Framefix Commands** launcher and `./sheet.py` also open a searchable Qt viewer. It reads the command tables directly from COMMANDS.md at launch. No browser or GitHub login is required. Press Ctrl+F to search and Escape to close. The mint speech bubble in the right-hand Frametop system tray opens or focuses this list. Right-click for **Center commands** or **Hide icon until next session**. Plasma controls tray order and overflow. The icon starts only in Frametop. Run `./sheet.py install` to build the Qt 6 tray helper and refresh the launchers for the next session after moving this checkout. Use `./sheet.py remove` to remove the launchers and autostart entry. Hide the running icon from its menu.

When **open browser** needs a new Frametop window, Framefix launches the Chromium Flatpak with a separate user data directory named `framefix-frametop`. That profile starts without your native sign-ins. Existing Frametop windows are reused until closed. Standard desktop shortcuts, external links and your default browser settings are unchanged. If Chromium reports profile errors, save your work and close duplicate browser instances normally before reopening. Avoid deleting browser data or lock files while Chrome is running.

## Voice
The default keyword boost is 1.575, up 5% from Frametop’s 1.5. Say **Frame**, wait for the little 988 Hz chime, then say **open browser**. That's it. We measured our genius in hertz.

| Say after the chime | What happens |
| --- | --- |
| **Hide screens** | Temporarily hide the Frametop panels and leave apps running |
| **Show screens** | Bring the panels back |
| **Hide second screen** or **Show second screen** | Change the second panel’s visibility |
| **Workspace Focus** or **Workspace Work** | Switch between one centered display and two angled displays |

You can also press **Meta+Shift+H** with the input relay active or use **Hide/Show Screens** in the Frametop menu. If you already have custom voice settings, choose **Frame** and enable sounds in Frametop Settings → Voice.

### Capture the moment

Say **start recording**, **stop recording**, or **take a screenshot**. Even “Can you uhh do the thing, like uh make a screenshot?” works with the local phrase parser. The [command sheet](COMMANDS.md) covers supported variants and limitations. Voice and sheet recordings follow Framecorder’s saved audio settings by default. Check **Separate game and Frame mic tracks** on the command sheet to include the built-in mic and keep both sources alongside the playback mix in one MP4. Say **start recording without a mic** or **start recording with my microphone** for a one-time override. Videos go to Framecorder’s normal folder. Existing pairing settings may sync them. Screenshots go to `~/Pictures/Framefix`.

Run `./build-feedback` to update the headset notification helper separately. It uses the installed OpenVR headers and library, g++, pkg-config and Cairo. The helper shows a noninteractive notice for 1.7 seconds and exits. Voice cues use PipeWire and follow Frametop Voice’s Sounds setting. A desktop notification is the fallback when the overlay is unavailable. Recording can include the notice and chime.

### More things to say

- open or close browser, files, Obsidian, Godot or remote desktop. Open reuses the most recent matching Frametop window. Close requires exactly one match.
- float window, dock window, workspace Focus, workspace Work
- volume up, volume down, mute, unmute, pause Spotify, resume Spotify, next song, previous song, skip, play music or pause media. Framefix checks native and Frametop desktops. Spotify prefers the native app, then a single eligible Chromium media session. Chromium may expose another tab as the active player. Ambiguous requests are skipped.
- Codex followed by a question. Approve the prompt on the desktop. A background read-only Codex job uses the installed CLI account and can send project context to Codex. Cancel Codex and interrupt Codex stop the current job. Show transcript displays completed turns.
- project followed by a configured lowercase name. The default is framefix. An optional ~/.config/framefix-projects.json replaces the mapping, e.g. `{"framefix":"~/Desktop/framefix"}`.

After “Frame”, active Chromium and Spotify streams dip while the voice service listens and transcribes. PipeWire's master volume and the wake chime stay unchanged. The local user service uses `pactl` and Frametop Voice events. It restores levels on completion, disconnect or timeout and skips streams you adjusted manually. Use `./ducking remove` or `./ducking install` to disable or enable it.

Hold left D-pad down for dictation. Change wake phrases or disable listening in Frametop Settings → Voice. Wake mode keeps the microphone open locally. Frametop can log recognized commands to its journal and unmatched commands under ~/.local/state/frametop/voice. Avoid dictating secrets. Codex history is under ~/.local/state/framefix/assistant and the CLI's own storage. The helper scripts run from this checkout. Run ./configure again after moving it, removing the stale voice entry first.

## Recovery after a SteamOS update

**Launch a program → Native Desktop** opens the stock desktop independently of Framefix. **Framefix Safe Mode** opens that same desktop and pauses Frametop desktop autostart and its dashboard patch on subsequent starts. Save your work before restarting SteamVR. Existing apps keep running until you close them.

At SteamVR startup, a changed SteamOS build or SteamVR version file, an unreadable baseline or a missing Frametop startup script blocks those two automatic starts. A failed Frametop autostart also sets a persistent hold. When a hold is detected at startup, the maintenance service snapshots desktop, layout, floating-window and voice settings and runs Frametop's diagnostic script after a short delay. Reports and snapshots stay under `~/.local/state/framefix/recovery/`. Settings are copied at installation and when checks run, not continuously.

Use Native Desktop while investigating. After checking compatibility, **Framefix Resume** accepts the installed build and clears the hold for the next SteamVR start. This is a manual override even if diagnostics have warnings. A version mismatch also clears if you return to the original build. An explicit safe-mode or failed-start hold persists until resumed.

| From the project folder | Effect |
| --- | --- |
| `./recovery.py status` | Show current gate and latest diagnostic summary |
| `./recovery.py check` | Snapshot settings and run Frametop diagnostics now |
| `./recovery.py safe` | Pause the two automatic starts without launching a desktop |
| `./recovery.py resume` | Accept current versions and clear the hold |
| `./recovery.py remove` | Remove the guard and launchers, retaining snapshots |
| `./recovery.py install` | Install or refresh the standalone guard after an update |

The guard leaves SteamVR, its registered drivers, other user services and manual desktop launches alone. It cannot recover an unbootable OS or a SteamVR failure that prevents access to the launcher. It never installs software updates, restores settings automatically or restarts SteamVR.

## Maintenance
Run `./check ~/.local/share/frametop/releases/current` for regression tests. For a fresh installation run ./install then ./configure. The installer pins v0.4.2 and verifies its digest. To update, review the new release, change the version and digest together, rerun the installer and checks, then restart SteamVR when work is saved. Frametop keeps the previous release for rollback via its install.sh. No unattended upgrades.

Use ./rollback preview to review removal, ./rollback disable to restore the stock desktop launcher and stop voice, or ./rollback uninstall for upstream removal keeping settings and models. If the uninstaller returns 3, reboot and repeat. This leaves Framefix files, backups and transcripts in place. Snapshots under ~/.local/state/framefix include OpenVR state. Compare individual files before restoring to avoid discarding later room calibration or preferences.

## Headset acceptance
Save open work before restarting SteamVR. Check auto-launch and two independent panels. Float a file manager, move, rotate and resize it, then save Work. Switch to Focus and back. Check both eyes with Arcturus color passthrough active. Verify voice and dictation. Restart SteamVR and later reboot to check restoration, including the floating app. Record any differences in PROGRESS.md. No depth occlusion is enabled.

For a live desktop check, ./smoke temporarily switches to Focus, opens a nine-second floating test dialog, checks its window state and returns to Work. Only run this when ready to switch profiles.

## Publishing changes

This headset has a local Git post-commit hook. Every commit to `main` pushes to `I0stream/framefix` when online. Uncommitted edits stay local. If a push fails, the next successful push includes the pending commits. Use `git push` to retry immediately. Disable automatic publishing with `chmod -x .git/hooks/post-commit` in this checkout. The hook stays on the maintainer's device. Cloning the project never opts you into publishing.

Run `./check` to test against the installed Frametop release or `./check /path/to/frametop` for another source tree.

## Keyboard launcher

For incremental dictation, use `./live-voice install` on the pinned Frametop release. Restart only Frametop Voice when idle, then check **Live dictation** in Framefix Commands. Say your wake phrase, wait for the chime and say **dictate**. Keep a disposable editor focused. Parakeet compares successive results and appends stable words in bursts. Pauses and the stop button flush the last words. It never sends Enter or edits earlier words. Check the result before submitting. If focus changes, text can reach a different field. Cancel cannot retract words already typed. The keyboard and other languages using Whisper retain ordinary completion-time typing. Uncheck to disable on the next recording. Use `./live-voice remove` and restart Voice when idle to restore the stock service.

The optional Framefix Commands controller settings use the same pinned relay below. Enable SteamVR global overlay input separately if needed. Keep controller mappings in games off. Existing Frametop bindings take priority. The trigger and bumper need 3D mouse mode and act at its pointer, which may differ from the controller laser. Check targeting with disposable text before ordinary use. Uncheck to restore stock behavior. Right stick click toggles local dictation. Focus a prompt and keep it focused until typing finishes. Run `./framevoice.py enable` to refresh the voice commands.

Run `./mouse/keyboard install` on Frametop 0.4.2. This briefly restarts the input relay. With the default Steam menu binding, tap **Start/Option** alone for Plasma’s application launcher or tap **Shift+Start/Option** for SteamVR. Release either key to toggle. Longer shortcuts such as **Shift+Start/Option+H** still work. Remote desktop keyboard routing and custom tap bindings take precedence. A changed relay checksum selects upstream behavior. Use `./mouse/keyboard remove` to restore the original relay.

## Mouse navigation

Run `./mouse/switch install` with Frametop 0.4.2, Bash and g++ on the Frame. The build uses Frametop’s installed pointer source and SteamVR library. The user service override takes effect at the next SteamVR launch. Save work first. Run `./mouse/switch status` to see the configured launch path. Use `./mouse/switch remove` to restore the original helper on the following launch.

Move off a panel into a gap toward the next desktop, floating app or remote display. The helper looks up to 48° ahead, prefers a landing on the same row or column and checks the target from the eye before moving. If the closest landing is covered, the cursor stays free. Move past handles within 450 ms. Games, gaze mode, hand rays, drags and Steam's dashboard keep Frametop's normal navigation. Use **Open Steam** on the command sheet to toggle Steam.

The installed release stays intact. A changed upstream pointer binary or release path selects the stock helper. If the modified helper exits with an error, the service retries with the stock helper for the rest of the login session. After upgrades, check compatibility before reinstalling. No SteamVR compositor changes are involved.

### Steam scrolling and grab latency

The optional mouse helper also extends short vertical wheel pulses over Steam’s native main page from 50 ms to at least 180 ms while hovered. Test a long Library list with a single notch in each direction, then a burst. Check for overscroll and that scrolling stops on leaving the page. SteamVR Settings, the separate Steam tile, and desktop scrolling use their existing paths. Use the mouse installation and removal commands above. See [grab timing](grab/README.md) for the separate, offline grab-bar experiment.
