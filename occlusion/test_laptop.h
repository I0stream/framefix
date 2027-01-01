#pragma once
#include "laptop.h"
#include <cassert>
#include <chrono>
#include <algorithm>
#include <cstdio>

inline framefix::Laptop exampleLaptop(){
    return {{-.16f,-.10f,-.72f},{.16f,-.10f,-.72f},
            {-.16f,.10f,-.76f},{-.16f,-.10f,-.50f}};
}

inline void testLaptop(){
    auto laptop=exampleLaptop();
    handcut::Matte matte;
    assert(!laptop.append(matte,false));
    auto bad=laptop;
    bad.frontLeft=bad.topLeft;
    assert(!bad.append(matte,true));
    bad=laptop;
    bad.left[1]=NAN;
    assert(!bad.append(matte,true) && matte.hulls.empty());
    assert(laptop.append(matte,true));
    double eyes[2][3]={{-.032,0,0},{.032,0,0}};
    handcut::Panel panel{{},1.6,.9,0,1280,720};
    for(int i=0;i<3;i++) panel.pose.m[i][i]=1;
    handcut::Spots spots[2];
    for(double curve:{0.,1.2}){
        panel.curve=curve;
        panel.pose.m[2][3]=-1.2f;
        assert(handcut::Project(panel,matte,eyes,spots));
        for(auto &eye:spots) assert(eye.hulls.size()==2);
        assert(spots[0].hulls[0].box[0]>spots[1].hulls[0].box[0]);
        panel.pose.m[2][3]=-.4f;
        assert(!handcut::Project(panel,matte,eyes,spots));
        for(auto &eye:spots) assert(eye.empty());
    }
    // A tracked limb and a stationary object must coexist on the same panel.
    matte.caps.push_back({{.30f,0,-.70f},{.30f,.15f,-.70f},.04f,.05f});
    panel.pose.m[2][3]=-1.2f;
    std::array<double,500> times{};
    using Clock=std::chrono::steady_clock;
    for(int i=0;i<500;i++){
        eyes[0][0]=-.032+.04*std::sin(.02*i);
        eyes[1][0]=eyes[0][0]+.064;
        auto start=Clock::now();
        assert(handcut::Project(panel,matte,eyes,spots));
        times[i]=std::chrono::duration<double,std::micro>(Clock::now()-start).count();
        for(auto &eye:spots) assert(eye.hulls.size()==2 && eye.caps.size()==1);
    }
    std::sort(times.begin(),times.end());
    printf("Synthetic laptop + limb stereo projection median/p95 %.2f/%.2f us\n",times[249],times[474]);
}
