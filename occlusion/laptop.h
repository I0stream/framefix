#pragma once
#include "handcut.h"
#include <cmath>

namespace framefix {
using Corner = std::array<float,3>;

// Standing-space metres. Two rectangles sharing a hinge. Supply fresh
// registration on each frame and discard it after a tracking reset or move.
struct Laptop {
    Corner left, right, topLeft, frontLeft;
    bool append(handcut::Matte &out, bool registered) const {
        if (!registered) return false;
        Corner width{}, lid{}, base{}, topRight{}, frontRight{};
        for (int i=0;i<3;i++) {
            width[i]=right[i]-left[i];
            lid[i]=topLeft[i]-left[i];
            base[i]=frontLeft[i]-left[i];
            topRight[i]=topLeft[i]+width[i];
            frontRight[i]=frontLeft[i]+width[i];
        }
        auto dot=[](Corner a,Corner b){
            return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
        };
        auto length=[&](Corner v){ return std::sqrt(dot(v,v)); };
        float w=length(width), h=length(lid), d=length(base);
        if (!(w>=.15f && w<=.55f && h>=.08f && h<=.4f && d>=.08f && d<=.45f
              && std::abs(dot(width,lid))<=.01f*w
              && std::abs(dot(width,base))<=.01f*w
              && std::abs(dot(lid,base))<.94f*h*d)) return false;
        // A single convex hull would also erase the empty wedge between them.
        out.hulls.push_back({{left,right,topRight,topLeft}});
        out.hulls.push_back({{left,right,frontRight,frontLeft}});
        out.hullMargin.resize(out.hulls.size(),0);
        return true;
    }
};
}
