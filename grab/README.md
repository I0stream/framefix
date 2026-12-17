# Grab bar timing experiment

Run `./grab/check` against the installed Frametop 0.4.2 or supply the release root as an argument. The script checks both upstream source hashes, applies the patch to a temporary copy, compiles the changed translation unit and exercises Frametop's tap and carry decisions. Nothing is installed.

The stock bar waits 500 ms unless motion reaches 2 cm or about 4°. Carry starts at the current pose, so early motion can feel lost. The experiment uses 220 ms, 8 mm or about 1° for controller lasers. Mouse, gaze and hand rays retain stock limits. Direct hand grabs use another path. A slow trigger tap could start a drag instead of opening the menu.

A simulated 90 Hz sweep at 0.2 radians/s crossed the stock threshold after 356 ms and the controller threshold after 89 ms. These exclude event delivery, rendering and display latency. Before any deployment, identify the affected input and coordinate an A/B headset session. Check slow taps, deliberate drags, release outside the bar, lost tracking, and accidental moves. Measure press to first visible motion and continuous drag lag separately. Keep the stock compositor available.

Run `./grab/build` with the matching release container already running to compile a full experimental binary in a new private directory under `~/.cache/framefix/grab/`. It uses the release's build commands, two low-priority compile jobs and local headers. The script checks dynamic dependencies and prints the output path. It never replaces the release binary or starts a session.
