#include "matte_helpers.h"
#include "controllers.h"
#include <chrono>
#include <cassert>

// Measure inward error of the reduced convex parts before edge feathering.
// Use independent directions, including oblique views of both grips.
static double outlineError(bool right){
    auto full=framefix::modelParts(right), reduced=framefix::load(right);
    double worst=0;
    for(int i=0;i<1024;i++){
        double z=(i+.5)/512.-1, r=std::sqrt(1-z*z), angle=i*2.39996323;
        double x=r*std::cos(angle),y=r*std::sin(angle);
        auto extent=[&](const auto &points){
            assert(!points.empty());
            double best=-1;
            for(auto &p:points) best=std::max(best,x*p[0]+y*p[1]+z*p[2]);
            return best;
        };
        for(int k=0;k<3;k++)
            worst=std::max(worst,extent(full[k])-extent(reduced[k]));
    }
    return worst;
}

int main(int argc,char **argv){
    if (argc==2 && std::string(argv[1])=="live") {
        vr::EVRInitError err{};
        auto sys=vr::VR_Init(&err,vr::VRApplication_Background);
        if (!sys) return 2;
        vr::TrackedDevicePose_t poses[vr::k_unMaxTrackedDeviceCount]{};
        sys->GetDeviceToAbsoluteTrackingPose(vr::TrackingUniverseStanding,0,poses,vr::k_unMaxTrackedDeviceCount);
        handcut::Matte live;
        for (auto role:{vr::TrackedControllerRole_LeftHand,vr::TrackedControllerRole_RightHand}) {
            auto dev=sys->GetTrackedDeviceIndexForControllerRole(role);
            if (dev>=vr::k_unMaxTrackedDeviceCount) continue;
            char model[256]{};
            sys->GetStringTrackedDeviceProperty(dev,vr::Prop_RenderModelName_String,model,sizeof model);
            printf("Role %d model %.255s valid %d mask %d\n",int(role),model,poses[dev].bPoseIsValid,
                   framefix::append(live,poses[dev],model));
        }
        vr::VR_Shutdown();
        return live.hulls.empty();
    }
    auto startLoad=std::chrono::steady_clock::now();
    for(bool right:{false,true}) assert(!framefix::load(right)[0].empty());
    printf("Model preparation %.2f ms\n",std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-startLoad).count());
    double worst=std::max(outlineError(false),outlineError(true));
    printf("Maximum sampled controller part shortfall %.2f mm\n",1000*worst);
    assert(worst<.003);
    handcut::Panel panel{Identity(),1.6,.9,0,1920,1080};
    panel.pose.m[2][3]=-1.2f;
    double eyes[2][3]={{-.032,0,0},{.032,0,0}};
    handcut::Spots spots[2];
    handcut::Matte m;
    vr::TrackedDevicePose_t p{};
    p.mDeviceToAbsoluteTracking=Identity();
    p.eTrackingResult=vr::TrackingResult_Running_OK;
    const char *left="frame_controller_left", *right="{frame_controller}frame_controller_right";
    assert(!framefix::append(m,p,left));
    p.bDeviceIsConnected=p.bPoseIsValid=true;
    assert(!framefix::append(m,p,"virtual_pointer"));
    auto &t=p.mDeviceToAbsoluteTracking.m;
    t[2][3]=-1.6;
    assert(framefix::append(m,p,left));
    assert(!handcut::Project(panel,m,eyes,spots));
    t[2][3]=-.55;
    std::vector<double> elapsed;
    for (int i=0;i<2000;i++){
        panel.curve=i%2 ? 1.2 : 0;
        auto start=std::chrono::steady_clock::now();
        m.clear();
        t[0][3]=-.12;
        assert(framefix::append(m,p,left));
        t[0][3]=.12;
        assert(framefix::append(m,p,right));
        assert(handcut::Project(panel,m,eyes,spots));
        elapsed.push_back(std::chrono::duration<double,std::micro>(std::chrono::steady_clock::now()-start).count());
        for (auto &eye:spots) {
            assert(eye.hulls.size()==6);
            assert(eye.hulls[0].box[2]<960 && eye.hulls[3].box[0]>960);
        }
        assert(spots[0].hulls[0].box[0]>spots[1].hulls[0].box[0]);
    }
    printf("Two controllers stereo projection median %.2f us p95 %.2f us\n",Pct(elapsed,.5),Pct(elapsed,.95));
}
