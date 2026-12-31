#include "census.h"
#include <cassert>
#include <vector>
int main(){
    std::mt19937 gen(17);
    Image a{},b{};
    auto count=[](Image d){return std::count_if(d.begin(),d.end(),[](int x){return x>0;});};
    assert(!count(census::disparity(a,b)));
    for(int period:{2,4,8,12,16,24,32}){
        for(int y=0;y<H;y++) for(int x=0;x<W;x++){
            a[y*W+x]=((x%period)*13+y*7)%251;
            b[y*W+x]=(((x+7)%period)*13+y*7)%251;
        }
        int bad=count(census::disparity(a,b));
        printf("Repeated period %d: %d false matches\n",period,bad);
        assert(!bad);
    }
    for(auto &v:a) v=gen()%100;
    assert(!count(census::disparity(a,a)));
    for(int d:{4,12,24,32}){
        for(int y=0;y<H;y++) for(int x=0;x<W;x++) b[y*W+x]=40+2*a[y*W+(x+d)%W];
        auto out=census::disparity(a,b);
        int right=std::count(out.begin(),out.end(),d),wrong=count(out)-right;
        printf("Exposure x2 shift %d: %d correct %d wrong\n",d,right,wrong);
        assert(right>0.95*(W-d-8)*(H-8) && !wrong);
    }
    std::vector<double> times;
    for(int n=0;n<35;n++){
        a[W*10+50]=gen()%100;
        auto start=std::chrono::steady_clock::now();
        auto out=census::disparity(a,b);
        double ms=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();
        assert(count(out)>9000);
        if(n>=3) times.push_back(ms);
    }
    std::sort(times.begin(),times.end());
    printf("Census median/p95 %.3f/%.3f ms\n",times[16],times[30]);
}
