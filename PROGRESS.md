# Framefix verification log

## 2026-12-31 · Grip continuity

Owner observation at 0:07 of a headset recording shows a virtual controller over a window while the hand disappears at the lower edge. Expected continuous hand and forearm visibility. Cutouts were off at the separate status check. The recording does not establish tracking failure.

Reproduced a separate 18 cm forearm limit with synthetic input. Experimental mesh now extends well-tracked fitted stereo arms and prepares controller shapes before interactive rendering. Corrected the test to use inferred elbows. Offscreen stereo palm-to-arm continuity, independent tracking loss, laptop and controller checks passed. Physical alignment, motion and performance unverified.

## 2026-12-31 · Physical controllers

Owner wants natural controller visibility through windows. Maximum sampled inward error of convex parts fell from 5.53 to 2.70 mm on local models. Synthetic stereo projection measured 19.06 µs median and 20.10 µs p95. Model preparation took 15.71 ms and needs to move outside interactive rendering before deployment. Offscreen GPU checks passed for both controllers alongside the laptop, solid gaps, depth rejection and tracking loss. No live alignment or overlay changes.

## 2026-12-31 · Laptop occlusion

Owner wants a real laptop to obscure windows behind it alongside body occlusion. Synthetic lid, keyboard and limb projection measured 1.93 µs median and 1.98 µs p95 for one stereo panel. Offscreen GPU readback passed for the lid, keyboard, stereo edge, outside, nearer window and registration removal. No physical test or live integration. Laptop A in occlusion/README.md is the offline check.

## 2026-12-31 · Screen preference

Owner reports One screen works until restart. Reproduced stale startup visibility offline. The menu now saves the first two screens’ visibility in the arrangement and startup profile. Simulated One screen and Both screens passed with and without a startup profile. Physical restart pending.

## 2026-12-31 · Codex voice and wake phrase

Simulated custom wake routing and both Codex launches passed. Live wake detection, terminal focus and two-way audio await owner testing.

## 2026-12-31 · Stick finish

Owner reports that clicking the right stick pastes and leaves dictation running. Expected one toggle and no paste. The enabled preference had no handler in the installed adapter. The pointer reported no stick binding and global overlay input off. The clipboard source remains unconfirmed. Fake-device routing and simulated installation drift checks passed. Physical acceptance pending.

## 2026-12-31 · Codex power

The optional user service checks local turn markers and battery once per second. It releases idle protection when work stops, charge reaches 15% or battery data is unavailable. Display timers stay unchanged. Simulated cutoff, overlapping turns and cancellation passed. Live detection and temporary lock acquisition and release passed separately. Headset removal, Steam sleep and physical battery cutoff remain unverified.

## 2026-12-31 · Room, stereo masks and voice

Simulations verified three-point registration and rollback. A 32-pixel repeated pattern initially gave 3,021 false matches. Same-view ambiguity checks removed them across seven synthetic periods. Stereo to curved masks measured 2.77 ms median and 3.27 ms p95 for the Census candidate versus 2.28/2.84 ms for the earlier reference run. No compositor change. Wake-off routing checked without switching off listening.

Owner checks pending separately. Repeat room registration after power-off and inspect a non-sensitive stereo target only after local camera authorization. Verify wake-off and manual recovery. No live alignment, positional accuracy or performance claim.

## 2026-12-30 · FF-DOUBLECLICK

Added optional lower right trigger double-click, bumper click and drag, and right stick dictation to Framefix Commands. Begin dictation uses the local voice service. Voice routing, simulated button sequences and offscreen sheet tested. Live input, pointer targeting, game handoff and Konsole typing remain unverified. No owner result yet.

Right stick finish is now the primary hint when enabled. An isolated simulation confirmed a right controller toggle calls stop during voice-started recording. The current offline recognizer delivers text only at completion. Owner subsequently confirmed dictation worked. The exact input method was unspecified.

“Xbox, dictate” starts a take. A separate opt-in adapter adds stable text during Parakeet recognition. Synthetic checks cover append-only output, cancellation and the final words. Live latency, terminal focus and stutter still need a headset check.

## 2026-12-28 · Spatial roadmap

Added two deferred roadmap items with power-cycle and two-headset acceptance checks. Planning only. Neither feature has been implemented or tested.

## Wake A · Facing away after sleep

- Owner sees Frametop windows behind them on wake, about 180° from SteamVR. Desired placement is beyond the SteamVR window in the same direction.
- Possible room anchoring while the dashboard follows a new heading. A flip relative to a fixed landmark with unchanged head direction would contradict that explanation. Separate from workspace reopen. No automatic movement or live verification.
- At the next normal sleep with work saved, note both directions against a landmark. Wake facing the same point. Compare before resetting or reopening. Stop by closing the dashboard. Report Wake A aligned or which view moved.

