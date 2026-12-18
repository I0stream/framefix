#include "alignment.h"
#include <cassert>
#include <chrono>
#include <cstdio>

using namespace alignment;
int main(){
    std::map<std::string,Camera> rig;
    std::string error;
    if(!load_color_calibration(rig,"left","right",true,2,error)) return 1;
    Camera cams[]={rig.at("left"),rig.at("right")};
    Pixels raw[2];
    std::vector<double> times;
    for(double distance:{.3048,.6096,1.2192}){
        for(int i=0;i<2;i++){
            auto &c=cams[i];
            raw[i].resize(c.width*c.height);
            for(int y=0;y<c.height;y++) for(int x=0;x<c.width;x++){
                auto ray=c.ray({double(x),double(y)});
                if(ray[2]>=-.1) continue;
                auto q=c.origin+ray*((-distance-c.origin[2])/ray[2]);
                raw[i][y*c.width+x]=128+60*sin(43*q[0]/distance)+60*cos(37*q[1]/distance);
            }
        }
        for(double ipd:{.055,.064,.075}) for(double yaw:{-.12,0.,.12}){
            auto start=std::chrono::steady_clock::now();
            for(int sign:{-1,1}){
                Eye eye={{sign*ipd/2+.1*yaw,0,0},{cos(yaw),0,sin(yaw)},{0,-1,0},
                         {sin(yaw),0,-cos(yaw)},-.8,-.48,.01,.01};
                auto result=compare(cams,raw,false,eye,distance);
                assert(result.usable && result.correlation>.995);
                // Check absolute image location as well as inter-camera agreement.
                auto q=eye.origin+eye.ray(80,48)*(distance/-eye.ray(80,48)[2]);
                double expected=128+60*sin(43*q[0]/distance)+60*cos(37*q[1]/distance);
                assert(std::abs(result.rgb[3*(48*width+80)]-expected)<3);
                auto wrong=compare(cams,raw,false,eye,distance*1.5);
                assert(wrong.usable && wrong.correlation<.99);
            }
            times.push_back(std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count());
        }
    }
    Eye eye={{},{1,0,0},{0,-1,0},{0,0,-1},-.8,-.48,.01,.01};
    auto swapped=compare(cams,raw,true,eye,1.2192);
    assert(!swapped.usable || swapped.correlation<.99);
    std::fill(raw[0].begin(),raw[0].end(),0);
    assert(!compare(cams,raw,false,eye,1.2192).usable);
    raw[0].clear();
    assert(!compare(cams,raw,false,eye,1.2192).usable);
    std::sort(times.begin(),times.end());
    printf("Synthetic alignment, two eyes x two planes, %zu trials median %.3f ms p95 %.3f ms\n",
           times.size(),times[13],times[25]);
}
