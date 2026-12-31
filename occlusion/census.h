#pragma once
#include "match.h"
#ifdef __ARM_NEON
#include <arm_neon.h>
#endif

namespace census {
// Centre-symmetric Census. Each bit compares a pair across a 5x5 patch.
// Absolute brightness and monotonic exposure changes cancel out.
inline Image describe(const Image& a) {
    Image bits{};
    for(int y=2;y<H-2;y++) for(int x=2;x<W-2;x++) {
        int i=y*W+x;
        for(int k:{1,W,W+1,W-1,2,2*W,2*W+2,2*W-2})
            bits[i]=(bits[i]<<1)|(a[i-k]<a[i+k]);
    }
    return bits;
}

struct Winner {
    unsigned char best=255, next=255, shift=0;
    void add(int cost,int d) {
        if(cost<best) {next=best;best=cost;shift=d;}
        else if(cost<next) next=cost;
    }
    int result() const {return best<=50 && next>=best+14 && next!=255 ? shift : 0;}
};

inline Image disparity(const Image &left,const Image &right) {
    const auto a=describe(left), b=describe(right);
    std::array<Winner,W*H> l{},r{};
    // A rolling 5-row Hamming sum feeds both eyes. Zero disparity competes
    // with foreground hypotheses but can never cut a hole.
    for(int d=0;d<=32;d++) {
        unsigned char rows[5][W]{}, sum[W]{};
        for(int y=2;y<H-2;y++) {
            auto line=rows[y%5];
            int x=d+2;
#ifdef __ARM_NEON
            for(;x+16<=W-2;x+=16) {
                auto costs=vcntq_u8(veorq_u8(vld1q_u8(&a[y*W+x]),vld1q_u8(&b[y*W+x-d])));
                vst1q_u8(sum+x,vaddq_u8(vsubq_u8(vld1q_u8(sum+x),vld1q_u8(line+x)),costs));
                vst1q_u8(line+x,costs);
            }
#endif
            for(;x<W-2;x++) {
                int cost=__builtin_popcount(a[y*W+x]^b[y*W+x-d]);
                sum[x]+=cost-line[x];
                line[x]=cost;
            }
            if(y<6) continue;
            int cost=0;
            for(x=d+2;x<W-2;x++) {
                cost+=sum[x];
                if(x>=d+7) cost-=sum[x-5];
                if(x<d+6) continue;
                int i=(y-2)*W+x-2;
                l[i].add(cost,d);
                r[i-d].add(cost,d);
            }
        }
    }
    // Test aliases in the same image too. A second copy of a patch
    // can sit outside the disparity range in the opposite camera.
    Image repetitive{};
    for(int y=4;y<H-4;y++){
        int last[256]{},prev[W]{};
        for(int x=4;x<W-4;x++){
            int i=y*W+x;
            prev[x]=last[a[i]];
            last[a[i]]=x;
            for(int u=prev[x];u && x-u<=40;u=prev[u]){
                int j=y*W+u;
                if(a[i-1]==a[j-1] && a[i+1]==a[j+1] && a[i-W]==a[j-W] && a[i+W]==a[j+W]){
                    repetitive[i]=repetitive[j]=1;
                    break;
                }
            }
        }
    }
    Image candidate{},out{};
    for(int y=4;y<H-4;y++) for(int x=4;x<W-4;x++){
        int i=y*W+x,d=l[i].result();
        if(d && !repetitive[i] && r[i-d].result()==d) candidate[i]=d;
    }
    for(int y=4;y<H-4;y++) for(int x=4;x<W-4;x++){
        int i=y*W+x,d=candidate[i];
        if(!d) continue;
        int votes=0;
        for(int j=-1;j<=1;j++) for(int k=-1;k<=1;k++) votes+=candidate[i+j*W+k]==d;
        if(votes>=6) out[i]=d;
    }
    return out;
}
}
