#pragma once
#include <chrono>
#include <string>

namespace framefix {
// The relay emits a signed push followed by neutral, coalescing adjacent
// notches. Extend short pushes only while hovering Steam's native main page.
struct Wheel {
    using Time=std::chrono::steady_clock::time_point;
    Time until{};
    bool pending=false;
    bool defer(const std::string& msg,bool steam,Time now){
        if(msg=="scroll 0 0"){
            pending=steam && now<until;
            if(!pending) until={};
            return pending;
        }
        if(msg.compare(0,7,"scroll ")==0){
            pending=false;
            until=steam && (msg=="scroll 0 1" || msg=="scroll 0 -1") ?
                now+std::chrono::milliseconds(180) : Time{};
        }
        return false;
    }
    bool release(bool steam,Time now){
        if(!steam) until={};
        if(!pending || now<until) return false;
        pending=false;
        until={};
        return true;
    }
};
}
