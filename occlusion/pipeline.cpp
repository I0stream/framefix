#include "masks.h"
int main(int argc,char **argv){
    using namespace masks;
    const bool advanced=argc==2 && std::string(argv[1])=="census";
    auto simulate=[&](const depth::Rectifier& r,V3 origin,const Pair& frames,double age,double skew){
        std::array<V3,2> eyes{{{-.032,0,0},{.032,0,0}}};
        return project(r,origin,frames,age,skew,eyes,advanced);
    };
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
    assert(simulate(r,a.origin,frames,10,1)==Mask{});
    render(true);
    assert(simulate(r,a.origin,frames,51,1)==Mask{});
    assert(simulate(r,a.origin,frames,10,4)==Mask{});
    assert(simulate(r,a.origin,{},10,1)==Mask{});
    std::vector<double> times;
    for(int n=0;n<40;n++){
        auto start=std::chrono::steady_clock::now();
        auto mask=simulate(r,a.origin,frames,10,1);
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
