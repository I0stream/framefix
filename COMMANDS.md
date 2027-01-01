# Framefix voice commands

Say **Xbox** or your chosen wake phrase, wait for the short high chime, then speak. The wake detector and command parser run locally. The tone means Frame is listening. A second sound and a brief headset message report the result. A rising three-note cue means recording started, descending notes mean the video was saved, and two quick high notes mean a screenshot was saved. Other commands use one completion tone. Two low notes indicate a problem. Frametop Voice’s Sounds setting controls these cues. Audio and notices may appear in recordings. Commands that launch another program confirm dispatch only.

Click the mint speech bubble beside the Frametop clock to open or focus this list on the desktop. Right-click and choose **Center commands** to bring it in front of you.

In Framefix Commands, edit **Wake phrase** and press **Apply**. Use English letters and single spaces, up to 48 characters. Try “Hey Atlas”. This replaces the first phrase and keeps additional phrases. Choose **Reset to Xbox** to restore the default. Listening must be enabled in Frametop Voice. Substitute your phrase wherever examples say Xbox.

## Dictation

| Say | Result |
| --- | --- |
| **Stop listening** | Say “Xbox, stop listening” outside dictation to disable wake listening until Voice restarts. Push-to-talk stays available. Resume with `~/.local/share/frametop/releases/current/voice/ft-voice wake on`. This does not mute other apps. With the updated Live dictation adapter, pause, say “stop listening” alone and pause again to finish and disable wake listening. Ordinary dictation still requires the stop button. |
| **Dictate** | Focus an editable prompt in Konsole or Codex. Say your wake phrase (Xbox if configured), wait for the chime, say “dictate”, then wait for listening before speaking. Click the right thumbstick once to finish with the stick option enabled. Right Ctrl is the keyboard fallback. With Live dictation on and the voice adapter installed, Parakeet adds stable words and short phrases while you speak. Otherwise text arrives after you finish. Review before pressing Enter. |

Keep focus in the same field until typing finishes. Live text cannot be recalled by cancelling. If recognition changes earlier words, check the text and restart dictation. Turn Live dictation off for the next take if you notice stutter. Try a scratch editor first. Voice commands pause during dictation. The optional right stick click starts or finishes dictation. Both controller options need the Framefix input relay. The lower trigger uses the desktop pointer and the bumper handles single clicks and drags. Clear either checkbox to undo it.

## Performance

| Say | Result |
| --- | --- |
| **Occlusion off** · Turn off occlusion · Stop hand tracking | Stop Framefix hand cutouts and the temporary camera session. Leave Room View and SteamVR running. |

With Room View on and other trackers stopped, choose **Occlusion on** in the command sheet for lightweight hand and forearm cutouts. This is a button only. It opens Konsole for local camera authorization. Cancel at the prompt with Ctrl+C. **Session busy** means the Framefix session lock is held, including during startup or diagnostics. It does not confirm hand detection.

Closing the sheet leaves tracking running. Choose **Occlusion off** or say **Xbox**, wait for the chime, then say **stop hand tracking**. No recording is written. This control does not start scene depth or mask snow. If tracking affects smoothness, stop it immediately.

## Capture

| Say | Result |
| --- | --- |
| **Start recording** · Start a recording · Record my screen | Use the Framefix separate tracks option or Framecorder’s audio settings |
| **Start recording with my microphone** · Record my screen with mic | Include microphone audio for this recording |
| **Start recording without a mic** · Record my screen without microphone | Record system audio only this time |
| **Stop recording** · Stop the recording · Finish recording | Finalize the video started by Framefix |
| **Take a screenshot** · Make a screenshot · Grab a screen shot · Screenshot | Save a PNG of the headset view |

Try **“Xbox, can you uhh do the thing, like uh make a screenshot?”** Common pauses, filler words and polite requests work. A long silence can end the command early. Ask for one action at a time. The parser rejects requests like “don't start recording” and “start recording and stop recording”.

The start cue waits for video packets, which can take a few seconds. The headset notice indicates whether the mic was requested. It cannot detect whether your voice is audible. On the Framefix command sheet, check **Separate game and Frame mic tracks** before saying **Start recording** or pressing the start button. This enables the built-in mic for future recordings and keeps game/system audio and mic audio on separate tracks alongside the playback mix in one MP4. Other system sounds may be on the game track. In a multitrack editor, mute the mix to edit the two sources independently.

**Start recording without a mic** skips the mic once. If the Frame mic cannot be found at startup, split recording fails. Framecorder may fall back to another mic if the source disappears. Uncheck the option to follow Framecorder’s saved mic, source and track settings again (system audio only by default). Changes apply to the next recording. The save cue checks the finished video or screenshot file. If you hear the error cue, read the headset notice before trying again.

