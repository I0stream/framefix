# Steam Frame roadmap
[Daily priorities and acceptance checks](TODAY.md) · [Verification history](PROGRESS.md)

1. Use [Frametop](https://github.com/Frametop/frametop/tree/v0.4.2) screens, floating windows, layouts, profiles and SteamVR startup. Verify two panels, rotated and resized floating app, profile switching, restoration after SteamVR restart and reboot, and concurrent color passthrough.
2. Use local Parakeet and Frametop Voice command prefixes, dictation and controller bindings. Test wake accuracy and unintended activation.
3. Use [Codex app-server](https://developers.openai.com/codex/app-server/) over stdio for thread resume, streamed turns, approvals and interruption. Keep project IDs private. Add local speech playback and notifications.
4. Pair via Tailscale with owner authentication. Evaluate Frametop remote displays and [FrameDock](https://github.com/guix8/framedock), RDP, SSH, SFTP mounts, sync, build, rendering and inference jobs. Test both Mac and Windows companions and reconnect.
5. Benchmark unmodified passthrough first. Frametop camrec borrows XRService buffers with extra privileges. Its hands and NPU services are optional. Measure hand and arm mask latency and edge errors before calibrated stereo, metric per-eye projection, temporal reprojection and furniture tests. Validate fallback on failure. [Arcturus](https://arcturus.vision/developers) documents blending for local apps. [OpenVR 1926](https://github.com/ValveSoftware/openvr/issues/1926) concerns overlay access. [AutoPass](https://github.com/bod09/frame-autopass) switches camera modes and [Steam Link native passthrough](https://github.com/McFredward/steam-link-native-passthrough) targets streaming. Neither establishes metric occlusion. Track [community projects](https://github.com/kosantosbik/awesome-steam-frame).
6. Test persistent PipeWire per-source spatial speakers and stereo playback. Integrate settings and updates across components.

## Active priority — smooth everyday use

Investigate reported stutter before advancing occlusion or spatial features. With SteamVR already running, use `./occlusion/baseline --stutter` for 30 seconds at the usual refresh rate. Compare idle, head motion and normal scrolling in repeatable runs. Avoid builds during measurement. Look for repeated frames and visible hitches. Index gaps indicate incomplete coverage. Stop with Ctrl+C. See AGENTS.md for rollout criteria.

## Pending — near-object occlusion

[Benchmarks and release checks](occlusion/README.md) cover hand masks and the one-foot knee versus four-foot screen case. Next verify live tracking, synchronized stereo and per-eye alignment.

## Automatic maintenance

- [x] Detect changed SteamOS and SteamVR builds before Frametop desktop autostart and the dashboard patch. Keep a separate Native Desktop route, private settings snapshots and local diagnostics.
- [ ] Verify the guard on a real SteamVR restart, reboot and OS update. Confirm the input relay, pointer driver, dashboard, controller dictation, camera and layouts before marking versions known-good.
- [ ] Add health checks for the Steam client, KWin, Frametop releases, Framecorder helper, Codex and voice. Distinguish a sleeping headset from a broken service.
- [ ] Add a local recovery panel with readable results, optional spoken alerts and one-click selective settings restore. Bound snapshot retention while retaining the last verified setup.
- [ ] Automate reversible repairs for known failures with tests and rollback. Keep unknown builds on hold and avoid interrupting sessions, recordings or work. Require explicit opt-in for experimental compositor changes.

## Mouse navigation
- [x] Stage directional edge switching and a Steam menu button with stock pointer fallback.
- [ ] After SteamVR relaunch confirm the driver and input relay, switch between a desktop and command sheet in both directions, test a stacked layout, drag and resize, and click inside Steam.

## Window placement
- [ ] Add **Keep level** to each window’s menu for **Frame controller grabs only**. Match Frametop’s existing mouse drag behavior and leave mouse input unchanged. During a controller grab, keep the window facing the wearer as it moves around, above, below, closer or farther away. Lock roll relative to gravity. Compare the same drag with the mouse and each controller. Verify that twisting the controller keeps the horizontal edge level, release holds the final pose and disabling the option restores regular controller grabs.
- [ ] Verify saved curved and flat choices alongside Keep Level in the separate controller build. Reopen desktop, floating and remote panels, compare app keys, change the radius and check recovery after a coordinated restart.

## Room localization and deferred shared spaces

[Room A](ROOM.md) supports manual registration and desktop pose recovery. Automatic room recognition and the full power-cycle acceptance test remain open.

1. [ ] **Remember placements across power cycles.** Save the position and orientation of windows, virtual speakers and game objects relative to the room. Place an object beside a desk, power Frame fully off and back on, then start from a different spot facing another direction. The object should still line up with the desk. If room recognition is uncertain, ask before restoring and preserve the saved layout.
2. [ ] **Share a space between Frames.** Let a second Frame join by invitation. Both wearers can see and move shared objects from their own viewpoints and opt in to showing each other exactly what they see. Test a game scene, a shared Frametop window and virtual speakers that sound anchored to the same positions as each listener moves. Verify changes in both directions and that either wearer can stop sharing. Use a common room reference for co-located sessions.
