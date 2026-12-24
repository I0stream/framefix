// Synthetic comparison of the Zabih-Woodfill rank transform with raw SAD.
// Same disparity search, uniqueness test and left/right agreement throughout.
#include "match.h"
#include <cassert>
#include <vector>
Image rank5(const Image &in){
    Image out{};
    for(int y=2;y<H-2;y++) for(int x=2;x<W-2;x++){
        int i=y*W+x,rank=0;
        for(int j=-2;j<=2;j++) for(int k=-2;k<=2;k++)
            rank+=in[i+j*W+k]<in[i];
        out[i]=rank*4;
    }
    return out;
}
Image stretch(const Image &in){
    auto [lo,hi]=std::minmax_element(in.begin(),in.end());
    Image out{};
    if(*hi>*lo) for(int i=0;i<W*H;i++) out[i]=(in[i]-*lo)*96/(*hi-*lo);
    return out;
}
constexpr const char *names[]={"sad","rank","stretch"};
Image estimate(const Image &l,const Image &r,int mode){
    if(!mode) return reciprocal(l,r);
    auto transform=mode==1?rank5:stretch;
    auto out=reciprocal(transform(l),transform(r));
    for(int y=0;y<H;y++) for(int x=0;x<W;x++){
        auto &d=out[y*W+x];
        if(y<4 || y>=H-4 || x-d<4 || x>=W-4) d=0;
    }
    Image supported{};
    for(int i=W+1;i<W*(H-1)-1;i++){
        if(!out[i]) continue;
        int agree=0;
        for(int j=-1;j<=1;j++) for(int k=-1;k<=1;k++)
            agree+=out[i+j*W+k]==out[i];
        if(agree>=5) supported[i]=out[i];
    }
    return supported;
}
void edges(){
    std::mt19937 rng(42);
    Image near{},far{};
    for(auto p:{&near,&far}) for(auto &v:*p) v=64+rng()%8;
    std::array<Image,2> truth{},views{};
    for(int eye=0;eye<2;eye++) for(int y=0;y<H;y++) for(int x=0;x<W;x++){
        int i=y*W+x,dx=x+eye*24-92,dy=y-56;
        bool front=dx*dx*4+dy*dy<=36*36;
        truth[eye][i]=front;
        views[eye][i]=(front?near[i+eye*24]:far[y*W+(x+eye*4)%W])+rng()%3;
    }
    for(int mode:{0,1,2}){
        auto d=estimate(views[0],views[1],mode);
        for(int e=0;e<2;e++){
            int hit=0,bad=0;
            for(int i=0;i<W*H;i++) if(d[i]>6){
                if(truth[e][i-e*d[i]]) hit++; else bad++;
            }
            std::printf("%s low contrast eye %d foreground %d/2021 false holes %d\n",names[mode],e,hit,bad);
            if(mode==1) assert(hit>1300 && !bad);
        }
    }
}
// Interpolate the right image vertically in eighth-pixel increments.
// Leave one extra row outside the scoring region for the interpolation tap.
void verticalSweep(){
    constexpr int seeds=8, total=seeds*(H-9)*(W-16);
    for(int k=0;k<=8;k++){
        int good=0,bad=0;
        for(int seed=0;seed<seeds;seed++){
            std::mt19937 rng(seed);
            Image l{},r{};
            for(auto &p:l) p=64+rng()%8;
            for(int y=0;y<H-1;y++) for(int x=0;x<W-8;x++){
                int i=y*W+x;
                r[i]=((8-k)*l[i+8]+k*l[i+8+W]+4)/8;
            }
            auto d=estimate(l,r,1);
            for(int y=4;y<H-5;y++) for(int x=12;x<W-4;x++){
                int v=d[y*W+x];
                good+=v==8;
                bad+=v && v!=8;
            }
        }
        std::printf("Rank vertical %.3f px correct %.2f%% wrong %d of %d\n",
                    k/8.,100.*good/total,bad,total);
        if(k<=2) assert(good>total*.99 && bad==0);
    }
}
struct Trial {const char *name; int levels,offset,noise,dy; bool independent=false;};
int main(){
    using namespace std::chrono;
    for(Trial c:std::vector<Trial>{{"low",8,0,0,0},{"high",128,0,0,0},{"offset",8,20,0,0},
            {"noise",8,0,1,0},{"vertical",8,0,0,1},{"blank",1,0,0,0},{"unrelated",8,0,0,0,true}}){
        Image l{},r{};
        std::mt19937 rng(9);
        for(auto &p:l) p=64+rng()%c.levels;
        for(int y=0;y<H;y++) for(int x=0;x<W;x++){
            int i=y*W+x;
            if(x+8<W && y+c.dy<H && !c.independent) r[i]=l[i+c.dy*W+8]+c.offset;
            else r[i]=64+rng()%c.levels;
            if(c.noise) r[i]+=int(rng()%3)-1;
        }
        for(int mode:{0,1,2}){
            auto d=estimate(l,r,mode);
            int good=0,bad=0;
            for(int y=4;y<H-4;y++) for(int x=12;x<W-4;x++){
                int v=d[y*W+x];
                if(!v) continue;
                if(v==8 && !c.independent) good++; else bad++;
            }
            std::printf("%-10s %-4s correct %5d wrong %5d rejected %5d\n",c.name,names[mode],good,bad,12672-good-bad);
            if(c.levels==1) assert(!good && !bad);
            if(mode==1 && !c.noise && !c.dy && !c.independent && c.levels>1)
                assert(good>12000 && bad<10);
            if(mode!=2 && (c.independent || c.dy)) assert(!good && !bad);
        }
    }
    edges();
    verticalSweep();
    // Alternate order across repeated pairs. Time the complete matcher including ranking.
    std::mt19937 rng(25);
    std::array<std::vector<double>,3> times;
    unsigned sum=0;
    for(int n=0;n<33;n++){
        Image l{},r{};
        for(auto &p:l) p=64+rng()%8;
        for(int y=0;y<H;y++) for(int x=0;x<W-8;x++) r[y*W+x]=l[y*W+x+8];
        for(int y=0;y<H;y++) for(int x=W-8;x<W;x++) r[y*W+x]=64+rng()%8;
        for(int k=0;k<3;k++){
            int mode=(n+k)%3;
            auto start=steady_clock::now();
            auto d=estimate(l,r,mode);
            double ms=duration<double,std::milli>(steady_clock::now()-start).count();
            for(auto v:d) sum+=v;
            if(n) times[mode].push_back(ms);
        }
    }
    assert(sum);
    for(int i=0;i<3;i++){
        auto &v=times[i];std::sort(v.begin(),v.end());
        std::printf("%s median/p95 %.2f/%.2f ms\n",names[i],(v[15]+v[16])*.5,v[30]);
    }
}
