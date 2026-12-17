#pragma once
#include "calib.h"
#include <vector>
#include <stdexcept>

namespace depth {
inline V3 cross3(V3 a,V3 b) {
    return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};
}

// Virtual parallel cameras. Horizontal disparity = focal * baseline / axial depth.
struct Rectifier {
    struct Sample { int index; float x,y; };
    int w,h;
    double focal,baseline;
    V3 right,down,forward;
    std::array<std::vector<Sample>,2> map;
    std::array<int,2> stride,rows;
    Rectifier(const Camera &a,const Camera &b,int width,int height,double f):
        w(width),h(height),focal(f),baseline(norm(b.origin-a.origin)) {
        right=unit(b.origin-a.origin);
        down=unit(cross3({0,0,-1},right));
        forward=cross3(right,down);
        if(!(right[0]>.8 && baseline>.01 && baseline<.15 && f>0 && w>0 && h>0))
            throw std::invalid_argument("Invalid stereo geometry or eye order");
        for(int e=0;e<2;e++){
            const Camera &c=e?b:a;
            stride[e]=c.width;
            rows[e]=c.height;
            for(int y=0;y<h;y++) for(int x=0;x<w;x++){
                double z;
                V2 p=c.project(c.origin+direction(x,y),&z);
                Sample s{-1,0,0};
                if(z>0 && p[0]>=0 && p[1]>=0 && p[0]<c.width-1 && p[1]<c.height-1){
                    int u=int(p[0]),v=int(p[1]);
                    s={v*c.width+u,float(p[0]-u),float(p[1]-v)};
                }
                map[e].push_back(s);
            }
        }
    }
    V3 direction(double x,double y) const {
        return forward+right*((x-(w-1)*.5)/focal)+down*((y-(h-1)*.5)/focal);
    }
    bool apply(int e,const std::vector<unsigned char>& src,std::vector<unsigned char>& dst) const {
        dst.assign(w*h,0);
        if(e<0 || e>1 || src.size()!=size_t(stride[e])*rows[e]) return false;
        for(size_t i=0;i<map[e].size();i++){
            auto s=map[e][i];
            if(s.index<0) continue;
            auto row=[&](int j){return src[j]+s.x*(int(src[j+1])-src[j]);};
            dst[i]=static_cast<unsigned char>(.5f+(1-s.y)*row(s.index)+s.y*row(s.index+stride[e]));
        }
        return true;
    }
};
}
