# Occlusion experiments

Nothing here runs at startup. The optional hand session changes live desktop cutouts until stopped. Run from the repository root on a Frame with Frametop 0.4.2 and its build headers, GCC, jsoncpp, SteamVR, EGL/GLES, DRM and GBM development files. The synthetic benchmarks build in a temporary directory and use no camera images.

| Probe | What it measures | Observed median / p95 |
|---|---|---|
| `./occlusion/baseline` | Live Room View, 90 Hz, SteamVR compositor GPU time, 483 records, zero reported drops | 2.94 / 3.33 ms |
| `./occlusion/bench hands` | Synthetic hand and forearm projected into two eyes with Frametop | 7.39 / 7.55 µs |
| `./occlusion/bench gpu` | Offscreen stereo composite and GPU wait, one static 1080p panel | 3.09 / 3.88 ms |
| Same, changing panel | New content serial each frame | 3.00 / 3.91 ms |
| `./occlusion/bench depth` | 2,048 synthetic pixel pairs using local Arcturus calibration, triangulation and two eye intersections | 0.91 / 1.37 ms |
| `./occlusion/bench match` | CPU block matching and reciprocal check, synthetic rectified 160×96 pair | 4.39 / 5.02 ms |

These are separate workloads. They do not measure total latency. The GPU probe waits for completion. Run it outside demanding VR sessions.

## What passed

A surface one foot away projects to different positions on a flat four-foot-distant panel in each eye. The geometry probe rejects stale pairs, excessive camera skew, inconsistent rays and points behind or very close to the panel. Its 50 ms age, 3 ms skew and 2 cm margin are provisional. The factory calibration round trip uses the same model in both directions. Camera order, crop, scaling and alignment to Room View still need independent verification.

The separate matching probe uses ideal rectified cameras, a textured ellipse at one foot and a textured wall at six feet with slight noise. Each eye recovered 1,768 of 2,021 foreground pixels with zero false background holes. Blank images produced empty masks. This misses edges and cannot establish performance on plain fabric, moving legs or actual fisheye images.

## Before live use

1. Test Frametop hand and forearm cutouts with temporary authorized camera access. Measure tracking latency, edge error, frame drops and recovery after tracking stops. These masks cannot cover knees.
2. Verify synchronized color access. OpenVR reported a camera but all three frame size queries failed in the baseline. Validate the actual stereo feed against known distances before combining matching with calibration.
3. Benchmark rectification, confidence filtering, temporal stability and pose reprojection separately. Compare accelerated matching with the CPU reference. Test a moving knee and stationary furniture in each eye.
4. Prefer per-panel alpha through Frametop. Clear masks on missing or stale data and verify ordinary passthrough survives service failure. Keep compositor experiments separate and opt-in.

## Synthetic curved panel pipeline

Run these stages in order with the same Frametop release as the baseline. They generate test patterns in memory. No broker, camera feed or compositor is started.

| Command | Measurement | Median / p95 |
|---|---|---|
| `./occlusion/bench rectify` | Remap two simulated fisheye ramps to 160×96 parallel views using factory calibration | 0.064 / 0.137 ms |
| `./occlusion/bench curved` | 2,048 surface samples projected onto a cylinder in both eyes | 0.198 / 0.203 ms |
| `./occlusion/bench match` | Original CPU reference plus untimed disparity comparison against sliding sums | 4.95 / 5.63 ms |
| `./occlusion/bench pipeline` | Remap, reciprocal matching, geometry and two sparse curved masks | 2.23 / 2.55 ms |

Map construction took 2.30 ms once in the ramp probe. The pipeline renders an artificial one-foot textured patch against a six-foot wall with a four-foot panel. It chooses the focal length for integer disparities and assumes a stationary head, 64 mm eye separation, known crop and ordered sensors. Updating column sums and reusing each cost for both eyes reduced the initial full pipeline median from 11.68 ms. The resulting masks covered 1,526 and 1,512 pixels. A wall alone, missing input, excessive skew and stale input produced empty masks.

These sparse sample counts do not measure silhouette accuracy. The same calibration generates and rectifies the images. No capture, queueing, tracking, GPU upload or display time is included. Before connecting real feeds, validate camera order, clock domains, crop and synchronization, measure false holes on moving subjects, and reject masks that expire before display. Keep flat and curved projection tests separate.

### Stereo timing check

