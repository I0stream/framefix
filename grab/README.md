# Grab bar timing experiment

Run `./grab/check` against the installed Frametop 0.4.2 or supply the release root as an argument. The script checks both upstream source hashes, applies the patch to a temporary copy, compiles the changed translation unit and exercises Frametop's tap and carry decisions. Nothing is installed.

The stock bar waits 500 ms unless motion reaches 2 cm or about 4°. Carry starts at the current pose, so early motion can feel lost. The experiment uses 220 ms, 8 mm or about 1° for controller lasers. Mouse, gaze and hand rays retain stock limits. Direct hand grabs use another path. A slow trigger tap could start a drag instead of opening the menu.

A simulated 90 Hz sweep at 0.2 radians/s crossed the stock threshold after 356 ms and the controller threshold after 89 ms. These exclude event delivery, rendering and display latency. Before any deployment, identify the affected input and coordinate an A/B headset session. Check slow taps, deliberate drags, release outside the bar, lost tracking, and accidental moves. Measure press to first visible motion and continuous drag lag separately. Keep the stock compositor available.

Run `./grab/build` with the matching release container already running to compile a full experimental binary in a new private directory under `~/.cache/framefix/grab/`. It uses the release's build commands, two low-priority compile jobs and local headers. The script checks dynamic dependencies and prints the output path. It never replaces the release binary or starts a session.

## Controller Keep Level and saved curvature

Run `./grab/build --level` for a separate Frametop 0.4.2 test binary. This variant uses stock grab timing. It leaves the installed compositor, Native Desktop, and pointer helper alone. Coordinate a headset session before trying a replacement compositor.

In the test build, tap a window’s grab bar and select **Placement → Keep Level**. During ordinary controller moves, the panel center follows the original controller transform and the front faces the headset with its horizontal edge level. Push and pull still change distance. Turning the option off restores rigid grabs. The default is off. Frametop’s physical controller classification excludes the virtual mouse and hand holders but may include other tracked controllers. Separate two-hand turning, explicit rotation, layout moves and mouse dragging keep their existing behavior.

Use the bar menu’s existing **Curve** control to remember curved or flat independently of Keep Level. Frametop continues to manage the radius. Both choices are stored in a private local file at `~/.config/framefix-windows.txt` by Frametop app or display key, up to 500 keys. Multiple windows with the same key share the last saved choice on reopening. Unidentified panels have session-only changes. Dashboard tiles use their own curvature. A saved choice applies once the panel is visible, untiled and idle. Later layout changes can override it. To reset these preferences, move that file aside while the experimental compositor is stopped. Stock Frametop ignores it.

For a headset check, compare the same desktop and floating panel with the mouse and each controller. Grab off-center, twist the wrist, move above and below eye height, push and pull, release and check for jumps or drift. Toggle Keep Level off to compare. Set one app curved and another flat, reopen both, then reverse the choices and repeat. Check manual and automatic radii, untile a panel, and verify the choices after a coordinated restart. No live behavior is implied by the synthetic checks.

## Always face the headset during moves

`./grab/build --polar` builds a separate opt-in compositor. It takes the centre of the moving window and turns its front toward the current headset position on each update, including above and below eye height. The horizontal edge stays level. Ordinary controller, mouse and hand-ray moves and toggle carry share this rule. Explicit Alt rotation, two-hand turning and whole-layout grabs keep their own controls. The orientation stays put on release. This variant uses the stock menus and grab timing. It does not install itself.

Coordinate a headset session before switching compositors. Move an off-centre grab left, right, high and low with the mouse and both controllers. Check that the face stays square to the viewer and the top edge remains horizontal. Check for cursor slip, release jumps and stutter. End by releasing the grab and returning to the stock compositor at the coordinated break.