Use **Start recording** and **Stop recording** on the Framefix command sheet for the same controls by mouse or controller. The status shows whether the Framefix recording service is running. It does not verify individual frames. Closing the sheet leaves recording active. **Framecorder in use** means a separate recorder is running and might be paused. Framecorder’s own tab pauses its recordings while visible and cannot stop a Framefix recording.

Videos go to `~/Videos/framecorder/` and may sync to devices paired with Framecorder. Screenshots go to `~/Pictures/Framefix/`. A screenshot takes the first frame of a short silent temporary video. Finish recording before taking a screenshot. If you started recording from Framecorder's own dashboard, use that dashboard to stop it.

## Music and volume

| Say | Result |
| --- | --- |
| **Next song** · Next track · Next · Skip · Skip this song · Spotify next | Skip forward |
| **Previous song** · Previous track · Previous · Go back a song · Spotify previous | Ask the player to go back. Some players restart the current song first. |
| **Pause Spotify** · Play Spotify · Resume Spotify | Control Spotify or an eligible Chromium media session |
| **Pause music** · Play music · Resume music | Control the only eligible player across desktops |
| **Pause media** · Play media · Resume media | Same as music |
| **Pause** · Play · Resume | Short forms |
| **Volume up** · Volume down | Change headset output by five percentage points |
| **Mute** · Unmute | Silence or restore headset output, including the wake chime |

**Music while listening.** Say **Xbox**, wait for the chime and music dip, then say **next song**. Active Chromium and Spotify audio dips while the command is heard and transcribed. It returns afterward, on a timeout or on disconnection. Master volume stays unchanged. Other audio playing through Chromium can dip too. The wake phrase itself must still be heard over the music. From the project folder run `./ducking remove` to disable this behavior or `./ducking install` to restore it.

Chromium can expose the active media tab without naming its website. If Spotify is in a browser, another active tab may receive the command. With multiple matching players, Framefix skips the action.

## Desktop and windows

| Say | Result |
| --- | --- |
| **Center commands** · Centre commands | Float the command sheet in VR in front of you. Drag its grab bar to leave it where you want. |
| **Show commands** · Open command sheet | Open the desktop menu or dock the floating menu again |
| **Open browser** · Open Chromium · Open Chrome | Reuse an existing Frametop Chromium window or launch one with a separate browser profile |
| **Close browser** | Ask a single matching browser window to close |
| **Open files** · Close files | Dolphin file manager |
| **Open Obsidian** · Close Obsidian | Notes |
| **Open Godot** · Close Godot | Godot editor |
| **Open remote desktop** · Close remote desktop | Thincast client. Select the remote host there. |
| **Float window** | Toggle floating for the active window |
| **Dock window** | Return the active floating window to the desktop |
| **Hide screens** · Show screens | Hide the spatial workspace or bring it back |
| **Save workspace** | Save screen heights relative to your current eye level, plus apps, panels and supported tab context in Framefix Resume Apps |
| **Close workspace** | Hide the workspace without quitting apps, saving changes or writing files. Say **Show screens** to return in place or **Reopen workspace** to load the last save. This tests visibility and placement, not app relaunch. |
| **Reopen workspace** | Restore the last save and check free desktop screen heights when the desktop is already running. Before the first save, launch missing Konsole, Chromium and Godot windows |
| **Level windows** | Straighten free desktops and floating windows after dragging. Curve flat panels at the automatic or configured radius |
| **One screen** · Both screens | Show desktop 1 alone or place unpinned desktop 2 to its right at the same height. The choice survives restart. Floating apps stay open |
| **Hide Steam window** · Show Steam window | Hide or restore Steam’s tile and sidebar while leaving the dashboard open |
| **Hide second screen** · Show second screen | Change only display two |
| **Workspace Work** | Load the two-panel profile |
| **Workspace Focus** | Load the centered single-panel profile |
| **Workspace** followed by a saved profile name | Load a custom profile |

After restarting, let Frametop start and choose **Launch a program → Framefix Reopen Workspace** or use the command sheet. Save again after changes. Frametop stores profiles in `~/.config/frametop-layout.json` and may include launch arguments. Keep this file private. The sheet itself may reopen if saved while visible. Use **Reopen workspace** for tab recovery while Frametop is running. Starting directly in the Frametop profile restores the ordinary layout and apps only. Already open windows keep their live sessions. Close only disposable windows for testing.