With an authorized broker already publishing two color feeds, run `python3 occlusion/timing.py`. It reads metadata for six seconds, skips torn and preexisting samples, and reports counts, paired rate, matched capture skew and elapsed time from the earlier dequeue to publication of both frames. The reader requests no new feed and saves no samples. Only pairs within 3 ms contribute to the timing distribution. Compare pair counts with both input counts to detect excessive rejection. Publication timing excludes exposure and display latency. Run `./check` for synthetic ring tests.

### Temporary hand cutouts

With SteamVR running, Room View on and cutouts off, run `./occlusion/session start` in a host terminal. Inspect the launcher first. It checks the stock broker and tracker hashes and requests local sudo authorization for temporary process inspection and camera buffer access. Mono tracking camera frames stay in memory. This uses a transient user tracker with gestures disabled. After authorization, the private tmux session detaches automatically. Closing the visible terminal after detachment leaves the cameras active until SteamVR ends or tracking stops. For a foreground session use `./occlusion/session on` and keep its terminal open. Use `./occlusion/session off` to stop and restore the previous matte and margin. Check with `./occlusion/session status`.

The test uses a mesh with 0.35° base padding and 8 ms motion padding capped at 0.45°. Watch for clipped fingertips during fast movement. Test on a docked desktop panel. Stock tracking estimates only a short forearm segment. It does not cover knees, feet, native SteamVR overlays or floating windows.

### Floating main surfaces

`./occlusion/bench floating` checks two synthetic eye crops, moving the crop without changing the frame serial, and invalid bounds. `./grab/build --floating` compiles a separate compositor under `~/.cache/framefix/grab` without installing or starting it. The patch excludes popups, held or dragged floats and wallpaper mode. In-headset alignment, mouse targeting and restoration still need a coordinated test.

### Guided 10-second video

Sit down, hide private content and arrange a docked Frametop panel beside SteamVR. Position the lower edge of the desktop in front of your knee. With Room View and hand cutouts running, execute `./occlusion_video.py` from the repository root. If needed, start `./occlusion/session start` in a separate host terminal first and stop it afterward. The video script leaves tracking settings alone.

Two headset notices give you time to get ready. During the silent recording, follow the red-dot prompts every 2.5 seconds. Sweep spread fingers across the desktop, turn your wrist to show your forearm, sweep across SteamVR, then look down at your knee and foot. Keep your foot planted. The prompts may appear in the clip.

Framecorder stops automatically. The script verifies video packets and duration, prints the path and displays a save notice. Look for `~/Videos/framecorder/Occlusion-*.mp4`. Existing pairing settings may sync the headset view, including visible surroundings. Review the clip before sharing. Interrupted tests may leave a partial file.

### Tracked controllers

**Controllers A** requires the matching source and installed Frame controller models. Run `./occlusion/bench controllers` without arguments. Expect preparation time, sampled shortfall below 3 mm and projection timings. Ctrl+C cancels. Report Controllers A pass or the first failure. This offline check compares the reduced convex parts against model vertices across 1,024 directions per part before projection. It cannot measure physical fit, concave gaps or visible lag. The floating GPU test also checks that a laptop stays visible when controllers move behind a window or lose tracking.

The isolated `./grab/build --floating` experiment also supports both physical Frame controllers while Room View and cutouts are enabled. It reads the installed SteamVR models locally and approximates the trigger, body and grip with separate convex hulls. Valid controller poses work independently of hand detections. Unknown models, virtual pointers and invalid tracking contribute no mask. Native SteamVR panels remain outside this renderer.

- `./occlusion/bench controllers` checks synthetic stereo projection, depth rejection and tracking validity with the locally installed models.
- `./occlusion/bench controllers live` checks current controller roles and mask construction without drawing or requesting cameras.
- `./occlusion/bench floating` checks controller transparency and restoration in both eyes on a synthetic GPU surface. Its printed timing covers the copy phase only.

### Proposed scene depth comparison

Compare a small streaming metric video model and a calibrated stereo model against the existing matcher using the same synchronized inputs. Measure end-to-end depth age, frame time, edge displacement, stationary flicker and trails after fast motion. Validate metric distances first. Compute one shared depth estimate per camera sample, reproject it to each current eye and compare it with the actual flat or curved surface along each ray. Retain confident history only where motion and depth agree. Drop stale or newly uncovered regions. Keep direct controller poses as an independent reference. No model is bundled or enabled.

