#include "grablimits.h"
#include <cassert>
#include <cstdio>

int main() {
    using namespace panelmenu;
    auto mouse=framefix::limits(false);
    auto trigger=framefix::limits(true);
    assert(IsTap(110,0,.003,mouse));
    assert(IsTap(180,.005,.01,trigger));
    assert(IsTap(450,0,.02,mouse));
    assert(!IsTap(90,.008,0,trigger));
    assert(!IsTap(90,0,.018,trigger));
    assert(IsTap(90,.008,.018,mouse));
    assert(HoldStep(90,.009,0,false,true,true,0,trigger)==Wait::Drop);
    assert(HoldStep(90,.009,0,false,true,true,1,trigger)==Wait::Carry);
    for(auto l:{mouse,trigger}){
        auto step=[&](int ms,double angle,int holds=1){
            return HoldStep(ms,0,angle,false,true,true,holds,l);
        };
        assert(step(l.ms-1,0)==Wait::Keep && step(l.ms,0)==Wait::Carry);
        assert(step(l.ms,0,0)==Wait::Drop);
        assert(!IsTap(l.ms,0,0,l));
        assert(HoldStep(500,0,0,false,false,true,1,l)==Wait::Drop);
        int tick=0;
        while(step(tick*1000/90,tick*.2/90)==Wait::Keep) ++tick;
        printf("Hold %ld ms, simulated 0.2 rad/s sweep at 90 Hz: %.1f ms\n",
               long(l.ms),tick*1000./90);
    }
}