- **Konsole** restores missing windows by count, with fresh tabs, local working directories (home if missing), titles and selection where available. Split panes become tabs. One identifiable foreground Codex thread per window can move to the first tab and resume via the local Codex executable. This requires a unique open rollout ID. No typed commands, scrollback, shell variables, running jobs or remote sessions are replayed. Editors and other apps handle their own files and unsaved work.
- **Chromium** uses the dedicated Framefix Default profile. Allow several seconds for the browser to write changes before saving. When all browser windows are closed, recovery requests saved HTTP(S) tabs, selected first. Order and focus can change. Private tabs, internal pages, embedded login credentials and local files are excluded from the snapshot. Encrypted, incomplete or unsupported journals and window-count mismatches can fall back to Chromium’s last session, which can differ from the save. A partial capture warning means some context may be unavailable.
- **Privacy** — The latest save replaces `~/.local/state/framefix/workspace.json`. This owner-only file can include sensitive URLs, tab names, directories and thread IDs. Chromium opens local redirect files under `~/.var/app/org.chromium.Chromium/config/framefix-frametop/framefix-reopen/` so URLs stay out of launch arguments. The next save clears those files. Delete the JSON and generated tab files to forget the extra context and keep ordinary layout recovery. Browser history remains under browser control.

Framefix also levels and curves floating apps it opens and desktops selected with One screen or Both screens. Except for desktop 2 on Both screens, positions, widths, aspect ratios and horizontal facing stay intact. Pinned panels are skipped and tiles keep their placement. Rotation stays free between actions. Use the grab bar’s Curved switch for a flat panel. Save a profile to keep a preferred arrangement.

The command sheet has buttons for these temporary controls. Press Escape to dismiss it. **Open Steam** toggles the whole dashboard. **Hide Steam window** and **Show Steam window** only work with a forwarded Steam tile. If showing it brings back a black panel, say **Hide Steam window** for immediate relief. For a lasting fix, leave **Steam windows** off in Frametop Display Settings → Visibility & pins → Dashboard tiles. This restores native Steam controls and removes the separate tile and sidebar.

Try **“Could you please open the browser?”** Opening a floating app can bring it into view while the desktop panels stay hidden. Close commands require one matching window. If several are open, close the intended one manually. These commands manage Frametop windows. The original SteamOS desktop is separate.

## Dictation and Codex

| Say or do | Result |
| --- | --- |
| Hold **left D-pad down**, speak, release | Dictate into the focused field with the input relay active |
| **Type** followed by text · **Dictate** followed by text | Frametop’s default voice hook types into the focused field |
| **Xbox yes** · **Xbox no** | Answer the visible Codex approval in the active Frametop Konsole tab. Yes sends the one-time Y shortcut. No sends the listed Esc or N shortcut. |
| **Open Codex** | Say “Xbox, open Codex” for a new interactive Konsole in the Framefix checkout. Exit with /quit. |
| **Open Codex voice** | Say “Xbox, open Codex voice” to request two-way audio in a new Codex terminal. Requires tmux, sign-in, voice access, microphone and speakers. Audio goes to Codex. If startup needs attention, finish setup and press F8 once at the prompt. Use /voice stop to end audio, then /quit. |
| **Codex** followed by a question | Review the prompt in the desktop approval dialog. Approved prompts use the signed-in Codex account and may send project context. |
| **Project Framefix** | Select the default project. Other names come from `~/.config/framefix-projects.json`. |
| **Show transcript** | Open completed Codex turns for this project |
| **Cancel Codex** · Interrupt Codex | Stop the current background task |

Read the request first. Say **Xbox**, wait for the chime, then say only **yes** or **no**. Nearby voices can also trigger recognition. The helper checks the active Konsole window and foreground Codex process, and compares the visible text twice in memory. It requires the English “Yes, proceed (y)” and “No, and tell Codex what to do differently” choices. It sends no Enter, writes no transcript and does not answer shell prompts, password requests, desktop dialogs or persistent permission options. Click the visible Konsole panel and release held keys first. The Frametop keyboard relay requires matching panel focus and uses US physical key positions. It sends once without retrying. Check the terminal for the result. Use the keyboard if the prompt or key layout differs.

Use **Frametop Settings → Voice** to change the wake phrase, sounds or controller binding. Avoid speaking secrets. Frametop may log recognized commands.

## Maintaining this sheet

Update this file alongside changes to `framevoice.py`, `phrases.py`, `panels.py`, `playback.py` and `capture.py`. Run `./check` to check command coverage. Keep examples here limited to implemented commands.

## Mouse navigation

With Framefix edge switching active, move through a desktop or floating panel edge toward another visible panel. Keep moving past any resize handle or grab bar. Move up or down for stacked panels. Click to give the destination keyboard focus. Dragging keeps the current target.

Click **Open Steam** at the top of this sheet for the Steam dashboard. A tap of **Meta** also toggles Steam with Frametop’s default keyboard bindings. Use the normal 3D pointer inside the dashboard.
