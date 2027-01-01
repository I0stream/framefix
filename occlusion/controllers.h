#pragma once
#include "handcut.h"
#include <algorithm>
#include <cmath>
#include <fstream>
#include <sstream>
#include <string>

namespace framefix {
using Point = std::array<float,3>;
using Shape = std::array<std::vector<Point>,3>;

// Reduce the local SteamVR model once. Keep the trigger, body and grip separate
// so a single convex outline cannot bridge the empty space below the trigger.
inline Shape modelParts(bool right) {
    std::string name = right ? "frame_controller_right" : "frame_controller_left";
    std::ifstream file("/opt/steamvr/drivers/frame_controller/resources/rendermodels/"+name+"/"+name+".obj");
    Shape parts;
    std::string line;
    while (std::getline(file,line)) {
        if (line.compare(0,2,"v ")) continue;
        std::istringstream in(line.substr(2));
        Point p;
        for (float &x:p) if (!(in>>x) || !std::isfinite(x) || std::abs(x)>.25f) return {};
        if (p[1]<-.020f) parts[0].push_back(p);
        if (p[1]>-.028f && p[2]<.085f) parts[1].push_back(p);
        if (p[2]>.070f) parts[2].push_back(p);
    }
    return parts;
}

inline Shape load(bool right) {
    Shape parts=modelParts(right), result;
    for (int i=0;i<3;i++) {
        auto &src=parts[i], &dst=result[i];
        if (src.size()<4) return {};
        // Add the most underrepresented extreme first. Bound per-frame
        // projection cost even for a detailed model.
        constexpr int samples=384;
        std::array<Point,samples> directions, extremes;
        std::array<float,samples> target, current;
        current.fill(-1);
        auto dot=[](Point a,Point b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];};
        for(int j=0;j<samples;j++){
            float z=(2*j+1.f)/samples-1, r=std::sqrt(1-z*z), angle=j*2.39996323f;
            Point d=directions[j]={r*std::cos(angle),r*std::sin(angle),z};
            target[j]=-1;
            for(auto &p:src){
                float v=dot(d,p);
                if(v>target[j]) { target[j]=v; extremes[j]=p; }
            }
        }
        while(dst.size()<26){
            int best=-1;
            float gap=.00065f;
            for(int j=0;j<samples;j++){
                float error=target[j]-current[j];
                if(error>gap){ best=j; gap=error; }
            }
            if(best<0) break;
            dst.push_back(extremes[best]);
            for(int j=0;j<samples;j++)
                current[j]=std::max(current[j],dot(directions[j],dst.back()));
        }
        if (dst.size()<4) return {};
    }
    return result;
}

inline const Shape &controllerShape(bool right) {
    static const Shape shapes[]={load(false),load(true)};
    return shapes[right];
}

inline bool append(handcut::Matte &m, const vr::TrackedDevicePose_t &pose, const std::string &model) {
    if (!pose.bDeviceIsConnected || !pose.bPoseIsValid || pose.eTrackingResult!=vr::TrackingResult_Running_OK)
        return false;
    bool right=model=="frame_controller_right" || model=="{frame_controller}frame_controller_right";
    if (!right && model!="frame_controller_left" && model!="{frame_controller}frame_controller_left") return false;
    const auto &t=pose.mDeviceToAbsoluteTracking.m;
    for (auto &row:t) for (float v:row) if (!std::isfinite(v)) return false;
    const Shape &shape=controllerShape(right);
    if (shape[0].empty()) return false;
    for (const auto &part:shape) {
        handcut::Hull hull;
        hull.v.reserve(part.size());
        for (auto &p:part) {
            Point q;
            for (int i=0;i<3;i++) q[i]=t[i][3]+t[i][0]*p[0]+t[i][1]*p[1]+t[i][2]*p[2];
            hull.v.push_back(q);
        }
        m.hulls.push_back(std::move(hull));
        m.hullMargin.push_back(.001f);
    }
    return true;
}
}
