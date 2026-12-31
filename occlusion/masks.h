#pragma once
#include "depth.h"
#include "rectify.h"
#include "census.h"
#include <cassert>

namespace masks {

using Pair=std::array<std::vector<unsigned char>,2>;
using Mask=std::array<Image,2>;
constexpr double foot=.3048;
const depth::Panel panel{{0,0,-4*foot},{1,0,0},{0,1,0},{0,0,1},1.6,.9};

// Both cameras and the eyes share a stationary head frame in this probe.
// Return a new empty mask for any unavailable pair, never the preceding mask.
inline Mask project(const depth::Rectifier& r,V3 origin,const Pair& input,double age,double skew,const std::array<V3,2>& eyes,bool advanced){

    Mask out{};
    if(r.w!=W || r.h!=H) return out;
    if(!(age>=0 && age<=50 && std::abs(skew)<=3)) return out;
    Pair rect;
    for(int e=0;e<2;e++)
        if(!r.apply(e,input[e],rect[e])) return out;
    Image a,b;
    std::copy(rect[0].begin(),rect[0].end(),a.begin());
    std::copy(rect[1].begin(),rect[1].end(),b.begin());
    auto disparity=advanced ? census::disparity(a,b) : reciprocal(a,b);
    int radius=advanced ? 4 : 2;
    for(int y=radius;y<H-radius;y++) for(int x=radius;x<W-radius;x++){
        int d=disparity[y*W+x];
        if(!d || x-d<radius) continue;
        bool valid=true;
        for(int j=-radius;j<=radius;j++) for(int k=-radius;k<=radius;k++){
            int i=(y+j)*W+x+k;
            if(r.map[0][i].index<0 || r.map[1][i-d].index<0) valid=false;
        }
        if(!valid) continue;
        V3 surface=origin+r.direction(x,y)*(r.focal*r.baseline/d);
        for(int e=0;e<2;e++){
            auto uv=panel.cylinder(eyes[e],surface,4*foot);
            if(uv){
                int u=std::min(W-1,int((*uv)[0]*W)),v=std::min(H-1,int((*uv)[1]*H));
                out[e][v*W+u]=1;
            }
        }
    }
    return out;
}

}
