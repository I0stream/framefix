#include "rectify.h"
#include <algorithm>
#include <cassert>
#include <chrono>
#include <cstdio>

int main(){
    std::map<std::string,Camera> cams;
    std::string error;
    if(!load_color_calibration(cams,"left","right",true,2,error)) return 1;
    auto &a=cams.at("left"),&b=cams.at("right");
    using Clock=std::chrono::steady_clock;
    auto start=Clock::now();
    depth::Rectifier r(a,b,160,96,110);
    printf("Stereo map setup %.3f ms\n",std::chrono::duration<double,std::milli>(Clock::now()-start).count());
    std::array<std::vector<unsigned char>,2> src,dst;
    for(int e=0;e<2;e++){
        auto &c=e?b:a;
        auto &pixels=src[e];
        assert(!r.apply(e,pixels,dst[e]));
        pixels.resize(c.width*c.height);
        // Analytic ramp in virtual image space, synthesized through fisheye rays.
        for(int y=0;y<c.height;y++) for(int x=0;x<c.width;x++){
            auto ray=c.ray({double(x),double(y)});
            double z=dot(ray,r.forward);
            if(z>.1) pixels[y*c.width+x]=std::clamp(128+110*dot(ray,r.right+r.down)/z,0.,255.);
        }
        assert(r.apply(e,pixels,dst[e]));
        int valid=0;
        for(int i=0;i<r.w*r.h;i++){
            if(r.map[e][i].index<0){assert(!dst[e][i]);continue;}
            valid++;
            assert(std::abs(int(dst[e][i])-(2+i%r.w+i/r.w))<=2);
        }
        printf("Eye %d valid %d/%d\n",e,valid,r.w*r.h);
        assert(valid>r.w*r.h*.9);
    }
    std::vector<double> times;
    for(int i=0;i<100;i++){
        start=Clock::now();
        for(int e=0;e<2;e++) if(!r.apply(e,src[e],dst[e])) return 2;
        times.push_back(std::chrono::duration<double,std::milli>(Clock::now()-start).count());
    }
    std::sort(times.begin(),times.end());
    printf("Stereo remap median %.3f ms p95 %.3f ms\n",times[49],times[94]);
}
