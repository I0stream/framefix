// Four transparent, room-fixed snow curtains. No camera, input or scene ownership.
#include <openvr.h>
#include <geom.h>
#include <algorithm>
#include <cassert>
#include <chrono>
#include <csignal>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <random>
#include <string>
#include <thread>
#include <vector>

using namespace vr;
using Clock = std::chrono::steady_clock;
constexpr int W=512, H=320;
constexpr double radius=2.4, scale=2*radius/W;
constexpr auto space=TrackingUniverseStanding;
volatile std::sig_atomic_t done=0;
bool christmas(std::tm t) { return t.tm_mon==11 && t.tm_mday==25; }
bool allowed(bool preview,double elapsed,std::tm local) {
    return preview ? elapsed<20 : christmas(local);
}
V3 column(const HmdMatrix34_t &m,int i) { return {m.m[0][i],m.m[1][i],m.m[2][i]}; }
struct Box {
    V3 center,half;
    std::array<V3,3> axes;
    bool blocks(V3 eye,V3 point) const {
        double near=0,far=1;
        for(int i=0;i<3;i++){
            double d=dot(point-eye,axes[i]), c=dot(center-eye,axes[i]);
            double extent=half[i]+.025;
            if(std::abs(d)<1e-8){
                if(std::abs(c)>extent) return false;
                continue;
            }
            double a=(c-extent)/d,b=(c+extent)/d;
            near=std::max(near,std::min(a,b));
            far=std::min(far,std::max(a,b));
            if(near>far) return false;
        }
        return true;
    }
};
using Eyes=std::array<V3,2>;
bool hidden(const Eyes &eyes,V3 p,const std::vector<Box> &boxes){
    // One shared texture. Suppress a flake for both eyes if either ray is blocked.
    for(auto &b:boxes) for(auto eye:eyes) if(b.blocks(eye,p)) return true;
    return false;
}
struct Flake { double x,y,speed,phase,size; };
struct Curtain {
    VROverlayHandle_t id{};
    V3 center,right,normal;
    std::vector<Flake> flakes;
    void init(V3 origin,V3 axis,int side){
        right=axis; normal={-axis[2],0,axis[0]};
        center=origin-normal*radius;
        std::mt19937 rng(1225+side);
        auto u=[&]{return std::generate_canonical<double,32>(rng);};
        for(int i=0;i<84;i++){
            double size=u();
            flakes.push_back({22+u()*(W-44),u()*H,13+size*18+u()*6,6.28*u(),size});
        }
    }
    HmdMatrix34_t pose() const {
        HmdMatrix34_t m{};
        for(int i=0;i<3;i++){
            m.m[i][0]=right[i]; m.m[i][1]=(i==1); m.m[i][2]=normal[i]; m.m[i][3]=center[i];
        }
        return m;
    }
    int draw(double t,const Eyes &eyes,const std::vector<Box> &boxes,std::vector<unsigned char> &rgba) const {
        std::fill(rgba.begin(),rgba.end(),0);
        int count=0;
        for(auto f:flakes){
            double x=f.x+11*std::sin(.68*t+f.phase)+6*std::sin(1.13*t+f.y*.02);
            double y=std::fmod(f.y+t*f.speed,H);
            auto p=center+right*((x-W*.5)*scale)+V3{0,(H*.5-y)*scale,0};
            if(hidden(eyes,p,boxes)) continue;
            ++count;
            double fade=std::min({1.,y/24,(H-y)/32})*(.42+.46*f.size);
            double angle=.45*t+f.phase;
            for(int j=std::max(0,int(y)-5);j<=std::min(H-1,int(y)+5);j++)
                for(int i=int(x)-5;i<=int(x)+5;i++){
                    double dx=i+.5-x,dy=j+.5-y,r=std::hypot(dx,dy);
                    double a=std::clamp(1.25+f.size*.8-r,0.,1.);
                    if(f.size>.84 && r<4.6){
                        double branch=std::abs(std::sin(3*(std::atan2(dy,dx)-angle)))*r/3;
                        a=std::max(a,std::max(0.,1-branch)*std::min(1.,4.6-r));
                    }
                    auto pixel=&rgba[4*(j*W+i)];
                    if(255*a*fade>pixel[3]){
                        pixel[0]=222; pixel[1]=242; pixel[2]=255; pixel[3]=255*a*fade;
                    }
                }
        }
        return count;
    }
};

