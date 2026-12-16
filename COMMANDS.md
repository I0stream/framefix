# Framefix voice commands

Say **Frame**, wait for the short high chime, then speak. The wake detector and command parser run locally. The tone means Frame is listening. It does not confirm that the action succeeded.

## Capture

| Say | Result |
| --- | --- |
| **Start recording** · Start a recording · Record my screen | Start Framecorder with headset audio and no microphone |
| **Stop recording** · Stop the recording · Finish recording | Finalize the video started by Framefix |
| **Take a screenshot** · Make a screenshot · Grab a screen shot · Screenshot | Save a PNG of the headset view |

Try **“Frame, can you uhh do the thing, like uh make a screenshot?”** Common pauses, filler words and polite requests work. A long silence can end the command early. Ask for one action at a time. The parser rejects requests like “don't start recording” and “start recording and stop recording”.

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

**Music while listening.** Say **Frame**, wait for the chime and music dip, then say **next song**. Active Chromium and Spotify audio dips while the command is heard and transcribed. It returns afterward, on a timeout or on disconnection. Master volume stays unchanged. Other audio playing through Chromium can dip too. The wake phrase itself must still be heard over the music. From the project folder run `./ducking remove` to disable this behavior or `./ducking install` to restore it.

Chromium can expose the active media tab without naming its website. If Spotify is in a browser, another active tab may receive the command. With multiple matching players, Framefix skips the action.

## Desktop and windows

| Say | Result |
| --- | --- |
| **Center commands** · Centre commands | Bring the command sheet in front of you. Drag its grab bar to leave it where you want. |
| **Show commands** · Open command sheet | Search this sheet offline in Framefix Commands |
| **Open browser** · Open Chromium · Open Chrome | Reuse an existing Frametop Chromium window or launch one with a separate browser profile |
| **Close browser** | Ask a single matching browser window to close |
| **Open files** · Close files | Dolphin file manager |
| **Open Obsidian** · Close Obsidian | Notes |
| **Open Godot** · Close Godot | Godot editor |
| **Open remote desktop** · Close remote desktop | Thincast client. Select the remote host there. |
| **Float window** | Toggle floating for the active window |
| **Dock window** | Return the active floating window to the desktop |
| **Hide screens** · Show screens | Hide the spatial workspace or bring it back |
| **Hide second screen** · Show second screen | Change only display two |
| **Workspace Work** | Load the two-panel profile |
| **Workspace Focus** | Load the centered single-panel profile |
| **Workspace** followed by a saved profile name | Load a custom profile |

Try **“Could you please open the browser?”** Opening a floating app can bring it into view while the desktop panels stay hidden. Close commands require one matching window. If several are open, close the intended one manually. These commands manage Frametop windows. The original SteamOS desktop is separate.

## Dictation and Codex

| Say or do | Result |
| --- | --- |
| Hold **left D-pad down**, speak, release | Dictate into the focused field with the input relay active |
| **Type** followed by text · **Dictate** followed by text | Frametop’s default voice hook types into the focused field |
| **Codex** followed by a question | Review the prompt in the desktop approval dialog. Approved prompts use the signed-in Codex account and may send project context. |
| **Project Framefix** | Select the default project. Other names come from `~/.config/framefix-projects.json`. |
| **Show transcript** | Open completed Codex turns for this project |
| **Cancel Codex** · Interrupt Codex | Stop the current background task |

Use **Frametop Settings → Voice** to change the wake phrase, sounds or controller binding. Avoid speaking secrets. Frametop may log recognized commands.

## Maintaining this sheet

Update this file alongside changes to `framevoice.py`, `phrases.py`, `panels.py`, `playback.py` and `capture.py`. Run `./check` to check command coverage. Keep examples here limited to implemented commands.

## Mouse navigation

With Framefix edge switching active, move through a desktop or floating panel edge toward another visible panel. Keep moving past any resize handle or grab bar. Move up or down for stacked panels. Click to give the destination keyboard focus. Dragging keeps the current target.

Click **Open Steam** at the top of this sheet for the Steam dashboard. A tap of **Meta** also toggles Steam with Frametop’s default keyboard bindings. Use the normal 3D pointer inside the dashboard.
