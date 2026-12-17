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
inline Shape load(bool right) {
    std::string name = right ? "frame_controller_right" : "frame_controller_left";
    std::ifstream file("/opt/steamvr/drivers/frame_controller/resources/rendermodels/"+name+"/"+name+".obj");
    Shape parts, result;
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
    for (int i=0;i<3;i++) {
        auto &src=parts[i], &dst=result[i];
        if (src.size()<4) return {};
        for (int x=-1;x<=1;x++) for (int y=-1;y<=1;y++) for (int z=-1;z<=1;z++) {
            if (!x && !y && !z) continue;
            auto dot=[&](const Point &p){return x*p[0]+y*p[1]+z*p[2];};
            auto p=*std::max_element(src.begin(),src.end(),[&](auto &a,auto &b){return dot(a)<dot(b);});
            if (std::find(dst.begin(),dst.end(),p)==dst.end()) dst.push_back(p);
        }
        if (dst.size()<4) return {};
    }
    return result;
}

inline bool append(handcut::Matte &m, const vr::TrackedDevicePose_t &pose, const std::string &model) {
    if (!pose.bDeviceIsConnected || !pose.bPoseIsValid || pose.eTrackingResult!=vr::TrackingResult_Running_OK)
        return false;
    bool right=model=="frame_controller_right" || model=="{frame_controller}frame_controller_right";
    if (!right && model!="frame_controller_left" && model!="{frame_controller}frame_controller_left") return false;
    const auto &t=pose.mDeviceToAbsoluteTracking.m;
    for (auto &row:t) for (float v:row) if (!std::isfinite(v)) return false;
    static const Shape shapes[]={load(false),load(true)};
    if (shapes[right][0].empty()) return false;
    for (const auto &part:shapes[right]) {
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