// Sample vertical strips so curved panels can move without reading their textures.
template<class Overlay>
bool panels(Overlay *ov,std::vector<Box> &out){
    for(auto prefix:{"frametop.screen.","frametop.float.","frametop.remote."})
        for(int n=0;n<=8;n++){
            VROverlayHandle_t id{};
            if(ov->FindOverlay((prefix+std::to_string(n)).c_str(),&id) || !ov->IsOverlayVisible(id)) continue;
            // OpenVR coordinates use the overlay mouse scale, often pixels.
            HmdVector2_t extent{};
            if(ov->GetOverlayMouseScale(id,&extent) ||
               !(extent.v[0]>0 && extent.v[1]>0)) return false;
            V3 prev{},up{};
            double height=0;
            for(int i=0;i<=6;i++){
                HmdMatrix34_t a{},b{};
                float u=extent.v[0]*(i/6.f);
                if(ov->GetTransformForOverlayCoordinates(id,space,{{u,0}},&a) ||
                   ov->GetTransformForOverlayCoordinates(id,space,{{u,extent.v[1]}},&b)) return false;
                V3 low=column(a,3),high=column(b,3),mid=(low+high)*.5;
                height=norm(high-low); up=unit(high-low);
                if(!(height>.01)) return false;
                if(i){
                    V3 x=unit(mid-prev);
                    V3 z={x[1]*up[2]-x[2]*up[1],x[2]*up[0]-x[0]*up[2],x[0]*up[1]-x[1]*up[0]};
                    if(!(norm(z)>.9)) return false;
                    out.push_back({(prev+mid)*.5,{norm(mid-prev)*.5,height*.5,.018},{x,up,unit(z)}});
                }
                prev=mid;
            }
        }
    return true;
}
constexpr V3 X{1,0,0},Y{0,1,0},Z{0,0,1};
struct FakeScreen {
    float w,h;
    bool FindOverlay(const char *key,VROverlayHandle_t *id){
        *id=1;
        return std::string(key)!="frametop.screen.1";
    }
    bool IsOverlayVisible(VROverlayHandle_t){return true;}
    bool GetOverlayMouseScale(VROverlayHandle_t,HmdVector2_t *size){
        *size={{w,h}};
        return false;
    }
    bool GetTransformForOverlayCoordinates(VROverlayHandle_t,ETrackingUniverseOrigin,
                                           HmdVector2_t uv,HmdMatrix34_t *pose){
        pose->m[0][3]=(uv.v[0]/w-.5f)*1.6f;
        pose->m[1][3]=(uv.v[1]/h-.5f)*.9f;
        pose->m[2][3]=-1.5f;
        return false;
    }
};
void test(){
    std::tm d{}; d.tm_mon=11; d.tm_mday=24;
    assert(!allowed(false,0,d) && allowed(true,19,d) && !allowed(true,20,d));
    d.tm_mday++; assert(allowed(false,60,d)); d.tm_mday++; assert(!allowed(false,61,d));
    Eyes eyes={X*(-.032),X*.032};
    for(auto screen:{FakeScreen{1920,1080},FakeScreen{1,1}}){
        std::vector<Box> strips;
        assert(panels(&screen,strips) && strips.size()==6);
        assert(std::abs(strips[0].half[1]-.45)<1e-5);
        assert(hidden(eyes,V3{1.2,.6,-2.4},strips));
        assert(!hidden(eyes,V3{1.6,0,-2.4},strips));
    }
    Box b{Z*(-1),{.35,.25,.04},{X,Y,Z}};
    assert(hidden(eyes,Z*(-2),{b}) && !hidden(eyes,Z*(-.5),{b}));
    assert(!hidden(eyes,V3{2,0,-2},{b}));
    b.center={.385,0,-1};
    assert(!b.blocks(eyes[0],Z*(-2)) && b.blocks(eyes[1],Z*(-2)) && hidden(eyes,Z*(-2),{b}));
    Curtain c; c.init({},X,0);
    std::vector<unsigned char> img(W*H*4);
    assert(c.draw(0,eyes,{},img)==84);
    auto first=img; c.draw(1,eyes,{},img); assert(first!=img);
    b.center=Z*(-1); b.half={2,2,.1};
    assert(c.draw(1,eyes,{b},img)==0 && std::all_of(img.begin(),img.end(),[](auto v){return !v;}));
    std::array<Curtain,4> walls;
    std::vector<Box> boxes;
    for(int i=0;i<4;i++) walls[i].init({},std::array<V3,4>{X,Z,X*(-1),Z*(-1)}[i],i);
    for(int i=0;i<12;i++) boxes.push_back({{(i-6)*.2,0,-1.5},{.1,.45,.02},{X,Y,Z}});
    std::array<double,40> times{};
    int visible=0;
    for(int i=0;i<40;i++){
        auto start=Clock::now();
        for(auto &w:walls) visible+=w.draw(i*.05,eyes,boxes,img);
        times[i]=std::chrono::duration<double,std::milli>(Clock::now()-start).count();
    }
    assert(visible>0 && visible<40*4*84);
    std::sort(times.begin(),times.end());
    std::printf("Four curtains, CPU only, median/p95 %.2f/%.2f ms\n",(times[19]+times[20])*.5,times[37]);
    std::puts("Synthetic snow passed: date, preview expiry, motion, depth, stereo edges and full cover");
}

