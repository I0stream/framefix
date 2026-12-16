#pragma once
#include "calib.h"
#include <optional>

// A matched pair of image coordinates, in Frametop calibration pixel units.
// A failed or stale observation makes no hole in the panel.
namespace depth {
struct Stereo {
    Camera left, right;
    std::optional<V3> point(V2 a, V2 b, double ageMs, double skewMs) const {
        if (!(ageMs >= 0 && ageMs <= 50 && std::abs(skewMs) <= 3)) return {};
        auto inside=[](const Camera &c, V2 p){
            return p[0]>=0 && p[0]<c.width && p[1]>=0 && p[1]<c.height;
        };
        if (!inside(left,a) || !inside(right,b)) return {};
        V3 origins[]={left.origin,right.origin}, rays[]={left.ray(a),right.ray(b)};
        if (!(std::abs(dot(rays[0],rays[1])) < .99999)) return {};
        double weights[]={1,1}, rms=0;
        auto p=triangulate(origins,rays,weights,2,&rms);
        if (!(rms < .004)) return {};
        for (int i=0; i<2; ++i) if (!(dot(p-origins[i],rays[i])>.05)) return {};
        return p;
    }
};

// All inputs in the same coordinate frame, in metres. A panel's normal faces
// the viewer. Each eye gets its own intersection with the flat panel.
struct Panel {
    V3 center, right, up, normal;
    double width,height;
    std::optional<V2> cut(V3 eye,V3 surface,double margin=.02) const {
        double z=dot(eye-surface,normal);
        double distance=dot(eye-center,normal);
        if (!(z>.01 && distance>z+margin)) return {};
        V3 hit=eye+(surface-eye)*(distance/z)-center;
        V2 uv={.5+dot(hit,right)/width,.5-dot(hit,up)/height};
        for(double v:uv) if(!(v>=0 && v<=1)) return {};
        return uv;
    }
};
}
