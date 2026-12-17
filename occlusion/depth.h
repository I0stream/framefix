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
    // Concave cylindrical panel, width measured along its arc. Only accept
    // the front-facing exit of the cylinder, beyond the foreground sample.
    std::optional<V2> cylinder(V3 eye,V3 surface,double radius,double margin=.02) const {
        if(!(radius>0 && width>0 && height>0 && width<=2*M_PI*radius && margin>=0)) return {};
        V3 origin=eye-center-normal*radius, ray=surface-eye;
        double x=dot(origin,right),z=dot(origin,normal);
        double dx=dot(ray,right),dz=dot(ray,normal);
        double a=dx*dx+dz*dz,b=x*dx+z*dz,c=x*x+z*z-radius*radius;
        double disc=b*b-a*c;
        if(!(a>1e-8 && disc>0)) return {};
        double t=(std::sqrt(disc)-b)/a;
        if(!(t>1 && (t-1)*norm(ray)>margin)) return {};
        double angle=std::atan2(x+t*dx,-(z+t*dz));
        V2 uv={.5+radius*angle/width,.5-dot(origin+ray*t,up)/height};
        for(double v:uv) if(!(v>=0 && v<=1)) return {};
        return uv;
    }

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