int run(IVRSystem *sys,IVROverlay *ov,bool preview,std::vector<Box> furniture){
    std::array<Curtain,4> walls{};
    struct Cleanup {
        IVROverlay *ov; std::array<Curtain,4> &walls;
        ~Cleanup(){for(auto &w:walls) if(w.id) ov->DestroyOverlay(w.id);}
    } cleanup{ov,walls};
    auto start=Clock::now();
    std::vector<unsigned char> rgba(W*H*4);
    bool announced=false;
    while(!done){
        auto tick=Clock::now();
        double t=std::chrono::duration<double>(tick-start).count();
        auto now=std::time(nullptr);
        if(!allowed(preview,t,*std::localtime(&now))) break;
        VREvent_t event{};
        while(sys->PollNextEvent(&event,sizeof event)){
            if(event.eventType==VREvent_Quit){sys->AcknowledgeQuit_Exiting();return 0;}
            if(event.eventType==VREvent_ChaperoneUniverseHasChanged) return 0;
        }
        TrackedDevicePose_t poses[k_unMaxTrackedDeviceCount]{};
        sys->GetDeviceToAbsoluteTrackingPose(space,0,poses,k_unMaxTrackedDeviceCount);
        if(!poses[0].bPoseIsValid || ov->IsDashboardVisible()){
            std::fprintf(stderr,"Snow stopped: tracking unavailable or dashboard open.\n");
            return 0;
        }
        auto head=poses[0].mDeviceToAbsoluteTracking;
        V3 origin=column(head,3);
        if(!walls[0].id){
            auto back=column(head,2); back[1]=0;
            if(norm(back)<.2){std::fprintf(stderr,"Face forward to start snow.\n");return 3;}
            back=unit(back);
            V3 right={back[2],0,-back[0]};
            for(auto &b:furniture){
                auto p=b.center;
                b.center=origin+right*p[0]+Y*p[1]-back*p[2];
                b.axes={right,Y,back};
            }
            for(int i=0;i<4;i++){
                auto &w=walls[i]; w.init(origin,right,i);
                auto pose=w.pose();
                if(ov->CreateOverlay(("framefix.snow."+std::to_string(i)).c_str(),"Snow",&w.id) ||
                   ov->SetOverlayInputMethod(w.id,VROverlayInputMethod_None) ||
                   ov->SetOverlayWidthInMeters(w.id,2*radius) ||
                   ov->SetOverlayTransformAbsolute(w.id,space,&pose)) return 4;
                right=back; back=w.right*(-1);
            }
        }
        Eyes eyes;
        for(int e=0;e<2;e++){
            auto offset=column(sys->GetEyeToHeadTransform(e?Eye_Right:Eye_Left),3);
            eyes[e]=origin;
            for(int j=0;j<3;j++) eyes[e]=eyes[e]+column(head,j)*offset[j];
        }
        auto boxes=furniture;
        if(!panels(ov,boxes)){std::fprintf(stderr,"Cannot locate a visible panel\n");return 5;}
        for(unsigned i=1;i<k_unMaxTrackedDeviceCount;i++){
            if(!poses[i].bPoseIsValid || sys->GetTrackedDeviceClass(i)!=TrackedDeviceClass_Controller) continue;
            char type[128]{};
            sys->GetStringTrackedDeviceProperty(i,Prop_ControllerType_String,type,sizeof type);
            if(std::string(type)=="ft_pointer") continue;
            auto m=poses[i].mDeviceToAbsoluteTracking;
            boxes.push_back({column(m,3),{.07,.10,.09},{column(m,0),column(m,1),column(m,2)}});
        }
        for(auto &w:walls){
            if(dot(origin-w.center,w.normal)<.55){std::puts("Snow stopped near a curtain.");return 0;}
            w.draw(t,eyes,boxes,rgba);
            if(ov->SetOverlayRaw(w.id,rgba.data(),W,H,4) ||
               (!ov->IsOverlayVisible(w.id) && ov->ShowOverlay(w.id))) return 6;
        }
        if(!announced){std::puts("Snow submitted. Open the dashboard to stop.");std::fflush(stdout);announced=true;}
        std::this_thread::sleep_until(tick+std::chrono::milliseconds(50));
    }
    return 0;
}

