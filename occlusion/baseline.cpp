// Query timing and camera capability metadata only. No camera stream or overlay.
#include <openvr.h>
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <map>
#include <thread>
#include <vector>

int main() {
    vr::EVRInitError error = vr::VRInitError_None;
    auto *sys = vr::VR_Init(&error, vr::VRApplication_Background);
    if (!sys || !vr::VRCompositor()) {
        std::fprintf(stderr, "SteamVR unavailable: %s\n", vr::VR_GetVRInitErrorAsEnglishDescription(error));
        return 1;
    }
    constexpr auto hmd = vr::k_unTrackedDeviceIndex_Hmd;
    std::printf("Display %.1f Hz\n", sys->GetFloatTrackedDeviceProperty(hmd, vr::Prop_DisplayFrequency_Float));
    if (auto camera = vr::VRTrackedCamera()) {
        bool available = false;
        auto status = camera->HasCamera(hmd, &available);
        std::printf("OpenVR HasCamera: %s, available=%d\n", camera->GetCameraErrorNameFromEnum(status), available);
        if (available) for(auto type : {vr::VRTrackedCameraFrameType_Distorted, vr::VRTrackedCameraFrameType_Undistorted, vr::VRTrackedCameraFrameType_MaximumUndistorted}) {
            uint32_t w=0,h=0,b=0;
            status = camera->GetCameraFrameSize(hmd,type,&w,&h,&b);
            std::printf("Mode %d frame %ux%u (%s)\n",int(type),w,h,camera->GetCameraErrorNameFromEnum(status));
            for (unsigned i=0;i<2;++i) {
                vr::HmdVector2_t f{},c{};
                status=camera->GetCameraIntrinsics(hmd,i,type,&f,&c);
                std::printf("Camera %u intrinsics %s, positive focal lengths=%d\n",i,
                    camera->GetCameraErrorNameFromEnum(status), f.v[0]>0 && f.v[1]>0);
            }
        }
    } else std::puts("OpenVR tracked camera interface unavailable");
    std::map<unsigned,vr::Compositor_FrameTiming> unique;
    for(int i=0;i<=50;++i) {
        vr::Compositor_FrameTiming frames[32]{};
        for(auto &frame:frames) frame.m_nSize=sizeof frame;
        unsigned count=vr::VRCompositor()->GetFrameTimings(frames,32);
        for(unsigned j=0;j<count;++j) if(frames[j].m_nFrameIndex)
            unique[frames[j].m_nFrameIndex]=frames[j];
        if(i<50) std::this_thread::sleep_for(std::chrono::milliseconds(100));
    }
    vr::VR_Shutdown();
    unsigned drops=0;
    std::vector<float> gpu;
    for(auto &[id,f]:unique) {
        drops+=f.m_nNumDroppedFrames;
        if(f.m_flCompositorRenderGpuMs>0) gpu.push_back(f.m_flCompositorRenderGpuMs);
    }
    std::printf("Unique timing records %zu, reported dropped frames %u\n",unique.size(),drops);
    if(gpu.size()<60) {std::puts("Insufficient compositor GPU samples"); return 2;}
    std::sort(gpu.begin(),gpu.end());
    std::printf("Compositor GPU time (%zu positive samples) p50 %.3f ms, p95 %.3f ms\n",
        gpu.size(),gpu[gpu.size()/2],gpu[gpu.size()*95/100]);
}