## Snow B · Live snow suspended

- Owner ran snow preview expecting a 20-second effect and reported a whole-headset crash and full reset. No live reproduction attempted.
- Cause unknown. Four raw overlay uploads per frame may stress the compositor. Failure before the first upload would rule out that path. No timing evidence yet.
- Disabled preview and start in the launcher and binary. Retained stop and synthetic tests. The isolated launcher check reached build preparation before the fix and now rejects both modes.
- **Snow B** Run `bash test-snow && echo PASS` from the repository. Expect PASS without SteamVR interaction. Ctrl+C cancels. Report Snow B pass or the first error. No live retry.

## Hands A · Slow and left-shifted cutouts

- Owner estimated roughly ten updates per second against smoother passthrough. Cutouts appeared left of the hands and possibly oversized. Stationary alignment and actual rates remain unmeasured.
- Active light settings confirmed. The tracker targets 9 Hz for slow hands and 18 Hz for fast hands. The renderer can predict palm motion between updates. Separate display timing, fresh hand observations and passthrough timing before comparing rates.
- **Hands B** With tracking already active, hold the head and hand still for two seconds, then sweep slowly both ways and pause. Repeat nearer and farther. Report persistent left offset or trailing that reverses direction. Stop with **Occlusion off**. Check alignment before padding. Compare fixed 18 Hz with adaptive timing only in a coordinated performance test.

## Snow A · Panel scale correction

- Owner reported no snow, partial hand cutouts and no knee occlusion. The bare launcher displayed help. A separate read-only check reproduced a preview blocker with visible screens. The renderer expected panel height but queried a single pixel, rejected the tiny result and exited before display.
- Used each overlay’s mouse scale for the full extent. A live geometry check now accepts both panels. Synthetic normalized and pixel coordinate checks passed. No headset rendering or camera test performed.
- Snow A superseded by the reset report above.


## Rank repeat and vertical alignment

- Owner synthetic repeat matched the earlier counts. Raw SAD, rank and stretch median/p95 were 1.15/1.41, 1.42/1.68 and 1.50/1.99 ms. Rank added 0.27 ms at both percentiles. These are matcher timings only.
- Additional synthetic sweep with eight random textures and linear interpolation at 160×96 recovered 99.88% at 0.25 pixel vertical offset and 2.05% at 0.5 pixel. Rare incorrect matches appeared at larger offsets. The actual headset alignment remains unknown.
- Owner confirmed **Rank B** in simulation. All nine vertical offsets matched the earlier sweep, including three wrong matches at 0.75 pixel and two at one pixel. Rank took 1.63/1.87 ms median/p95 versus 1.43/1.61 ms for raw SAD. Running `./snow` without a mode printed usage only. That invocation did not start a preview.

## Snow, hand controls and low-contrast stereo

- Synthetic only. Four snow surfaces with twelve occluders took 0.54/0.62 ms CPU median/p95. This excludes OpenVR queries, uploads and composition. Date, preview timeout, motion, stereo rejection and full cover passed. Offscreen menu simulation dispatched light tracking and stop to fakes and detected the session lock.
- At 160×96 raw SAD took 1.17/1.47 ms median/p95 versus 1.39/1.80 ms for rank plus support filtering on synthetic low contrast. Correct matches improved from zero to 12,668 of 12,672. Local support removed isolated errors on the unrelated and vertically shifted controls. The noisy near ellipse retained 1,662 of 2,021 foreground pixels per eye with zero false holes in this sample. Simple contrast stretching recovered 1,750 pixels but cut one false hole per eye and failed the offset trial. No live metric depth claim.
- Owner checks pending after ordinary use recovers. **Snow A** With Room View on, dashboard closed and work saved, run `./snow preview` seated. Expect drifting flakes behind visible screens for 20 seconds. Open the dashboard to stop early. **Hands A** Separately reopen the sheet, press **Occlusion on**, authorize locally and hold a hand across a screen. Expect a hand cutout. Press **Occlusion off** to restore the screen. Stop on stutter. Report the test name and pass or first mismatch.

## Arcturus public capability review

