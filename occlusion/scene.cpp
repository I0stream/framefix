#include "scene.h"
#include "match.h"
#include <cassert>
// Synthetic five-foot Framefix row. Panel widths and gap are arc lengths.
// A point on the centre line projects across the gap in opposite directions
// for the two eyes. A shared mask would incorrectly reveal both panels.
static void testRow() {
    constexpr double foot=.3048, radius=5*foot, angle=.84/radius;
    const double s=std::sin(angle), c=std::cos(angle);
    auto panel=[&](int side){
        return depth::Window{{{side*s*radius,0,-c*radius},{c,0,side*s},{0,1,0},
                               {-side*s,0,c},1.6,.9},radius,W,H,{}};
    };
    auto left=panel(-1), right=panel(1);
    std::array<V3,2> eyes{{{-.032,0,0},{.032,0,0}}};
    depth::Scene scene;
    depth::Capture camera{{},{1,0,0},{0,-1,0},{0,0,-1},100,100,0,0};
    auto project=[&](double age){
        scene.project(eyes,left,age);
        scene.project(eyes,right,age);
    };
    auto hits=[](const auto &mask){return std::count(mask.begin(),mask.end(),1);};
    auto empty=[&](){
        for(int e=0;e<2;e++) assert(!hits(left.mask[e]) && !hits(right.mask[e]));
    };
    for(double feet:{1.,2.,5.,10.}){
        float distance=feet*foot;
        scene.update(camera,&distance,1,1);
        project(10);
        if(feet<5){
            assert(hits(right.mask[0])==1 && !hits(left.mask[0]));
            assert(hits(left.mask[1])==1 && !hits(right.mask[1]));
        } else empty();
        // Place the sample directly over the right panel, away from the gap.
        camera.forward={s,0,-c};
        camera.right={c,0,s};
        scene.update(camera,&distance,1,1);
        project(10);
        for(int e=0;e<2;e++){
            assert(!hits(left.mask[e]));
            assert(hits(right.mask[e])==(feet<5));
        }
        camera.forward={0,0,-1};
        camera.right={1,0,0};
        project(51);
        empty();
    }

    // Dense moving foreground crossing the gap, against a distant wall.
    camera={ {},{1,0,0},{0,-1,0},{0,0,-1},60,60,79.5,47.5 };
    std::array<float,W*H> z;
    std::array<double,100> times;
    using Clock=std::chrono::steady_clock;
    for(int i=0;i<100;i++){
        z.fill(10*foot);
        for(int y=32;y<80;y++)
            std::fill_n(z.begin()+y*W+16+i,30,2*foot);
        auto start=Clock::now();
        scene.update(camera,z.data(),W,H);
        project(10);
        times[i]=std::chrono::duration<double,std::micro>(Clock::now()-start).count();
        for(int e=0;e<2;e++){
            if(i==0) assert(hits(left.mask[e]) && !hits(right.mask[e]));
            if(i==49) assert(hits(left.mask[e]) && hits(right.mask[e]));
            if(i==99) assert(!hits(left.mask[e]) && hits(right.mask[e]));
        }
    }
    scene.update(camera,nullptr,W,H);
    project(0);
    empty();
    std::sort(times.begin(),times.end());
    printf("Synthetic five-foot row update + stereo masks median/p95 %.1f/%.1f us\n",times[49],times[94]);
}

int main(){
    testRow();
    depth::Capture c{{},{1,0,0},{0,-1,0},{0,0,-1},120,120,79.5,47.5};
    std::array<V3,2> eyes{{{-.032,0,0},{.032,0,0}}};
    depth::Window far{{{0,0,-1.2},{1,0,0},{0,1,0},{0,0,1},1.6,.96},1.2,W,H,{}};
    auto near=far;
    near.panel.center[2]=-.7;
    near.radius=0;
    near.panel.width=1;
    near.panel.height=.6;
    std::array<float,W*H> z;
    z.fill(3);
    // Two closer patches above the centre and two more distant patches below.
    for(int y=0;y<H;y++) for(int x=0;x<W;x++)
        if(std::abs(std::abs(x-80)-32)<10 && std::abs(std::abs(y-48)-20)<9)
            z[y*W+x]=y<48?.4f:.9f;
    depth::Scene scene;
    auto count=[](const auto &mask){return std::count(mask.begin(),mask.end(),1);};
    std::vector<double> update,project;
    using Clock=std::chrono::steady_clock;
    for(int i=0;i<50;i++){
        auto t=Clock::now();
        scene.update(c,z.data(),W,H);
        auto mid=Clock::now();
        scene.project(eyes,near,10);
        scene.project(eyes,far,10);
        auto end=Clock::now();
        update.push_back(std::chrono::duration<double,std::micro>(mid-t).count());
        project.push_back(std::chrono::duration<double,std::micro>(end-mid).count());
        for(int e=0;e<2;e++){
            for(int y:{28,68}) for(int x:{48,112}){
                assert(far.mask[e][y*W+x]);
                assert(near.mask[e][y*W+x]==(y<48));
            }
            assert(!far.mask[e][48*W+80]);
        }
    }
    assert(far.mask[0]!=far.mask[1]);
    auto original=far.mask[0];
    eyes[0][0]+=.05;
    scene.project(eyes,far,20);
    assert(far.mask[0]!=original);
    scene.project(eyes,far,51);
    for(auto &m:far.mask) assert(!count(m));
    z.fill(3);
    z[12]=NAN; z[13]=INFINITY; z[14]=-1;
    scene.update(c,z.data(),W,H);
    scene.project(eyes,far,1);
    for(auto &m:far.mask) assert(!count(m));
    for(auto v:{&update,&project}) std::sort(v->begin(),v->end());
    printf("Scene update median/p95 %.1f/%.1f us, two screens stereo %.1f/%.1f us\n",
           update[24],update[47],project[24],project[47]);

    // Same disparity with identical texture at different contrast levels.
    std::mt19937 rng(9);
    for(int levels:{8,128}){
        Image l{},r{};
        for(auto &p:l) p=64+rng()%levels;
        for(int y=0;y<H;y++) for(int x=0;x<W-8;x++) r[y*W+x]=l[y*W+x+8];
        auto d=reciprocal(l,r);
        int matches=std::count(d.begin(),d.end(),8);
        printf("Contrast levels %d, correct disparities %d\n",levels,matches);
        assert(levels==8 ? matches<10 : matches>12000);
    }
}
