#include "depth.h"
#include <algorithm>
#include <cassert>
#include <chrono>
#include <cstdio>
#include <limits>

int main(){
    std::map<std::string,Camera> calibration;
    std::string error;
    if(!load_color_calibration(calibration,"left","right",true,2,error)){
        std::fprintf(stderr,"No usable Arcturus factory calibration.\n");
        return 1;
    }
    depth::Stereo stereo{calibration.at("left"),calibration.at("right")};
    const double baseline=norm(stereo.left.origin-stereo.right.origin);
    if (!(baseline>.01 && baseline<.15)) return 2;
    constexpr double foot=.3048;
    const depth::Panel panel{{0,0,-4*foot},{1,0,0},{0,1,0},{0,0,1},1.6,.9};
    const V3 left={-.032,0,0},right={.032,0,0};
    // Synthetic known matches, not observations of the user's room.
    auto pixels=[&](V3 p){
        return std::pair{stereo.left.project(p,nullptr),stereo.right.project(p,nullptr)};
    };
    auto [a,b]=pixels({0,-.05,-foot});
    auto knee=stereo.point(a,b,15,0);
    if (!knee || norm(*knee-V3{0,-.05,-foot})>.001) {
        std::fprintf(stderr,"Calibration round trip failed\n");return 3;
    }
    auto l=panel.cut(left,*knee),r=panel.cut(right,*knee);
    assert(l && r && (*l)[0]>(*r)[0]);
    assert(std::abs((*l)[0]-.56)<.001 && std::abs((*r)[0]-.44)<.001);
    assert(!stereo.point(a,b,51,0) && !stereo.point(a,b,20,4));
    assert(!stereo.point({-1,0},b,10,0));
    assert(!stereo.point(a,pixels({0,.05,-foot}).second,10,0));
    for(auto eye:{left,right}){
        assert(!panel.cut(eye,{0,0,-5*foot}));
        assert(!panel.cut(eye,{0,0,-4*foot+.005}));
        assert(!panel.cut(eye,{0,0,foot}));
        assert(!panel.cut(eye,{1,0,-foot}));
    }
    std::printf("Synthetic 1 ft surface vs 4 ft panel: left u=%.3f right u=%.3f; behind/stale/invalid rejected\n",(*l)[0],(*r)[0]);
    std::vector<std::pair<V2,V2>> grid;
    for(int y=-16;y<16;++y)
        for(int x=-32;x<32;++x) grid.push_back(pixels({x*.004,y*.004,-foot}));
    std::vector<double> timings;
    size_t hits=0;
    for(int n=0;n<100;n++){
        auto t=std::chrono::steady_clock::now();
        for(auto &pair:grid) {
            auto p=stereo.point(pair.first,pair.second,10,0);
            if(p && panel.cut(left,*p) && panel.cut(right,*p)) ++hits;
        }
        timings.push_back(std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count());
    }
    std::sort(timings.begin(),timings.end());
    std::printf("2048 known pairs, triangulation + two-eye tests: median %.3f ms p95 %.3f ms (%zu/204800 valid)\n",timings[50],timings[95],hits);
    return hits==204800?0:4;
}
