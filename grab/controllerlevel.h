#pragma once
#include "posemath.h"

namespace framefix {
// Snapshot the device decision once per grab. A lost head pose must never
// revert to an unrestricted wrist rotation halfway through a move.
inline bool levelMove(bool enabled, bool moving, bool controller) {
    return enabled && moving && controller;
}

template<class M>
bool faceWearer(M &panel, const M &head) {
    double at[3], distance2 = 0;
    for(int i=0;i<3;i++){
        at[i]=panel.m[i][3];
        double delta=head.m[i][3]-at[i];
        distance2+=delta*delta;
    }
    if(!std::isfinite(distance2) || distance2<.0001) return false;
    panel=posemath::FacingPose(at,head);
    return true;
}
}
