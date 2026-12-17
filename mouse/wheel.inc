    framefix::Wheel steamWheel;
    bool overSteamPage() const {
        return active && dashboardUp && !framePaused && !leftDown && !rightDown &&
            !aimHeld && !carryTurn && !fr.rayMode && !gazeOn && !onVrSettings &&
            pass.valid && !pass.onEdge && !pass.occluded && pass.gen==visibleGen &&
            pass.key=="valve.steam.gamepadui.main" &&
            Clock::now()-pass.at<std::chrono::milliseconds(150);
    }
