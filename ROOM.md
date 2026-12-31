# Remember a desktop in the room

**Room A** uses three stationary marks and the tracked left controller to register the same room after a restart. No camera images, network or background process are needed. Frametop must be running with one to three desktop screens set to **In the Room**. Leave floating apps, speakers and game objects out of this test.

1. Save work and confirm access to Native Desktop. Choose three stable marks A, B and C on a desk. Separate A and B by at least 70 cm. Put C at least 35 cm away from the line through A and B. Mark the outline of the controller at each point to repeat position and orientation.
2. Arrange the screens. Run `./room save` in Konsole. Follow the prompts in order A, B, C, A. Rest the controller on each mark, press Enter with the other hand and hold still for the half-second sample. Replacing the saved room requires confirmation.
3. When convenient, power off and restart Frame. Reopen the same screens from a different position. Run `./room restore` and repeat the marks in the same order. The tool fits translation and yaw with gravity fixed. It rejects a maximum landmark error over 18 mm or a repeated A more than 15 mm away. Similar triangles in other rooms can pass. Confirm the physical location yourself.
4. Review the proposed displacements. Type `apply` to move the desktop screens or anything else to cancel. Check against the original desk positions. The landmark residual measures the fit, not final placement accuracy. Report **Room A pass** or the first mismatch and approximate direction and distance.
5. Run `./room undo` and type `apply` to return to the prior positions while the restored layout is still unchanged. Use Native Desktop if tracking or the screens service fails. Restore and undo move the live screens. They do not edit saved workspace profiles.

One local room, its previous revision and the last undo snapshot are stored under `~/.local/state/framefix/room/` with private file permissions. Keep this spatial data local. Automatic recognition and drift correction during tracking resets remain open.
