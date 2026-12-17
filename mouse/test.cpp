#include "edge.h"
#include "wheel.h"
#include <cassert>
using edge::Point;
int main(){
    using namespace std::chrono_literals;
    framefix::Wheel wheel;
    auto t=std::chrono::steady_clock::now();
    for(bool steam:{false,true}){
        assert(!wheel.defer("scroll 0 1",steam,t));
        assert(wheel.defer("scroll 0 0",steam,t+50ms)==steam);
        assert(!wheel.release(steam,t+90ms));
        assert(!wheel.release(steam,t+115ms));
        assert(wheel.release(steam,t+180ms)==steam);
        assert(!wheel.release(steam,t+190ms));
    }
    assert(!wheel.defer("scroll 0 -1",true,t));
    assert(wheel.defer("scroll 0 0",true,t+50ms));
    assert(wheel.release(false,t+51ms));
    assert(!wheel.defer("scroll 0 1",true,t));
    assert(wheel.defer("scroll 0 0",true,t+50ms));
    assert(!wheel.defer("scroll 0 -1",true,t+60ms));
    assert(!wheel.release(true,t+190ms));
    assert(!wheel.defer("scroll 0 0",true,t+250ms));
    assert(!wheel.defer("scroll 1 0",true,t));
    assert(!wheel.defer("scroll 0 0",true,t+50ms));
    assert(edge::panel("frametop.screen.1") && edge::panel("frametop.remote.2"));
    assert(edge::panel("frametop.float.12") && !edge::panel("frametop.float.2.sub.3"));
    assert(!edge::panel("frametop.controls.0.bar") && !edge::panel("frametop.screen.1.resize"));
    for(Point dir:{Point{1,0},Point{-1,0},Point{0,1},Point{0,-1}}){
        edge::Search s{dir};
        auto add=[&](const char *name,double along,double offset,double radius){
            Point c{dir.x*along+dir.y*offset,dir.y*along+dir.x*offset};
            s.consider(name,c,[&](Point p){
                return std::abs(p.x-c.x)<=radius && std::abs(p.y-c.y)<=radius;
            });
        };
        add("behind",-8,0,3);
        add("side",6,24,4);
        add("distant",70,0,10);
        assert(s.key.empty());
        add("offset",15,7,5);
        assert(s.key=="offset");
        add("closer centre",12,0,3);
        add("closer edge",18,3,12);
        assert(s.key=="closer edge");
        assert(std::abs(s.target.x-dir.x*6.45)<.03 && std::abs(s.target.y-dir.y*6.45)<.03);
    }
}
