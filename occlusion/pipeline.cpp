#include "depth.h"
#include "rectify.h"
#include "match.h"
#include <cassert>

using Pair=std::array<std::vector<unsigned char>,2>;
using Mask=std::array<Image,2>;
constexpr double foot=.3048;
const depth::Panel panel{{0,0,-4*foot},{1,0,0},{0,1,0},{0,0,1},1.6,.9};

// Both cameras and the eyes share a stationary head frame in this probe.
// Return a new empty mask for any unavailable pair, never the preceding mask.
Mask project(const depth::Rectifier& r,V3 origin,const Pair& input,double age,double skew){
    assert(r.w==W && r.h==H);
    Mask out{};
    if(!(age>=0 && age<=50 && std::abs(skew)<=3)) return out;
    Pair rect;
    for(int e=0;e<2;e++)
        if(!r.apply(e,input[e],rect[e])) return out;
    Image a,b;
    std::copy(rect[0].begin(),rect[0].end(),a.begin());
    std::copy(rect[1].begin(),rect[1].end(),b.begin());
    auto disparity=reciprocal(a,b);
    for(int y=2;y<H-2;y++) for(int x=2;x<W-2;x++){
        int d=disparity[y*W+x];
        if(!d) continue;
        bool valid=true;
        for(int j=-2;j<=2;j++) for(int k=-2;k<=2;k++){
            int i=(y+j)*W+x+k;
            if(r.map[0][i].index<0 || r.map[1][i-d].index<0) valid=false;
        }
        if(!valid) continue;
        V3 surface=origin+r.direction(x,y)*(r.focal*r.baseline/d);
        for(int e=0;e<2;e++){
            auto uv=panel.cylinder({e?.032:-.032,0,0},surface,4*foot);
            if(uv){
                int u=std::min(W-1,int((*uv)[0]*W)),v=std::min(H-1,int((*uv)[1]*H));
                out[e][v*W+u]=1;
            }
        }
    }
    return out;
}

int main(){
    std::map<std::string,Camera> cams;
    std::string error;
    if(!load_color_calibration(cams,"left","right",true,2,error)) return 1;
    auto &a=cams.at("left"),&b=cams.at("right");
    depth::Rectifier r(a,b,W,H,24*foot/norm(b.origin-a.origin));
    std::mt19937 rng(17);
    std::array<Image,2> texture{};
    for(auto &layer:texture) for(auto &p:layer) p=rng()%224;
    Pair frames;
    // Inverse-render a textured foreground patch and distant wall into each sensor.
    auto render=[&](bool foreground){
        for(int e=0;e<2;e++){
            auto &c=e?b:a;
            auto &image=frames[e];
            image.resize(c.width*c.height);
            for(int y=0;y<c.height;y++) for(int x=0;x<c.width;x++){
                auto ray=c.ray({double(x),double(y)});
                double z=dot(ray,r.forward);
                if(z<.2) continue;
                int u=std::lround((W-1)*.5+r.focal*dot(ray,r.right)/z);
                int v=std::lround((H-1)*.5+r.focal*dot(ray,r.down)/z);
                int dx=u+24*e-92,dy=v-48;
                bool near=foreground && 4*dx*dx+dy*dy<=36*36;
                image[y*c.width+x]=texture[near][((v%H+H)%H)*W+((u+(near?24:4)*e)%W+W)%W];
            }
        }
    };
    render(false);
    assert(project(r,a.origin,frames,10,1)==Mask{});
    render(true);
    assert(project(r,a.origin,frames,51,1)==Mask{});
    assert(project(r,a.origin,frames,10,4)==Mask{});
    assert(project(r,a.origin,{},10,1)==Mask{});
    std::vector<double> times;
    for(int n=0;n<40;n++){
        auto start=std::chrono::steady_clock::now();
        auto mask=project(r,a.origin,frames,10,1);
        times.push_back(std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count());
        double centers[2]{};
        for(int e=0;e<2;e++){
            int count=0;
            for(int i=0;i<W*H;i++) if(mask[e][i]){count++;centers[e]+=i%W;}
            if(!n) printf("Eye %d: %d projected samples\n",e,count);
            assert(count>300);
            centers[e]/=count;
        }
        assert(centers[0]>centers[1]+5);
    }
    std::sort(times.begin(),times.end());
    printf("Synthetic stereo to curved masks median %.3f ms p95 %.3f ms\n",times[19],times[37]);
}