int main(int argc,char **argv){
    if(argc<2) return 2;
    std::string mode=argv[1];
    if(mode=="test"){test();return 0;}
    bool preview=mode=="preview";
    if(!preview && mode!="start") return 2;
    auto now=std::time(nullptr);
    if(!allowed(preview,0,*std::localtime(&now))){
        std::puts("Snow is available December 25 local time. Use ./snow preview for 20 seconds.");
        return 0;
    }
    std::vector<Box> boxes;
    for(int i=2;i<argc;i+=7){
        if(i+6>=argc || std::string(argv[i])!="--box") return 2;
        Box b{};
        for(int j=0;j<6;j++){
            char *end=nullptr;
            double v=std::strtod(argv[i+1+j],&end);
            if(*end || end==argv[i+1+j] || !std::isfinite(v) || (j>=3 && v<=0)) return 2;
            if(j<3) b.center[j]=v; else b.half[j-3]=v*.5;
        }
        boxes.push_back(b);
    }
    std::signal(SIGINT,[](int){done=1;});
    std::signal(SIGTERM,[](int){done=1;});
    EVRInitError error{};
    auto sys=VR_Init(&error,VRApplication_Background);
    if(!sys){std::fprintf(stderr,"Snow could not connect: %s\n",VR_GetVRInitErrorAsEnglishDescription(error));return 1;}
    auto ov=VROverlay();
    int rc=ov?run(sys,ov,preview,boxes):1;
    if(rc==4 || rc==6) std::fprintf(stderr,"Snow overlay %s failed.\n",rc==4?"setup":"upload or display");
    VR_Shutdown();
    return rc;
}
