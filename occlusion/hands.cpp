// Reuse the installed Frametop benchmark's GPU test buffer and helpers.
#include "matte_helpers.h"
#include <chrono>
#include <cassert>

using Clock = std::chrono::steady_clock;
static handcut::Hand sample(float x) {
    handcut::Hand h{};
    h.hasElbow = h.stereo = h.fit = true;
    h.confidence = h.elbowConf = 1;
    h.elbow[0]=x+.05; h.elbow[1]=-.28; h.elbow[2]=-.32;
    h.p[0][0]=x; h.p[0][1]=-.055; h.p[0][2]=-.49;
    for(int digit=0;digit<5;digit++) {
        for(int j=0;j<4;j++) {
            auto &p=h.p[1+4*digit+j];
            p[0]=x+(digit-2.5f)*.02f-(digit==0?.009f*j:0);
            p[1]=(digit==0?-.03f:.026f)+.021f*j;
            p[2]=-.49f;
        }
    }
    return h;
}
int main(int argc,char**) {
    constexpr int w=1920,h=1080;
    handcut::Panel panel{Identity(),1.6,.9,0,w,h};
    panel.pose.m[2][3]=-1.2192f;
    double eyes[2][3]={{-.032,0,0},{.032,0,0}}, head[3]={};
    handcut::MatteParams params;
    params.shape=handcut::MatteShape::Mesh;
    handcut::Matte matte;
    handcut::Spots spots[2];
    auto project=[&](float x){
        handcut::BuildMatte({sample(x)}, {}, head,params,matte);
        assert(matte.hulls.size()==3 && matte.caps.size()==15);
        assert(handcut::Project(panel,matte,eyes,spots));
        for(auto &eye:spots) assert(eye.hulls.size()==3 && eye.caps.size()==15);
        assert(spots[0].caps.front().ax>spots[1].caps.front().ax);
    };
    std::vector<double> cpu;
    for(int i=0;i<1000;i++){
        auto start=Clock::now();
        project(.08f*std::sin(i*.055f));
        cpu.push_back(std::chrono::duration<double,std::micro>(Clock::now()-start).count());
    }
    std::printf("Synthetic hand + forearm, two-eye projection us: median %.2f p95 %.2f\n",Pct(cpu,.5),Pct(cpu,.95));
    matte.clear();
    assert(!handcut::Project(panel,matte,eyes,spots) && spots[0].empty() && spots[1].empty());
    if(argc==1) return 0;
    handcut::Renderer renderer;
    if(!renderer.Init({},nullptr)) return 1;
    int fd=open("/dev/dri/renderD128",O_RDWR|O_CLOEXEC);
    ft_dmabuf buffer{};
    if(fd<0 || !Pattern(fd,w,h,&buffer)) return 2;
    for(bool video:{false,true}) {
        std::vector<double> elapsed;
        for(int i=0;i<110;i++){
            project(.08f*std::sin(i*.055f));
            auto start=Clock::now();
            auto output=renderer.Composite(0,&buffer,video?i+2:1,buffer,spots);
            renderer.Finish();
            if(i>=10) {
                if(!output) return 3;
                elapsed.push_back(std::chrono::duration<double,std::milli>(Clock::now()-start).count());
            }
            usleep(8000);
        }
        auto stats=renderer.TakeStats();
        std::printf("%s 1080p stereo composite + GPU wait ms: median %.3f p95 %.3f (%d draws, %d partial)\n",
            video?"changing":"static",Pct(elapsed,.5),Pct(elapsed,.95),stats.draws,stats.partial);
        if(stats.draws<95) return 4;
    }
    close(fd);
}
