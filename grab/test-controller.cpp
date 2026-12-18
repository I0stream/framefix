#include "windowprefs.h"
#include "controllerlevel.h"
#include "panelmenu.h"
#include <cassert>
#include <cstdio>

struct Mat { float m[3][4]; };
int main(int argc,char **argv){
    assert(argc==2);
    framefix::WindowPrefs prefs(argv[1]);
    assert(prefs.read("app:test")=="--");
    assert(prefs.save("app:test",true,true));
    assert(prefs.save("screen:1",false,true));
    assert(framefix::WindowPrefs(argv[1]).read("app:test")=="-1");
    assert(prefs.save("app:test",false,true));
    assert(prefs.save("app:test",true,false));
    framefix::WindowPrefs reopened(argv[1]);
    assert(reopened.read("app:test")=="10");
    assert(reopened.read("screen:1")=="1-");
    assert(!prefs.save("",true,true));
    using namespace panelmenu;
    for(bool floating:{false,true}){
        Kind k;
        k.floating=floating;
        auto rows=Placement(k);
        Row r{Item::KeepLevel};
        assert(std::count(rows.begin(),rows.end(),r)==1);
        assert(Toggle(r.item) && Label(r)=="Keep Level");
    }
    for(int flags=0;flags<8;flags++)
        assert(framefix::levelMove(flags&1,flags&2,flags&4)==(flags==7));
    Mat head=posemath::Identity<Mat>();
    head.m[1][3]=1.6;
    int cases=0;
    for(float side:{-1.f,1.f}) for(float distance:{.3f,1.f,4.f})
    for(float height:{-.6f,0.f,.6f}) for(int i=-18;i<=18;i++){
        double a=i*.17;
        Mat p=posemath::Identity<Mat>();
        p.m[0][0]=p.m[1][1]=cos(a);
        p.m[1][0]=sin(a);
        p.m[0][1]=-sin(a);
        p.m[0][3]=side*distance*sin(a);
        p.m[1][3]=head.m[1][3]+height;
        p.m[2][3]=-distance*cos(a);
        auto before=p;
        assert(framefix::faceWearer(p,head));
        assert(p.m[1][0]==0 && p.m[1][1]>0);
        for(int j=0;j<3;j++){
            assert(p.m[j][3]==before.m[j][3]);
            double expected=(head.m[j][3]-p.m[j][3])/std::hypot(distance,height);
            assert(std::abs(p.m[j][2]-expected)<1e-5);
        }
        ++cases;
    }
    auto invalid=head;
    assert(!framefix::faceWearer(invalid,head));
    invalid.m[0][3]=NAN;
    assert(!framefix::faceWearer(invalid,head));
    printf("Controller Keep Level passed %d simulated poses and menu checks\n",cases);
}