- Public guidance covers local alpha blending. No public metric depth output was identified. See the [conditional input comparisons](occlusion/README.md#arcturus-capability-review). No private SDK review, sensor use or runtime changes.
- Synthetic scene rerun produced correct disparities for 13,616 high-contrast samples and none at low contrast. This reproduces a possible failure mode. The cause of zero live coverage remains unresolved. Physical checks deferred during ordinary-use regressions.
- Owner synthetic repeat reproduced both counts. Five-foot row update and stereo masks took 405.2 µs median and 601.5 µs p95. This excludes live acquisition and display. Next sweep contrast and uniqueness separately with blank and textured controls, checking false foreground before considering threshold changes.

## Audio A · Separate recording tracks

- Added an opt-in command sheet setting for voice and button starts. Offscreen toggle and simulated source and override checks passed. The built-in source resolved locally without opening it.
- Owner check pending. With a nonprivate game running, enable **Separate game and Frame mic tracks**, say **Start recording**, speak briefly and say **Stop recording**. Uncheck to restore previous preferences. In a multitrack editor mute the playback mix and solo each remaining track. Expect game/system sound and Frame mic independently. Report **Audio A pass** or the first mismatch. Paired devices may sync the MP4.

## Mouse A–D · Physical button routing

- Owner reported loss of selection after the mouse fell. Movement continued. The mouse worked on another machine. Expected left selection and right menus. Neither recovered after refreshing the relay (A) or pointer helper (B). The native SteamVR dashboard also failed.
- Live check C detected both button presses at the kernel and no stuck buttons at rest. The relay was unpaused with the mouse assigned to the pointer. SteamVR reported laser mode. Owner confirmed the same failure with the checksum-verified stock pointer (D). Restored the original helper and verified SteamVR stayed running.
- Simulation only. Both presses and releases reached a fake pointer through the adapted relay. Live delivery into SteamVR remains unverified. A shared routing or driver issue is plausible. Both system builds differed from the recovery baseline. The dashboard helper was gated. Neither observation establishes the cause.
- Mouse E deferred until work is saved and the owner is ready. Preserve the recovery gate and Native Desktop. After a coordinated restart, try a native dashboard tab, then right-click blank desktop space and left-click outside the menu. Escape dismisses it. Report **Mouse E pass** or the first mismatch. A working dashboard with a failing desktop would narrow the fault to desktop routing.

## Black A · Forwarded Steam panel

- Owner confirmed the persistent black rectangle disappeared with Hide Steam window and returned with Show Steam window. Expected a usable Steam page. This isolates the forwarded tile. The rendering cause remains unknown.
- Live rollback disabled Steam forwarding. The saved setting matched and other settings were unchanged. Both forwarded panels were absent and both desktops remained enabled. Simulated command routing passed separately.
- Black B pending in the headset. With SteamVR running, open and close the native dashboard once. Expect a usable Steam page and no leftover rectangle. Close the dashboard to stop. Report **Black B pass** or the first mismatch.

## Turn A · First paired reopen

- Live comparison showed both screens turned with the arrangement reference by about two degrees left. Neither bearing changed within the layout to measurement precision. Both heights changed less than one centimetre. Headset heading changed about thirty degrees left between samples.
- The earlier clockwise room movement was not reproduced. A rightward shift in the view is plausible. The two samples do not establish head direction at the instant of placement or a save defect. No placement changes made.
- Owner perception pending. Repeat Turn A with a fixed room landmark before, during and after reopen. Stop on the first mismatch and use Show screens if hidden.

## Turn A · Placement still open

- Owner saw clockwise movement on reopen despite a passing height comparison. The later live screen centres and yaw matched the saved layout relative to its arrangement reference. No earlier horizontal measurement exists for that reopen. A reference change remains plausible and unconfirmed.
- Added a read-only paired measurement for the next reopen. Synthetic tests separate a moving reference from a screen changing within the layout. No placement behavior changed. Owner repeat pending.

## Height A · First live comparison

- Both free desktop screens matched their saved eye-relative heights within the 1 cm tolerance. Both saved centres were above eye level. This sample did not reproduce the reported large displacement.
- Owner comfort remains unconfirmed. Repeat Close workspace and Reopen workspace from the same posture without saving again. Compare before moving either screen. Native startup and reset remain separate tests.

## Close workspace for Height A

- Close workspace was rejected by the command router before this change. The voice command and sheet button now hide the workspace without quitting apps or overwriting the save. Reopen explicitly restores global visibility on a running screens desktop.
- Automated checks use mock dispatch and an offscreen command sheet. Owner test pending. With a saved workspace say Close workspace then Reopen workspace. Expect the saved desktop back with apps still running. Say Show screens to undo hiding. Report pass or the first mismatch. This does not test a cold start.

## 2026-12-21 · Daily priorities and repeatable checks

- [Today’s plan](TODAY.md) separates measurements from owner reports. The staged test runner excludes unrelated working edits and checks for changes during the run. It does not enable background jobs.
- Synthetic height checks distinguish agreement, high and low screens, hidden or pinned screens, invalid values and head movement. A live read found a difference outside a controlled reopen. This does not establish a save or restore fault.
- Owner reports high or low windows. Height A is pending. Compare the same saved workspace twice from the same posture without resaving. Stop on the first mismatch and recover with ./reset-link standard if needed.

## Eye-relative height on workspace reopen and reset

- Owner reports desktop screens above or below the intended height on reopen and reposition. A read-only live comparison found a difference between saved and current offsets. The multi-metre jump was not reproduced.
- Framefix workspace save updates the vertical reference from tracking. Reopen checks free desktop screens after restoring an active session. Menu reset retains horizontal placement and uses eye-relative height. Standard recovery stays at eye level. Native Frametop startup and Reset Layout are unchanged.
- Full ./check passed. Simulations covered stale reference height, a translated and rotated menu, missing menu, different heights per screen, pinned exclusion and preserving panel axes during vertical correction.
- Owner check pending. On a running desktop with a saved workspace, face forward and use Reopen workspace, then ./reset-link reset. Expect the saved heights relative to the eyes. Reopening may launch apps. Use ./reset-link standard to recover at eye level. Report pass or first mismatch and which action triggered it.

## Menu-relative reset and headset-facing movement

- Added a private menu-relative desktop reset with a separate standard recovery command. The menu bar was readable live. The owner reported that leveling must face the headset throughout a move. Confirmation of intended screen positions remains pending.
- A separate polar compositor built and linked against Frametop 0.4.2. It was neither installed nor launched. Synthetic checks cover headset-facing poses, a moved and rotated menu, zero roll and a missing menu. SteamVR button delivery remains unverified.
- Owner check pending. Open SteamVR’s menu with room screens positioned, run `./reset-link save`, move a screen and run `./reset-link reset`. Expect its centre back relative to the menu, facing you. Use `./reset-link standard` for recovery. Report pass or first mismatch. Live drag testing needs a coordinated compositor switch.

## Occlusion across two curved screens

- Timing-only SteamVR baseline over 30 seconds at 144 Hz reported one repeat in 4,308 records with no index gaps. Workload and perceived smoothness unconfirmed. No live depth or compositor changes.
- Synthetic scene benchmark verified per-eye projection at one and two feet, rejection at five and ten feet, a moving patch crossing the gap and clearing on stale or missing data. Scene update plus four masks measured 0.356 ms median and 0.509 ms p95. This excludes capture and rendering.
- Owner check pending. With the normal desktop active, slowly turn across the gap and scroll for 30 seconds. Report smooth or first hitch. Stop moving to end the check. Live occlusion remains off pending verified depth and alignment.

## Displaced screen recovery

- Owner reported an unusably distant screen. Live Frametop queries confirmed a secondary screen several metres above eye level. After manual reset both reported visible near five feet and level with the headset. Cause of displacement unknown. Owner confirmation pending.
- Reset uses arc length for curved displays and requests the current viewing radius. Flat screens keep their flat geometry. A synthetic test checks the gap with mismatched starting radii.
- Headset check with the desktop active. Look forward and check both inner edges for overlap. Report pass or the first mismatch. Reapply a saved layout to undo placement.

## Five-foot screen row and optional buttons

- The selected SteamVR event and manual reset now rebuild the desktop row at eye height instead of preserving displaced poses. Two screens by default, one to three using the session controls. See [screen controls](SCREEN-ROW.md).
- Simulated checks cover distance, heading, invalid tracking, main protection and capacity. Physical delivery of SteamVR events, button clicks and ordinary-use performance remain unverified.
- Owner test pending. With room screens running, face forward, run `./reset-link reset` then `./reset-link controls`. Expect two displays, hide the secondary with × and restore it with +. Stop with `systemctl --user stop framefix-controls.service`. Report pass or first mismatch. A third output requires prior configuration and a desktop restart.

## SteamVR Reset Position experiment

- Owner report: Frametop screens appeared two floors below the headset. Cause unknown. Meta+Shift+R runs Frametop’s existing three-second group reset.
- Added an opt-in, one-minute OpenVR listener. The default probe only prints reset types. An explicitly selected type invokes ft-layout reset once. Nothing starts automatically.
- Full ./check passed. Simulation checked event selection and ignored unrelated events. Physical test pending. With SteamVR and the screens desktop running, run `./reset-link probe`, wait for Ready, press Reset Position once and report the signal names or no signal. SteamVR may move its own window. Stop with `systemctl --user stop framefix-reset.service` or wait one minute. Button delivery and recovery from a vertical offset remain unverified.

## Workspace tab recovery

- Save workspace now pairs the Frametop profile with private Konsole context and supported Chromium web tabs. Reopen workspace preserves existing sessions and requests missing windows. Browser recovery can fall back to the latest session. Codex resume requires an identifiable thread and supports one per restored window.
- Full ./check passed with Frametop 0.4.2. Synthetic fixtures covered browser selection, exclusions, corrupt or encrypted journals, missing windows, thread IDs and partial-save feedback. An isolated offscreen Konsole returned two named tabs with the requested directories and selection.
- Owner feedback pending. Save two disposable terminal tabs in distinct directories and two ordinary browser pages, close those windows and reopen. Check directories, selected tabs, browser pages and panel placement. Live Codex, Chromium, voice and headset behavior remain unverified.

## SteamOS VR 0.5.11 · SteamVR 2.19.5 · Frametop 0.4.2

- Verified the release archive, embedded image and speech models. User services installed and autostart dry run passed.
- Confirmed two 1920×1080 KWin outputs across a 3840×1080 desktop. A live test switched to Focus, verified a floating test dialog and returned to Work. An intermittent desktop lookup error needs further testing.
- Verified temporary hiding of both desktop panels through Frametop. The service loaded HEY FRAME with sounds enabled and reported the microphone open.
- 47 upstream and 8 Framefix tests passed. Tests include direct voice dispatch, isolated layout seeding and mock Codex session resume.
- Pending physical checks include wake detection and audible feedback, controller dictation, persistence after restart and reboot, and camera passthrough. Live Codex execution and spoken responses remain unverified.

## Browser and playback
Verified that Open Browser activated an existing floating Chromium window without creating a new one. Desktop panels stayed concealed. Pause Spotify resolved to a playing native desktop Chromium session in a dry run. No playback change was sent.

## Local voice capture and command sheet
- Integrated Framecorder 0.2.1 and host FFmpeg. Verified a 1920×1080 HEVC recording with AAC audio, clean stop and a 1920×1080 PNG in a private temporary directory. Framecorder emitted nonfatal rate and tier warnings during screenshot capture. No test files retained.
- Confirmed the running voice service reloaded the new command prefixes. Local grammar tests include filler words, indirect requests, negation and conflicting actions. Live spoken recognition of the new commands remains to be checked.
- 61 automated tests passed, including COMMANDS.md coverage. The separate ./check_capture test records real headset output and system audio briefly and cleans up afterward.

## Update fallback
Installed user-level systemd checks for Frametop autostart and the dashboard patch. Verified the service is enabled, both conditions loaded, launchers validate, and the unchanged-build maintenance run exits successfully. Saved private settings snapshots. Simulated update, failed start, recovery, removal and foreign-file protection passed. 65 automated tests passed.

Frametop diagnostics still report an inactive input relay, unloaded pointer driver and unavailable dashboard debugger before the initial SteamVR restart. The build baseline records versions only. A physical restart, recovery launcher test and real OS upgrade remain unverified.

## Music controls
Added Next and Previous with MPRIS capability checks. Verified that both target a playing Chromium session without actually changing tracks. Confirmed the Frametop daemon loaded next, previous and skip. The per-user music listener is enabled and active. A live volume test reduced the Chromium stream to 45% of its original mixer setting and restored both channels exactly. Echo cancellation and noise suppression were already routed on the headset. Actual recognition accuracy over music remains unmeasured. 73 tests passed.

## Offline commands and Chromium profiles
Verified that both voice routes open the same floating Qt command viewer, and both command prefixes loaded. The viewer uses local Markdown tables. New voice-launched Chromium instances request separate Frametop user data. Existing browser sessions and system-wide link handling are unchanged. Separate profile launch arguments were tested without starting another browser. 75 automated tests passed.

## Command sheet placement
The command sheet was snapping to dashboard columns on release. The Frametop launch path now detaches the sheet from the grid and supports Center commands. Live checks confirmed a free-floating panel about a metre ahead, unchanged desktop poses and no repositioning on repeated Show commands. The next controller drag ended without a tile snap in the log. 78 tests passed.

## Single-word wake
Verified the running keyword file contains FRAME with boost 1.575 and threshold 0.25. The microphone, wake detector and music ducking service are active. All 78 tests passed. Physical detection accuracy remains unmeasured.

## 2026-12-16 — Near-object occlusion

Measured unmodified Room View and benchmarked Frametop hand and forearm projection and offscreen compositing. Added [offline geometry and matching checks](occlusion/README.md) for a one-foot foreground and four-foot panel. All probes and the project checks passed. OpenVR camera metadata was insufficient for stereo capture. Live camera testing awaits authorization. No desktop or compositor changes deployed.

## Project reporting
Added a standing chat shortcut for “status” covering verified progress, next actions, remaining work and independent recommendations.

## Live camera access
A 12-second transient user-identity broker test with process-only privileges and isolated temporary buffers received both Arcturus luma feeds at 2 fps idle by the final sample and four tracking feeds near 30 fps. The broker reported half-size copies and stale samples. It exited cleanly at the time limit, leaving no shared ring or file capabilities. No images recorded. Next measure matched timestamps at operating rate and verify active crop, eye order and alignment. Live occlusion remains off.

## Directional mouse navigation
Built a separate Frametop 0.4.2 pointer helper and staged a user service override. Checked its container libraries, four directions, staggered and differently sized panels, launch fallback, and an offscreen QML Steam button with a mock action. Steam's live menu interface check passed. Opening the sheet now preserves desktop visibility. The current SteamVR session lacks the pointer driver and has an inactive input relay. Both are configured for next launch. Physical movement and dashboard clicks remain unverified.

## Status testing checklist
Future status reports include prioritized tests, prerequisites and pass criteria, split between physical headset checks and automated verification.

## Panel controls and workspace restore
- Added temporary one/both desktop and Steam tile visibility buttons, level and curve controls, and workspace save and reopen actions. Existing profiles and startup choices are preserved. Fresh layouts prefer level curved screens.
- Simulated panel and workspace dispatch and offscreen Qt button checks cover the new actions. No headset observation yet. Verify Steam’s bottom navigation with its dashboard tile enabled, panel angles after dragging, and app placement after a coordinated restart. Check browser profile selection and app-specific session recovery separately.

## Curved depth masks and grab timing
- Benchmarked calibrated synthetic stereo remapping and curved per-eye intersections separately. The combined 160×96 CPU probe fell from 11.68 ms median to 2.23 ms median and 2.55 ms p95 with shared rolling sums. Reference disparity comparison, wall-only, missing, stale and skewed input checks passed. No live camera access or displayed masks in this increment.
- Located a 500 ms grab-bar hold with early movement thresholds. Compiled an isolated Frametop 0.4.2 patch and simulated tap, release and sweep decisions. No compositor installed or restarted. Physical latency, camera synchronization, edge quality and motion remain unverified.

## Native Steam dashboard wheel
The active relay and pointer were running with the native Steam page. The startup guard held the dashboard patch after a build change. No causal link established. Added a targeted 115 ms minimum virtual-stick pulse for short vertical wheel pushes over Steam’s main overlay. Offline routing checks cover reversal, leaving the page, ordinary panel input and horizontal scrolling. Verify single notches, rapid scrolling and focus changes physically. No guard reset or SteamVR restart.

## Controller grabs, stereo timing and Konsole replies
- Verified the native dashboard drag patch was absent and the update guard was holding it. Hand cutouts were off and idle. No camera test, dashboard injection or restart performed.
- Built and linked a separate controller-only Frametop test binary. Stock mouse behavior is preserved. The synthetic sweep crossed the controller threshold at 89 ms versus 356 ms stock. No installation or physical latency test. Added synthetic timing tests for stereo header reads and one-to-one matching.
- Verified active Konsole tab discovery against a running Codex process without reading prompt text or sending keys. Simulated short replies, a changed prompt and unrelated text. Live wake recognition and Codex shortcut handling need a supervised test.

## Recording from Frametop
- Observed a dashboard recording remain paused and finish with zero frames. A separate Framefix recording finalized with 64 seconds of 1080p HEVC and AAC while Frametop was running. No general capture conflict established. The missing dashboard resume remains unexplained.
- Added command sheet recording buttons using the voice capture service and a service status indicator. Verified live idle status and simulated button dispatch. No new headset capture initiated during diagnosis. Physical sheet controls still need testing.

## Command feedback and microphone capture
- Added local headset notices and distinct audio cues. Voice and sheet capture check for video packets before announcing start or save. Screenshots require an image packet before being moved to their final path. Other commands confirm execution or dispatch, with a separate error cue.
- Framefix now follows Framecorder’s microphone, mic source and separate audio settings. Voice commands can explicitly include or exclude the mic. The standalone headset regression test still excludes the mic.
- PipeWire and SteamVR accepted a test cue and overlay. A private live test produced HEVC and three AAC streams with packets and passed both recording checks. Removed the temporary capture. Actual voice levels, perceived notice visibility and recognition of the mic overrides remain unverified.

## Konsole approvals and hand cutouts
- Reproduced Konsole denying scripted text input in an isolated reader. Verified active panel and keyboard focus read-only. Switched to Frametop key dispatch with focus and modifier checks. Simulated shortcut and refusal tests passed. Actual spoken approval remains unverified.
- Live stock mesh tracking produced visible oversized hand cutouts. Reduced padding for a session test. Visual improvement remains unverified. Tracking stopped and the prior matte and margin were restored. Native SteamVR, full arms and legs remain open.
- Built the separate floating-window compositor experiment without installation. Offscreen synthetic stereo crop copy and GPU wait measured 1.81 ms median and 4.35 ms p95 at 1280×720 per eye. This excludes hand rendering and headset display. The full project check passed against Frametop 0.4.2.

## Guided occlusion video
- Added a ten-second silent Framecorder test with timed headset instructions and output verification in the usual Videos folder. Simulated timing, busy recorder, disabled cutouts, early exit and clip duration checks passed. No live capture initiated. Headset prompt visibility and actual recorded cutout appearance still need testing.

## Hand tracking lifetime
- Found the previous tracker inactive with a clean stop. The trigger was unclear. Added a session launcher that detaches after local authorization and tolerates isolated status timeouts. Foreground operation remains available.
- Verified live mesh cutouts stayed on after the authorization window closed, with roughly 67 draws per second in one sample. This measures rendering activity only. Finger alignment and coverage need visual confirmation.

## Controller cutouts
- Both live OpenVR roles produced valid controller masks in a read-only probe. Built the separate experimental compositor. No deployment or headset alignment test.
- Two synthetic controllers projected into both eyes on flat and curved surfaces in 17.55 µs median and 29.22 µs p95. The offscreen GPU test verified transparent controller pixels and opaque restoration in both eyes after promoting completed frames. Native SteamVR panels remain unsupported.

## Depth performance and quick shutdown
- Measured 22.5 synchronized stereo pairs/s live. Median/p95 capture skew was 0.047/0.167 ms. First dequeue to both published took 3.57/5.41 ms. In a separate five-second sample, 80 fresh pairs reached matching. Remap took 0.33/0.91 ms and reciprocal matching 2.70/3.30 ms. Dequeue to disparity took 8.23/10.41 ms. Both normal and reversed coverage were zero at median and p95. Validate brightness, texture, crop and rectification before advancing. No live depth overlay.
- Synthetic CPU inference with the quantized indoor model took 70/75 ms median/p95 at 168 square and 995/1089 ms at 518 square. No accuracy claim. The benchmark exited.
- Stutter reported during testing. Cause undetermined. Verified live tracker and broker shutdown, original matte and margin restored and Room View still on. Added the off button and three voice phrases. Verified repeated off while idle, simulated sheet dispatch and local command matching. Full checks passed. The final standalone stereo launcher leaves hands off. Its cancellation path and spoken recognition still need live checks.

## Light hand tracking
- Owner reported smoother motion with tracking off. Added an opt-in lower-priority two-thread mode capped at 18 Hz. Verified active hand cutout draws on the headset.
- Five-second SteamVR samples at 144 Hz reported zero drops with tracking off, four on the first light sample and zero on a repeat with varying hand activity. Compositor GPU p95 was 3.09, 3.20 and 3.19 ms respectively. No controlled comparison with standard tracking yet. Perceived smoothness and hand lag remain unverified. Full checks passed.

## Shared depth scene
- Confirmed Frametop limits published hand detections to two. The new offline scene path has no object slots. Four simultaneous synthetic foreground patches passed stereo projection against flat and curved windows at different distances. At 160×96, scene construction took 36 µs median and two-window projection 159 µs median in this sparse foreground test.
- Synthetic contrast reduction from 128 to eight levels took correct stereo matches from 13,616 to zero. This reproduces a failure mode without establishing the cause of the live result.
- Pinned indoor depth inference through scene construction on synthetic input took 29–31 ms at 112 square and 62–65 ms at 168 square in three warm iterations each. The larger outputs expired. No live metric accuracy, edge quality or temporal stability results. Light hand mode unchanged.

## Frametop voice command tray
- Installed a Frametop-only Plasma tray icon for the searchable command list. Verified live registration as active with six icon sizes. Two programmatic tray activations opened and reused one visible floating sheet. Exact taskbar placement, physical clicks and next-session startup remain unverified.
- Isolated the offscreen icon test on a private test bus. Verified managed entry removal and preservation of unmanaged entries in temporary storage. Full checks passed.

## Desktop launcher and Steam input
- Installed the pinned keyboard override and increased the Steam main page minimum vertical wheel pulse from 115 to 180 ms. Both user services were active after reload. Verified the running pointer binary and unchanged SteamVR process.
- Full checks passed with Frametop 0.4.2. Simulated left and right Meta taps reached the desktop, Shift+Meta toggled Steam once in either press order and Shift+Meta+H retained its action. Physical launcher behavior, scrolling speed and overshoot still need headset testing. Window dragging is unchanged.

## Stereo alignment audit and diagnostic
- Reviewed the previous camera, stereo and shared-scene work. No saved live failure trace was available to independently remeasure the zero-coverage run. The published ring contains luma and timing, with no identified runtime depth export. The failure preceded compositing. See [camera conventions and test procedure](occlusion/README.md#stereo-alignment-gate).
- Added an opt-in five-second local alignment window comparing both camera orders and crop assumptions at a known plane per eye. It uses the existing temporary broker and leaves Room View and compositor installation unchanged. No live camera or headset test ran in this increment.
- Full checks passed against Frametop 0.4.2. Synthetic projection at one, two and four feet across 55, 64 and 75 mm IPDs and three view configurations took 6.24 ms median and 8.47 ms p95 for two eyes and two planes over 27 trials. This excludes display and does not prove physical registration.
- Next verify texture, order, crop and absolute scale on the headset. Establish exposure-to-pose timing and check rotation, translation and IPD against Room View before advancing. StereoSGBM, confidence and hole handling, live panel masks, optimization and hardware acceptance remain open. No new model or compositor was deployed.

## Controller Keep Level and window preferences
- Built and linked the separate checksum-guarded Frametop 0.4.2 experiment with stock grab timing. Placement’s Keep Level defaults off and applies to ordinary physical controller moves. Mouse and hand input paths remain unchanged. The Curve tile and Keep Level save independent choices by app or display key. Shared keys share defaults. See [behavior and rollback](grab/README.md#controller-keep-level-and-saved-curvature).
- Full project checks passed. Simulated 666 poses, menu classification, saved preference reload and deferred restoration for hidden, tiled and moving panels. The full build exposed a misplaced declaration, corrected and checked before rebuilding successfully.
- No deployment or SteamVR restart. Verify both controllers, wrist twist, off-center grabs, push and pull, release, mouse parity, per-app reopening, dashboard transitions and layout precedence in a coordinated headset session.

## Optional local provider
- Run `python3 provider.py` manually to check availability. No startup, desktop, camera or compositor changes. A missing or incompatible provider reports offline.
- The Linux probe sends one STATUS/1 packet over a same-user Unix SOCK_SEQPACKET socket at `$XDG_RUNTIME_DIR/framefix-provider.sock`. Both directory and socket must be owner-only. IDLE/1 and READY/1 are the only accepted replies. Neither grants consent. Keep all implementation details and sensor data outside this channel and checkout.
- Full checks passed with Frametop 0.4.2. Synthetic peers covered idle, ready, timeout, invalid replies and permissions. A separate one-shot stub returned idle and then offline after exit. No SDK, live sensor or headset verification.

## Owner feedback
- Added a standing hands-on test requirement for progress handoffs. An interactive simulation verified manual dismissal, return, hide and reveal behavior with synthetic positions. Owner feedback and physical verification are pending.

## Everyday stutter investigation
- Owner reports intermittent stutter in regular use. Feature rollout paused. No cause established or settings changed.
- Live timing-only check at 144 Hz reported 118 repeated scanouts across six five-second windows, ranging from zero to 62 per window. Worst single record had five repeats. No missing frame indices. Activity was uncontrolled and perceptual correlation is pending. The prior 90 Hz result is not a matched baseline.
- Next repeat with the same workload and refresh rate, then isolate one optional component at a time in a coordinated session.

## 2027-01-01 · Second desktop

Owner saw one desktop after Both screens. Live inspection found two revealed desktops only five degrees apart. Both screens now places free desktop 2 to the right before revealing it. Focused simulations passed. Live placement left desktop 1 unchanged and confirmed matching heights with about 67 degrees of separation. Physical menu check pending.

## 2027-01-01 · Optional iPad view

Owner saw the headset mirror when trying to read a stationary terminal. The observed Steam Link capture was VR. Commands now offers a separate direct browser share and a headset handoff. [Pairing and safety](cast/README.md). No automatic capture or compositor changes.

Synthetic evidence includes peer filtering, role separation, replay refusal, lockout and stream interlock tests. Two headless Chromium profiles exchanged a generated video over loopback. Real Safari, portal source selection, stop latency and headset timing remain unverified. Owner check “Private display A” uses a harmless window first. Move your head and open a different window. The selected window alone should remain visible. Tap Stop and confirm capture ends. Report pass or the first mismatch without screenshots.

## 2027-01-01 · Change window

Owner confirmed the first iPad share works and requested switching from Frame without reconnecting. The host pauses outgoing video for the picker and replaces the track on the same WebRTC sender. Cancel resumes the old source. Private display B checks two harmless windows, cancellation and Stop. Safari switching and headset timing await owner feedback.

## 2027-01-01 · Desktop menu default

Owner requested a regular desktop menu. Ordinary open forced both a floating launch and a lift of docked windows. A hidden viewer entry now targets desktop 1 on launch. Opening an existing sheet reveals its desktop or docks the floating sheet. Center commands keeps the explicit VR option. Mock checks cover launch, focus and docking. Physical placement and owner acceptance remain open.

## 2027-01-01 · Five-digit casting

Owner requested a shorter pairing code. Generator and Safari input now use five digits. Tests cover leading zeros, incorrect lengths and five-attempt lockout. Peer filtering and the second comparison remain unchanged. Fresh iPad pairing awaits confirmation.
