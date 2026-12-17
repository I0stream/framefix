#include "depth.h"
#include <algorithm>
#include <cassert>
#include <chrono>
#include <cstdio>

int main(){
    constexpr double foot=.3048;
    depth::Panel panel{{0,0,-4*foot},{1,0,0},{0,1,0},{0,0,1},1.6,.9};
    double radius=4*foot;
    V3 left{-.032,0,0},right{.032,0,0};
    for(auto eye:{left,right}){
        for(int n=-8;n<=8;n++){
            double arc=n*.095, theta=arc/radius;
            V3 hit{radius*std::sin(theta),.1,-radius*std::cos(theta)};
            auto uv=panel.cylinder(eye,eye+(hit-eye)*.25,radius);
            assert(uv && std::abs((*uv)[0]-(.5+arc/panel.width))<1e-6);
            assert(std::abs((*uv)[1]-(.5-.1/panel.height))<1e-6);
            assert(!panel.cylinder(eye,eye+(hit-eye)*.995,radius));
            assert(!panel.cylinder(eye,eye+(hit-eye)*1.1,radius));
        }
        assert(!panel.cylinder(eye,{1,0,-foot},radius));
        assert(!panel.cylinder(eye,{0,1,-foot},radius));
        assert(!panel.cylinder(eye,{0,0,foot},radius));
        assert(!panel.cylinder(eye,{0,0,-foot},0));
    }
    std::vector<double> times;
    int hits=0;
    for(int n=0;n<100;n++){
        auto start=std::chrono::steady_clock::now();
        for(int y=-16;y<16;y++) for(int x=-32;x<32;x++)
            for(auto eye:{left,right})
                hits+=panel.cylinder(eye,{x*.004,y*.004,-foot},radius).has_value();
        times.push_back(std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count());
    }
    std::sort(times.begin(),times.end());
    printf("Curved 2048 points x two eyes: median %.3f ms p95 %.3f ms (%d hits)\n",times[49],times[94],hits);
    assert(hits==409600);
}
