#pragma once
#include <cmath>
#include <algorithm>
#include <string>

namespace edge {
struct Point { double x=0,y=0; };
inline bool panel(const std::string &key) {
    for (auto prefix : {"frametop.screen.","frametop.float.","frametop.remote."}) {
        if (key.rfind(prefix,0)) continue;
        auto n=std::string(prefix).size();
        return key.size()>n && key.find_first_not_of("0123456789",n)==std::string::npos;
    }
    return false;
}

// Angular coordinates relative to the outgoing mouse ray. Prefer the same
// row/column, then a diagonal towards the centre for staggered layouts.
struct Search {
    Point motion, target{};
    double best=1e9;
    std::string key;
    template<class Hit>
    void consider(const std::string &name, Point centre, Hit hit) {
        bool horizontal=std::abs(motion.x)>=std::abs(motion.y);
        auto forward=[&](Point p){return horizontal?p.x:p.y;};
        auto across=[&](Point p){return horizontal?p.y:p.x;};
        double sign=forward(motion)>0?1:-1;
        if (sign*forward(centre)<=0 || !std::isfinite(centre.x+centre.y)) return;
        Point end=horizontal?Point{centre.x,0}:Point{0,centre.y};
        if (!hit(end)) {
            if (!hit(centre)) return;
            // Find the closest row or column actually covered by this panel.
            double lo=0,hi=1;
            for (int i=0;i<7;i++) {
                double mid=(lo+hi)/2;
                Point p=horizontal?Point{centre.x,centre.y*mid}:Point{centre.x*mid,centre.y};
                if (hit(p)) hi=mid; else lo=mid;
            }
            if(horizontal) end.y=centre.y*hi; else end.x=centre.x*hi;
        }
        double lo=0,hi=1;
        auto along=[&](double f){return Point{end.x*f,end.y*f};};
        for(int i=0;i<10;i++){
            double mid=(lo+hi)/2;
            if(hit(along(mid))) hi=mid; else lo=mid;
        }
        Point p=along(hi);
        double cost=std::hypot(forward(p),across(p));
        if(cost>48 || cost>=best || std::abs(across(p))>std::abs(forward(p))) return;
        auto inset=along(std::min(1.,hi+.45/std::max(.01,std::hypot(end.x,end.y))));
        if(hit(inset)) best=cost,target=inset,key=name;
    }
};
}
