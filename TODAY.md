# Framefix daily work

## 2026-12-31 · Grip continuity

Check palm to forearm continuity across a window edge offline. Keep live compositor changes pending coordinated alignment, performance and rollback checks.

## 2026-12-31 · Physical controllers

Check controller outlines, tracking loss and laptop coexistence offline. Keep Steam overlays unchanged. Resolve first-use model load before live trials.

## 2026-12-31 · Laptop occlusion

Test a stationary laptop and limb together offline. Keep live cutouts off pending registration, alignment and matched performance checks.

## 2026-12-31 · Screen preference

Check One screen and Both screens across startup offline. Leave the headset restart to the owner.

## 2026-12-31 · Codex voice and wake phrase

Check Codex launch and wake phrase changes offline. Leave live microphone and headset checks to the owner.

## 2026-12-31 · Stick finish

Coordinate a relay refresh and global overlay permission separately. Verify one click ends dictation without pasting. Keep occlusion offline pending alignment and performance checks.

## 2026-12-31 · Codex power

Check idle protection during active turns and release at 15%. Keep display standby unchanged. Physical removal test pending.

## 2026-12-31 · Room, stereo masks and voice

Verify manual room registration and rollback offline. Compare the stereo candidate with the reference before any live cutouts. Verify Stop listening without muting the session. Keep Native Desktop and active work undisturbed.

## 2026-12-30 · FF-DOUBLECLICK

Desktop double-click and dictation approved. Offline checks passed. Owner reports dictation worked. Check “Xbox, dictate” and incremental typing separately before everyday use. Keep live rollout paused pending coordinated input relay update and headset checks.

## 2026-12-28 · Spatial roadmap

Record room localization and shared spaces for later. Keep rollout paused and leave active sessions undisturbed.

## 2026-12-23 · Headset reset

1. Keep live snow disabled. Check the launcher offline only. No headset retry.
2. Confirm ordinary Native Desktop recovery before further work. Keep rollout paused.

3. Wake A pending. Compare the dashboard and free screens against one landmark after ordinary sleep. Leave saved placement unchanged.

## 2026-12-23 · Restore selection

1. Keep active work uninterrupted. Both buttons failed on stock and modified pointers. Mouse E after a coordinated headset restart when work is saved. Check Native Desktop access first.
2. Owner confirmed the Rank B alignment sweep. Test repeated textures before live depth. Snow A suspended after reset. Hands B separates left offset from adaptive tracking lag. Knee depth remains offline.
3. Hold feature rollout. Audio A, Black B, stutter and fixed-heading Turn A remain pending.

## 2026-12-23 · Extra black panel

1. Keep Steam forwarding off. Black A confirmed the extra tile. Check native dashboard access with Black B before resuming Steam panel work.
2. Keep stutter checks and fixed-heading Turn A pending until the view is clear.

## 2026-12-21 · Basics first

**Goal** Resume a game development session without hunting for windows, losing work or interrupting SteamVR.

| Priority | Work | Automated or measured evidence | Owner feedback | Next decision |
|---|---|---|---|---|
| 1 | Smooth desktop during editing | Earlier 144 Hz sample lacked a controlled workload | Stutter reported, repeat pending | Compare the same scroll and head movement at the same refresh rate before and after one change. Stop rollout on regression. |
| 2 | Screen placement after reopen | Height A within 1 cm. Turn A showed a small left turn together and a larger headset turn. | Earlier clockwise shift reported. Turn A perception pending. | Repeat Turn A facing the same fixed landmark at both samples and during reopen. Separate Framefix reopen, native startup and reset. |
| 3 | Repeatable checks | Staged verification and read-only comparison added | No headset acceptance required for the runner | Run the staged suite before each commit. |

**Later** Check editor, terminal and browser recovery with disposable work. Test polar dragging in a coordinated session. Leave occlusion off during ordinary work.

## Turn A · Horizontal movement on reopen

With work saved and the same visible free screens, run `python3 placement_check.py before`. Say **Close workspace** then **Reopen workspace** once without dragging or saving. Reopen may start apps. Run `python3 placement_check.py after` within 15 minutes. Expect near-zero angular change with the same position and heading. Positive angles mean right. Compare screen movement with the reference turn. A new tracking space or changed screen set makes the test inconclusive. A standing-space shift can still affect both readings.

Report **Turn A steady** or the first visible shift. Stop with **Show screens** if hidden. The private runtime sample is removed after comparison or by `python3 placement_check.py clear`.

## Height A · Framefix reopen

Use an existing saved workspace and a running desktop with free screens. Finish or save current edits first. Reopen can start apps and move panels. Skip during active work. No restart or recording is needed.

1. Sit normally. Run `python3 height_check.py` in the checkout and note the starting differences. This step alone is read-only.
2. Say **Close workspace**. Expect the screens to hide while apps stay running. Say **Reopen workspace** once. Keep the same posture. Run the comparison again after placement settles. Repeat once without dragging, resetting or saving.
3. Expect each listed height within 1 cm of its saved eye-relative offset. This is a diagnostic tolerance. Report comfort separately. Hidden, pinned and absent screens are excluded. Missing measurements are inconclusive.
4. Stop at the first mismatch. Say **Show screens** if the workspace stays hidden. Use `./reset-link standard` for a fresh eye-level row if needed. This moves screens and leaves the saved profile intact.

Reply **Height A pass** or **Height A, first reopen, screen 2 too high**. Include the actual trigger if different. No screenshots, logs or project names needed.

## Daily routine

At the first work session each day add a dated section with up to three priorities, a usable outcome and the next test. Carry forward unresolved basics explicitly. Keep previous outcomes in [PROGRESS.md](PROGRESS.md). Use [ROADMAP.md](ROADMAP.md) for longer-term scope. A proposed daily list can change with the owner's plans.

## 2027-01-01 · Second desktop

Check Both screens from One screen. Verify desktop 2 appears on the right without moving desktop 1. Owner confirmation pending.

## 2027-01-01 · Private iPad display

Keep compositor trials paused and verify desktop continuity. Test [Desktop in Commands](cast/README.md) with a harmless window on trusted Wi-Fi. Check isolation, legibility and stop behavior, then compare matched idle and sharing frame times. Keep Steam Link for headset viewing.

## 2027-01-01 · Switch the iPad view

Initial sharing works per owner. Keep desktop continuity and the compositor pause in place. Check Change window with two harmless windows and cancel once. Verify Safari stays paired and Stop ends capture. Matched frame timing remains open.

## 2027-01-01 · Desktop menu

Check Menu A from the tray. Open on desktop 1, click again to focus, choose Center commands to float, then click normally to dock. Escape closes the menu. Confirm desktop continuity and keep compositor trials paused. The iPad switch check remains open.

## 2027-01-01 · Five-digit casting

Check a fresh Safari pairing with five digits and compare the second code. Desktop placement and iPad switching checks remain open.