### Opt-in performance probes

Stop the hand session first with **Occlusion off** or `./occlusion/session off`. The command waits for camera cleanup and checks the compositor state. It does not stop unrelated services. The following probes can compete with VR rendering. Run separately when the headset is idle.

- `./occlusion/session stereo` starts the temporary broker with stereo luminance feeds after local authorization. It measures six seconds of metadata and then, if synchronized pairs exist, five seconds of in-memory matching. It prints aggregates only and leaves hands off. Use Ctrl+C or the off command to interrupt. The probe assumes the stock camera order, half resolution and subtract-crop calibration. It rejects pairs over 3 ms apart or over 50 ms old from dequeue. The reverse comparison swaps already rectified images to check disparity direction. It cannot verify calibration. Zero coverage means there is no usable depth result.
- `./occlusion/neural` downloads checksum-pinned ONNX headers and the quantized Depth Anything V2 Metric Indoor Small export to `~/.cache/framefix/depth` on first use. It uses the matching bundled runtime, two CPU threads, synthetic input, one warmup and 20 timed iterations per size. Check finite output and latency only. This tests neither camera accuracy nor streaming stability. Run in the foreground and interrupt with Ctrl+C. No inference service is installed.

### Lighter hand tracking

Use `./occlusion/session light` instead of `start` for two inference threads, a nice increment of 12 and an 18 Hz tracking ceiling with adaptive slow-hand updates. The same mesh and margin are used. This can increase hand lag. The compositor can still redraw each visible panel every display frame. Stop with **Occlusion off** before switching modes. Neither mode starts automatically.

### Shared metric scene

`./occlusion/bench scene` converts an axial depth image into room-space points once using the rectified camera pose at capture. It projects those points into each current eye for two panels at different distances. Four synthetic patches are visible through the farther curved panel and only two through the closer flat panel. Invalid samples, distant walls and expired frames leave the panel opaque. The output is a sparse binary mask. Holes between samples and temporal stability still need work.

`./occlusion/neural scene` feeds the pinned model's output into the same geometry with synthetic pixels and assumed camera intrinsics. It runs one warmup and three timed iterations per input size. The 50 ms age check starts at inference for this test. Live use must include camera age, preprocessing and display latency. No live camera input, compositor or persistent service is attached to this probe.

## Low-contrast stereo experiment

