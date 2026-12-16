# Occlusion experiments

Nothing here runs at startup or changes the desktop. Run from the repository root on a Frame with Frametop 0.4.2 and its build headers, GCC, jsoncpp, SteamVR, EGL/GLES, DRM and GBM development files. The scripts build in a temporary directory. No camera images are collected.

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
