// Sample only the stationary physical left controller in standing coordinates.
#include <openvr.h>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <thread>
int sample(vr::IVRSystem *system) {
    auto id=system->GetTrackedDeviceIndexForControllerRole(vr::TrackedControllerRole_LeftHand);
    if(id>=vr::k_unMaxTrackedDeviceCount || system->GetTrackedDeviceClass(id)!=vr::TrackedDeviceClass_Controller) return 2;
    std::array<double,3> mean{},first{};
    for(int n=0;n<32;n++){
        vr::TrackedDevicePose_t poses[vr::k_unMaxTrackedDeviceCount]{};
        system->GetDeviceToAbsoluteTrackingPose(vr::TrackingUniverseStanding,0,poses,vr::k_unMaxTrackedDeviceCount);
        auto &p=poses[id];
        if(!p.bDeviceIsConnected || !p.bPoseIsValid || p.eTrackingResult!=vr::TrackingResult_Running_OK ||
           id!=system->GetTrackedDeviceIndexForControllerRole(vr::TrackedControllerRole_LeftHand)) return 3;
        for(int j=0;j<3;j++){
            double x=p.mDeviceToAbsoluteTracking.m[j][3];
            if(!n) first[j]=x;
            if(!std::isfinite(x) || std::abs(x-first[j])>.008) return 4;
            mean[j]+=x/32;
        }
        std::this_thread::sleep_for(std::chrono::milliseconds(16));
    }
    printf("%.6f %.6f %.6f\n",mean[0],mean[1],mean[2]);
    return 0;
}
int main(){
    vr::EVRInitError err{};
    auto system=vr::VR_Init(&err,vr::VRApplication_Background);
    if(!system) return 1;
    int rc=sample(system);
    vr::VR_Shutdown();
    return rc;
}
