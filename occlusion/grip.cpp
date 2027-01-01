#include "grip.h"
#include <cassert>
#include <algorithm>
#include <cstdio>

int main(){
    double head[3]{};
    handcut::MatteParams params;
    params.shape=handcut::MatteShape::Mesh;
    handcut::Matte matte;
    auto end=[&](handcut::Hand h){
        handcut::BuildMatte({h},{},head,params,matte);
        assert(matte.hulls.size()==3);
        float y=1;
        for(auto &v:matte.hulls.back().v) y=std::min(y,v[1]);
        return y;
    };
    auto h=grip();
    assert(end(h)<-.19f);
    h.confidence=.2f;
    assert(end(h)>-.15f);
    h=grip(); h.stereo=false;
    assert(end(h)>-.15f);
    h=grip(); h.elbow[1]=-1;
    assert(end(h)>-.15f);
    handcut::BuildMatte({},{},head,params,matte);
    assert(matte.hulls.empty() && matte.caps.empty());
    puts("Forearm reach, uncertain tracking and removal passed");
}
