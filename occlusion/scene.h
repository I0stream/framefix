#pragma once
#include "depth.h"
#include <algorithm>
#include <vector>

namespace depth {
// Rectified camera at capture time. Axial depth in metres, rays in room space.
// A zero or nonfinite sample is unknown. Never bridge gaps between surfaces.
struct Capture {
    V3 origin,right,down,forward;
    double fx,fy,cx,cy;
};
struct Window {
    Panel panel;
    double radius; // zero for flat
    int w,h;
    std::array<std::vector<unsigned char>,2> mask;
};

// Unproject once per depth update, independently of panel count and eye poses.
struct Scene {
    std::vector<V3> points;
    void update(const Capture &c,const float *z,int w,int h) {
        points.clear();
        if(!z || !(c.fx>0 && c.fy>0)) return;
        for(int y=0;y<h;y++){
            V3 row=c.forward+c.down*((y-c.cy)/c.fy);
            for(int x=0;x<w;x++){
                double d=z[size_t(y)*w+x];
                if(!(d>.05 && std::isfinite(d))) continue;
                points.push_back(c.origin+(row+c.right*((x-c.cx)/c.fx))*d);
            }
        }
    }
    // Current eyes and panel transforms may change between camera updates.
    void project(const std::array<V3,2> &eyes,Window &window,double ageMs) const {
        const auto &p=window.panel;
        int w=window.w,h=window.h;
        for(auto &m:window.mask) m.assign(w>0 && h>0?size_t(w)*h:0,0);
        if(!(ageMs>=0 && ageMs<=50 && w>0 && h>0 && p.width>0 && p.height>0 && window.radius>=0)) return;
        for(auto q:points){
            if(dot(q-p.center,p.normal)<=0) continue;
            for(int e=0;e<2;e++){
                auto uv=window.radius ? p.cylinder(eyes[e],q,window.radius) : p.cut(eyes[e],q);
                if(!uv) continue;
                int x=std::min(w-1,int((*uv)[0]*w)),y=std::min(h-1,int((*uv)[1]*h));
                window.mask[e][size_t(y)*w+x]=1;
            }
        }
    }
};
}
