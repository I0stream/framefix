#pragma once
// Offline rectified stereo reference. Integer disparity and reciprocal SAD checks.
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdio>
#include <random>
constexpr int W=160,H=96;
using Image=std::array<unsigned char,W*H>;
inline int match(const Image &a,const Image &b,int x,int y,int direction){
    int best=10000,second=10000,result=0;
    for(int d=1;d<=32;d++){
        int u=x+direction*d;
        if(u<2 || u>=W-2) break;
        int cost=0;
        for(int j=y-2;j<=y+2;j++)
            for(int i=-2;i<=2;i++)
                cost+=std::abs(int(a[j*W+x+i])-b[j*W+u+i]);
        if(cost<best){second=best;best=cost;result=d;}
        else second=std::min(second,cost);
    }
    return best<375 && second<10000 && second-best>150 ? result : 0;
}

// Reuse each 5x5 cost for both directions. Keep the reference's uniqueness
// threshold and require the winning disparity to agree in both eyes.
inline Image reciprocal(const Image& left,const Image& right){
    struct Best {
        int first=10000, second=10000, d=0;
        void add(int cost,int disparity){
            if(cost<first){second=first;first=cost;d=disparity;}
            else second=std::min(second,cost);
        }
        int result() const {return first<375 && second<10000 && second-first>150?d:0;}
    };
    std::array<Best,W*H> l{},r{};
    for(int d=1;d<=32;d++){
        int columns[W]{};
        for(int y=0;y<H;y++){
            for(int x=d;x<W;x++){
                int i=y*W+x;
                columns[x]+=std::abs(int(left[i])-right[i-d]);
                if(y>=5) columns[x]-=std::abs(int(left[i-5*W])-right[i-5*W-d]);
            }
            if(y<4) continue;
            int sum=0;
            for(int x=d;x<W;x++){
                sum+=columns[x];
                if(x>=d+5) sum-=columns[x-5];
                if(x<d+4) continue;
                int i=(y-2)*W+x-2;
                l[i].add(sum,d);
                r[i-d].add(sum,d);
            }
        }
    }
    Image out{};
    for(int i=0;i<W*H;i++){
        int d=l[i].result();
        if(d && r[i-d].result()==d) out[i]=d;
    }
    return out;
}
