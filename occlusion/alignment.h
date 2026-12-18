#pragma once
#include "calib.h"
#include <algorithm>
#include <array>
#include <vector>

namespace alignment {
constexpr int width=160,height=96;
using Pixels=std::vector<unsigned char>;
struct Eye {
    V3 origin, right, down, forward;
    // Tangents in eye space, positive down.
    double left, top, dx, dy;
    V3 ray(int x,int y) const {
        return forward+right*(left+(x+.5)*dx)+down*(top+(y+.5)*dy);
    }
};

struct Result {
    Pixels rgb=Pixels(width*height*3);
    double correlation=0,contrast[2]{},mean[2]{};
    int count=0;
    bool usable=false;
};

// Inverse warp both cameras onto a measured frontoparallel plane. Never
// infer distance from the match being evaluated. Invalid borders stay black.
inline Result compare(const Camera *cams,const Pixels *raw,bool swap,const Eye &eye,double distance){
    Result out;
    if(!(distance>.1 && distance<10)) return out;
    for(int i=0;i<2;i++)
        if(raw[i^swap].size()!=size_t(cams[i].width)*cams[i].height) return out;
    double squares[2]{},product=0;
    for(int y=0;y<height;y++) for(int x=0;x<width;x++){
        V3 ray=eye.ray(x,y);
        if(!(ray[2]<-.01)) continue;
        auto q=eye.origin+ray*((-distance-eye.origin[2])/ray[2]);
        double v[2];
        bool valid=true;
        for(int i=0;i<2;i++){
            auto &c=cams[i];
            double z;
            auto p=c.project(q,&z);
            if(!(z>0 && p[0]>=0 && p[1]>=0 && p[0]<c.width-1 && p[1]<c.height-1)){
                valid=false;
                break;
            }
            int u=int(p[0]),row=int(p[1]);
            double a=p[0]-u,b=p[1]-row;
            auto &src=raw[i^swap];
            auto sample=[&](int j){return (1-a)*src[j]+a*src[j+1];};
            int j=row*c.width+u;
            v[i]=(1-b)*sample(j)+b*sample(j+c.width);
        }
        if(!valid) continue;
        auto rgb=&out.rgb[3*(y*width+x)];
        rgb[0]=std::lround(v[0]);
        rgb[1]=rgb[2]=std::lround(v[1]);
        // Score the central target only, excluding the distant background.
        if(x<width/4 || x>=3*width/4 || y<height/4 || y>=3*height/4) continue;
        ++out.count;
        product+=v[0]*v[1];
        for(int i=0;i<2;i++){
            out.mean[i]+=v[i];
            squares[i]+=v[i]*v[i];
        }
    }
    if(out.count<width*height/5) return out;
    for(int i=0;i<2;i++){
        out.mean[i]/=out.count;
        out.contrast[i]=std::sqrt(std::max(0.,squares[i]/out.count-out.mean[i]*out.mean[i]));
    }
    if(std::min(out.contrast[0],out.contrast[1])<4) return out;
    out.correlation=(product/out.count-out.mean[0]*out.mean[1])/(out.contrast[0]*out.contrast[1]);
    out.usable=true;
    return out;
}
}
