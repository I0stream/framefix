# Working on Framefix
Keep existing settings and the Native Desktop fallback. Use user services, checksum-pinned releases and reversible changes. Never restart SteamVR under an active user without coordinating the headset test. Keep credentials, transcripts and camera data out of Git. Keep network services private. Benchmark each depth stage before advancing and never auto-install experimental compositor changes.
Run ./check with a matching Frametop source tree, update PROGRESS.md and commit verified increments. Distinguish simulated checks from headset observations.

This project's main branch is public. On the maintainer headset, commits to main automatically push to I0stream/framefix. Inspect staged changes before committing. Keep local inventory, account information, personal paths and runtime logs out of public files.
At the end of each action that creates commits on main, verify that GitHub’s main branch matches the final local commit. If the automatic push missed it, retry with a normal git push to origin main. Never force-push. End the response with the GitHub push result and a link to the verified commit, or clearly report any push or verification failure.

Keep COMMANDS.md current when voice behavior changes. Include natural phrases, limitations and output locations. Run ./check for coverage. ./check_capture is a separate live headset recording test that temporarily captures the headset view and system audio.

## Project status
When the owner says "status" in chat, give a concise project-wide report. Check ROADMAP.md, PROGRESS.md, recent commits and the working tree first. Use these sections.
- **Where we are** — summarize what works and what changed. Separate live verification, simulations and untested work.
- **What needs doing next** — prioritize immediate actions, blockers and any owner input needed.
- **What we need to test** — give a prioritized checklist with steps and expected results. Separate physical headset checks for the owner from automated checks I can run. Flag prerequisites, interruptions and unverified results.
- **What remains** — cover outstanding milestones and acceptance tests across the full project.
- **What's missing from the vision** — give your own assessment of overlooked needs, why they matter and practical suggestions. Label proposals separately from agreed scope.

Keep optional private providers outside this repository. Never inspect or upload private SDK materials, access links, integration code, build output or camera-derived data. Use synthetic peers for public development. Keep the public provider probe status-only and opt-in.

## Owner feedback
For every progress handoff, include a short named test the owner can try, exact steps, expected behavior, how to stop or undo it, and an easy way to report a pass or the first mismatch. Label simulations and physical headset checks separately. Explain prerequisites and interruptions. If the feature cannot be tested yet, say why and offer the closest safe observable check. Track owner feedback separately from automated results.

## Everyday performance comes first
Treat stutter or degraded ordinary use as the highest priority. Pause feature rollout during regressions. Compare the same workload and refresh rate with one change at a time, including owner feedback. Keep experiments off by default. Improve any feature that causes a regression or disable and remove it if it cannot meet the baseline. Coordinate interruptions and preserve Native Desktop.

## Daily work and corrections

Read TODAY.md at the start of work and for status. Maintain a short dated plan using its daily routine. Prioritize uninterrupted game development and reliable basics. Keep owner feedback separate from automated evidence. Update the active item and PROGRESS.md when the evidence changes.

For a correction, identify the exact trigger, expected result, observed result and suspected cause separately. Say promptly if a defect is reproduced, a check looks correct, evidence contradicts a proposed explanation, or the result is inconclusive. Explain the decisive observation and what could disprove the current explanation. A passing simulation cannot close a headset report. If a check looks correct, investigate the next plausible cause before changing behavior.

Reproduce first where safe. Add a regression check that would catch the failure, run the focused test, then run ./verify on the staged changes before committing. It runs ./check on the staged snapshot with the matching Frametop source. Inspect the staged diff and confirm the tested tree matches the commit. If the staged tree changes, repeat verification. Report blocked checks explicitly. Keep tests on demand during development, outside live performance samples. Never automate disruptive owner checks, capture or updates as part of this suite.