Run `./occlusion/bench rank` without a camera. This adapts the [Zabih and Woodfill rank transform](https://courses.cs.duke.edu/spring06/cps296.1/handouts/Zabih%20Woodfill%201994.pdf). Each pixel counts darker neighbours in a 5×5 patch. Multiply the count by four before the existing reciprocal SAD matcher. Require five of nine local disparities to agree, including the centre. Rank depends on local ordering, so a constant brightness offset can cancel. It cannot recover information from a uniform surface.

The benchmark compares rank and per-image min/max stretching to 0–96 against raw SAD on the same synthetic 160×96 pairs. It alternates execution order and excludes the first pair. Counts use the common valid interior. Both candidates apply the same local support check. The offset trial changes the matched area and leaves the unmatched border unchanged to test sensitivity to outliers. Measure more than one seed, repeated textures, vertical error, noise, motion and edge loss before considering live use. Neither the snow renderer nor hand tracking consumes this output.

## Arcturus capability review

The [public developer guide](https://arcturus.vision/developers) describes local OpenXR alpha blending and says direct camera access is unavailable through the public API. A local scene can test transparent edges over passthrough. That test cannot establish access to depth or support for Framefix’s OpenVR overlays. [OpenVR issue 1926](https://github.com/ValveSoftware/openvr/issues/1926) describes a related overlay limitation in a streamed scene.

The following are proposals conditional on documented capabilities. No private interface was evaluated. Keep the public provider probe status-only.

| Potential input | What Framefix could reuse or improve | First independent measurement |
|---|---|---|
| Metric depth with confidence, intrinsics and capture pose | Skip stereo matching and feed the shared scene. Convert range along a ray to axial metres if needed. | Check scale at centre and edges, valid foreground coverage and false holes behind each panel. |
| Rectified stereo with timestamps and calibration | Replace guessed crop and warp with known camera rays. Keep matching. | Measure vertical correspondence error, contrast and usable disparity at known distances before changing thresholds. |
| Capture clock mapping and pose history | Reproject into each eye at display time to reduce drift during head turns. Moving limbs still need fresh depth. | Compare stationary edge error at rest and during turns. Measure exposure-to-display age including queueing. |
| Person or hand masks alone | Refine silhouettes near reliable depth samples. A silhouette alone cannot tell which panel is closer. | Compare edge jitter and incorrect cutouts with an arm in front of one panel and behind another. |

Start with synthetic inputs. Before any live trial, resolve ordinary-use regressions and establish a matched baseline. Benchmark one stage at a time. Reject stale or uncertain samples and leave the panel opaque. Only advance after the one-foot object, four-foot panel and farther wall separate correctly in both eyes without added stutter.

## Stereo alignment gate

### What the current path supplies

- Frametop 0.4.2 `hands/camd/xrcams.c` describes packed 10-bit Arcturus YUV. `camd.c` samples the high eight bits of luma at even coordinates at scale two. It rejects detected torn buffers and the seam of a warped half-size copy. This is an image upstream of the displayed Room View. The exact ISP warp and correspondence to Room View remain unverified. The ring has no depth channel. The checked OpenVR header supports application depth submission. Neither it nor the inspected screen and camera paths exposed a readable Room View depth map, disparity or mesh. Internal runtime resources remain unknown.
- `hands/track/calib.cpp` reads factory KB intrinsics (fx, fy, cx, cy, k1–k4), valid width 1972, crop offsets and camera-to-CAD poses. It converts translations from millimetres to metres and applies inverse head-to-CAD. Pixel coordinates increase right and down. Head axes are right, up and backwards. The preview adds 0.25 output pixel to both principal coordinates to test even-sample decimation instead of bin centres. The original stereo benchmark stays unchanged.
- `capture_ns` is a V4L2 camera timestamp. Compare it between color feeds only. Dequeue and publication are monotonic. The prior 0.167 ms p95 pair skew does not bound exposure-to-display age. A calibrated clock mapping and capture-time head poses are still needed. The alignment window assumes a stationary head and target.
- Rectified rays use right, down and forward with positive axial depth. A future live path must take points from capture head space into the same tracking universe as the panels, then use current head and eye transforms. `screens/handrender.cpp` already composes head and eye positions. `scene.h` intersects rays with flat or cylindrical surfaces in metres, maps to top-down panel UV and keeps separate masks per eye. Apply masks to panel alpha before overlay submission, accounting for floating source crops and stereo texture bounds. Transparent pixels on a nearer panel also expose farther panels, so each needs its own test. Stock Room View supplies the visible background.
- The zero-coverage result arose before any overlay submission. Compositor order cannot explain that result. The SAD uniqueness threshold alone rejected the low-contrast synthetic scene. Wrong order before rectification, crop, exposure, texture and vertical error remain plausible. Swapping already rectified images tests a different hypothesis.

### Repeatable test

Run `./occlusion/bench alignment` for synthetic planes. It checks expected pixel values, cross-camera agreement, wrong range, swapped inputs, missing data and low texture. It uses factory calibration for synthesis and projection, so shared calibration errors can pass.

For the five-second live preview, start with Room View on, hands and cutouts off, and no other camera client. Use a well-lit, flat, nonrepeating printed pattern covering the central half of each view. Place it perpendicular to the forward axis at a measured distance from the **head origin**. Record any uncertainty in that reference. Keep still. Run `./occlusion/session align 2` from the desktop terminal and authorize locally. Repeat with `align 1` and `align 4` at the corresponding distances in feet. Qt 6 Widgets and the SteamVR client library are required. The local window shows camera imagery. Keep recording and screen sharing off. Close it or use Ctrl+C to stop. No images are written by the probe.

Columns use the current left and right OpenVR eye transforms and projection tangents. Rows compare crop subtraction on/off with camera nodes 0/3 or 3/0 assigned **before** projection. The left camera contributes red and the right contributes cyan. Look for neutral, single edges in both columns. The score is central normalized correlation, with 1 indicating perfect positive correlation. Insufficient texture or persistent colored doubles means repeat with a better target or revisit calibration. Do not select a calibration from one score. Require consistent ordering across ranges and repeat after an IPD adjustment. A wrong assumed distance should worsen registration.

This is a desktop comparison, not a through-lens overlay. Before depth rendering, verify absolute alignment against Room View with an independently surveyed target and timestamped poses. Check stationary offsets first, then slow yaw, lateral translation and a return to rest. Measure residuals per eye and repeat at different IPDs. Do not interpret moving frames from this fixed-plane test as motion compensation.

## Five-foot desktop row

Run `./occlusion/bench scene` with the matching Frametop source. This offline test uses synthetic depth only. It models two 1.6 m wide curved panels at 1.524 m with an 8 cm gap and 64 mm eye separation. At one and two feet, a centre-line point should cut only the right panel for the left eye and the left panel for the right eye. A second check aims directly at a panel to distinguish true depth rejection from a miss in the gap. Points at five and ten feet must leave the panel intact.

A moving two-foot patch crosses the gap over 100 synthetic 160×96 frames. Timing includes room-space conversion and projection into both eyes for both panels. It excludes depth acquisition, estimation, mask upload, rendering and display. Stale and missing samples must clear previous masks. This tests projection given known distances. Live metric accuracy, edge quality and registration remain open.

## Stereo mask experiment

Run `./occlusion/bench census` for synthetic repeated textures and exposure changes. Compare `./occlusion/bench pipeline` and `./occlusion/bench pipeline census` under the same load. Both return separate masks for the two eyes of a simulated curved panel. The candidate uses eight centre-symmetric Census comparisons, 5×5 rolling Hamming sums, Arm NEON bit counts, two-way matching and a neighbourhood vote. Unknown depth leaves the panel solid. A same-view repeat check rejects some aliases outside the disparity search. Repetitions beyond 40 pixels, sensor noise, reflections and motion can still fool it.

**Mask A** requires Room View on, other trackers and cutouts off, no recording or screen sharing, and local camera authorization. Save work first. Run `./occlusion/session masks` in Konsole. Keep still and place a textured object about two feet away against a background over six feet away. The five-second desktop preview shows the two eyes side by side. White marks indicate proposed cutouts in a four-foot curved test panel. The far background should stay black. Move the object away and check for lingering white patches. Close the window or press Ctrl+C to stop. Report Mask A pass or the first eye and distance that failed. No frames are saved by the probe.

This preview uses assumed camera ordering and crop. It cannot establish actual Room View alignment, motion compensation or final display latency. Complete independent stationary and moving alignment tests before changing panel alpha. Use the existing Framefix **Occlusion on** for hand and forearm cutouts only.

## Laptop in front of a window

**Laptop A** runs offline with the matching Frametop source. Run `./occlusion/bench laptop`. Expect a stereo projection timing line and a successful exit. Ctrl+C cancels. Report Laptop A pass or the first error. The test uses synthetic laptop corners and a simulated limb. It needs no camera, headset restart or settings changes.

The two hinge endpoints, top left and front left define separate display and keyboard surfaces in standing coordinates. This can represent a glossy screen without matching its changing contents. Both eyes project the surfaces independently. A closer window should stay solid. The caller must invalidate registration when the laptop moves, the lid angle changes or tracking resets. No live registration or automatic movement detection exists yet.

For a separate offscreen GPU test, run `./occlusion/bench floating` outside performance samples. It briefly uses the render device with a synthetic cropped window and checks alpha for both eyes. Its printed copy timing excludes the laptop checks. No compositor is installed. Live use still requires measured registration, alignment checks, a rollback test and matched workload timing.

**Grip A** runs offline. With matching Frametop source, run `./occlusion/bench grip`. Expect a pass for reach, uncertain tracking and removal. Ctrl+C cancels. Report Grip A pass or the first failure. The separate floating GPU check samples a continuous line through the synthetic palm, wrist and forearm in both eyes with and without a controller. It checks hand loss separately.

Only the experimental floating build prepares both controller shapes at startup and extends mesh forearms for fitted stereo hands with confidence at least 0.8 and plausible wrist-to-elbow distance. Reach scales from 18 to 24 cm for an average hand, capped at 26 cm for the extension. The elbow is inferred. A wrong direction can reveal extra background, and a missing hand leaves only the controller. Steam overlays are unchanged.

Physical acceptance requires a coordinated temporary renderer test with saved work, verified rollback, Room View and mesh tracking. Compare the same workload and refresh rate. Raise a gripped controller across the lower window edge, pause, rotate and lower it. Check both eyes for continuity, offset, background leakage, lag and stutter. Stop with **Occlusion off** at the first mismatch. Disabling cutouts leaves the renderer running until rollback.
