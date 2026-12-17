#include "match.h"
constexpr double focalBaseline=24*.3048; // pixels * metres
std::array<Image,2> masks(const Image &left,const Image &right,double panel){
    std::array<Image,2> out{};
    for(int y=2;y<H-2;y++) for(int x=2;x<W-2;x++){
        int d=match(left,right,x,y,-1);
        if(d && focalBaseline/d+.02<panel && match(right,left,x-d,y,1)==d){
            out[0][y*W+x]=out[1][y*W+x-d]=1;
        }
    }
    return out;
}
int main(){
    std::mt19937 rng(42);
    Image near{},far{};
    for(auto p:{&near,&far}) for(auto &v:*p) v=rng()%220;
    std::array<Image,2> truth{},views{};
    // A textured ellipse at one foot against a wall at six feet.
    for(int eye=0;eye<2;eye++) for(int y=0;y<H;y++) for(int x=0;x<W;x++){
        int i=y*W+x,dx=x+eye*24-92,dy=y-56;
        bool front=dx*dx*4+dy*dy<=36*36;
        truth[eye][i]=front;
        views[eye][i]=(front?near[i+eye*24]:far[y*W+(x+eye*4)%W])+rng()%6;
    }
    auto fast=reciprocal(views[0],views[1]);
    for(int y=2;y<H-2;y++) for(int x=2;x<W-2;x++){
        int d=match(views[0],views[1],x,y,-1);
        if(d && match(views[1],views[0],x-d,y,1)!=d) d=0;
        if(fast[y*W+x]!=d) return 3;
    }
    Image blank{};
    if(reciprocal(blank,blank)!=blank) return 4;
    if(masks(blank,blank,1.2192)!=std::array<Image,2>{}) return 1;
    std::array<double,40> times;
    for(auto &ms:times){
        auto t=std::chrono::steady_clock::now();
        auto result=masks(views[0],views[1],1.2192);
        ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-t).count();
        for(int e=0;e<2;e++){
            int hits=0,total=0,wrong=0;
            for(int i=0;i<W*H;i++){
                total+=truth[e][i];
                if(result[e][i]) truth[e][i]?++hits:++wrong;
            }
            if(&ms==times.data()) std::printf("Eye %d foreground %d/%d false holes %d\n",e,hits,total,wrong);
            if(hits<total*.8 || wrong) return 2;
        }
    }
    std::sort(times.begin(),times.end());
    std::printf("160x96 stereo mask median %.3f ms p95 %.3f ms\n",times[20],times[37]);
}
