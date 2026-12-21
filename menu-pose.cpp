#include <openvr.h>
#include "dashanchor.h"
#include <chrono>
#include <cstdio>
#include <thread>

int main() {
    vr::EVRInitError err{};
    if (!vr::VR_Init(&err,vr::VRApplication_Background)) return 1;
    auto ov=vr::VROverlay();
    vr::VROverlayHandle_t bar{};
    dashanchor::Anchor anchor;
    for(int i=0;ov && i<12 && !anchor.ever;i++){
        if(i) std::this_thread::sleep_for(std::chrono::milliseconds(20));
        vr::ETrackingUniverseOrigin origin{};
        vr::HmdMatrix34_t pose{};
        bool shown=!ov->FindOverlay("valve.steam.gamepadui.bar",&bar) && ov->IsOverlayVisible(bar);
        bool read=shown && !ov->GetOverlayTransformAbsolute(bar,&origin,&pose)
                        && origin==vr::TrackingUniverseStanding;
        anchor.Feed(shown,read,pose.m);
    }
    if(anchor.ever){
        std::printf("1");
        for(auto &row:anchor.frame) for(float v:row) std::printf(" %.9g",v);
        std::puts("");
    }
    vr::VR_Shutdown();
    return !anchor.ever;
}
