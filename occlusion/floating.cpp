// Verify a nonzero source crop in both eyes using Frametop's synthetic grid.
#include "matte_helpers.h"
#include <GLES2/gl2.h>
#include <cassert>
#include <chrono>
#include "controllers.h"
#include "test_laptop.h"
#include "grip.h"

int main(){
    handcut::Renderer r;
    if(!r.Init({},nullptr)) return 1;
    int fd=open("/dev/dri/renderD128",O_RDWR|O_CLOEXEC);
    ft_dmabuf b{};
    if(fd<0 || !Pattern(fd,1920,1080,&b)) return 2;
    handcut::Spots eyes[2];
    assert(!r.Composite(1,&b,1,b,eyes,{1000,0,1280,720}));
    std::vector<double> elapsed;
    for(int n=0;n<64;n++){
        int x=n<32?40:60;
        auto start=std::chrono::steady_clock::now();
        auto out=r.Composite(1,&b,n==32?32:n+1,b,eyes,{x,40,1280,720});
        r.Finish();
        assert(out && out->buf.width==2560 && out->buf.height==720);
        if(n>3) elapsed.push_back(std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count());
        if(n==0 || n==32){
            glBindFramebuffer(GL_FRAMEBUFFER,out->fbo);
            for(int eye:{0,1}){
                unsigned char px[4]{};
                glReadPixels(eye*1280+81-x,12,1,1,GL_RGBA,GL_UNSIGNED_BYTE,px);
                assert(glGetError()==GL_NO_ERROR && px[0]<130 && px[3]==255);
                glReadPixels(eye*1280+10,12,1,1,GL_RGBA,GL_UNSIGNED_BYTE,px);
                assert(glGetError()==GL_NO_ERROR && px[0]>170);
            }
        }
        usleep(15000);
    }
    printf("1280x720 cropped stereo copy and GPU wait: median %.3f ms p95 %.3f ms\n",Pct(elapsed,.5),Pct(elapsed,.95));
    handcut::Panel panel{Identity(),1.6,.9,1.2,1280,720};
    panel.pose.m[2][3]=-1.2f;
    double positions[2][3]={{-.032,0,0},{.032,0,0}};
    vr::TrackedDevicePose_t pose{};
    pose.bDeviceIsConnected=pose.bPoseIsValid=true;
    pose.eTrackingResult=vr::TrackingResult_Running_OK;
    pose.mDeviceToAbsoluteTracking=Identity();
    pose.mDeviceToAbsoluteTracking.m[2][3]=-.55;
    handcut::Matte m;
    assert(framefix::append(m,pose,"frame_controller_left"));
    assert(handcut::Project(panel,m,positions,eyes));
    for (int pass=0;pass<2;pass++){
        if (pass) for (auto &eye:eyes) eye.clear();
        auto out=r.Composite(1,&b,65,b,eyes,{60,40,1280,720});
        r.Finish();
        // Composite returns the last completed frame. Promote the just-finished draw.
        out=r.Composite(1,&b,65,b,eyes,{60,40,1280,720});
        assert(out);
        glBindFramebuffer(GL_FRAMEBUFFER,out->fbo);
        for(int eye:{0,1}){
            unsigned char px[4]{};
            glReadPixels(eye*1280+640+(eye?-40:40),360,1,1,GL_RGBA,GL_UNSIGNED_BYTE,px);
            assert(glGetError()==GL_NO_ERROR && px[3]==(pass?255:0));
        }
    }
    // Reuse the same cropped source. Removing registration must restore
    // even an unchanged client buffer on the next completed draw.
    for(int pass=0;pass<3;pass++){
        handcut::Matte desk;
        assert(exampleLaptop().append(desk,pass!=2)==(pass!=2));
        panel.pose.m[2][3]=pass==1?-.4f:-1.2f;
        assert(handcut::Project(panel,desk,positions,eyes)==(pass==0));
        auto out=r.Composite(1,&b,66,b,eyes,{60,40,1280,720});
        r.Finish();
        out=r.Composite(1,&b,66,b,eyes,{60,40,1280,720});
        assert(out);
        glBindFramebuffer(GL_FRAMEBUFFER,out->fbo);
        for(int eye:{0,1}){
            auto alpha=[&](int x,int y){
                unsigned char px[4]{};
                glReadPixels(eye*1280+x,y,1,1,GL_RGBA,GL_UNSIGNED_BYTE,px);
                assert(glGetError()==GL_NO_ERROR);
                return px[3];
            };
            assert(alpha(640,360)==(pass?255:0));
            assert(alpha(640,520)==(pass?255:0));
            assert(alpha(100,360)==255);
            // At lid height the right silhouette edge differs by eye.
            assert(alpha(845,360)==(!pass && !eye?0:255));
        }
    }
    puts("Laptop lid, keyboard, outside, nearer panel and removal passed in both eyes");
    // Keep the laptop visible while the controllers move behind the
    // panel or lose tracking. Reuse the same source to catch stale holes.
    panel.pose.m[2][3]=-1.2f;
    panel.curve=0;
    for(int pass=0;pass<3;pass++){
        handcut::Matte scene;
        assert(exampleLaptop().append(scene,true));
        for(int side:{-1,1}){
            pose.mDeviceToAbsoluteTracking.m[0][3]=side*.25f;
            pose.mDeviceToAbsoluteTracking.m[2][3]=pass==1?-1.6f:-.55f;
            pose.bPoseIsValid=pass!=2;
            assert(framefix::append(scene,pose,side<0?"frame_controller_left":
                                   "frame_controller_right")==pose.bPoseIsValid);
        }
        assert(handcut::Project(panel,scene,positions,eyes));
        auto out=r.Composite(1,&b,67,b,eyes,{60,40,1280,720});
        r.Finish();
        out=r.Composite(1,&b,67,b,eyes,{60,40,1280,720});
        assert(out);
        glBindFramebuffer(GL_FRAMEBUFFER,out->fbo);
        for(int eye:{0,1}){
            auto alpha=[&](int x){
                unsigned char px[4]{};
                glReadPixels(eye*1280+x,360,1,1,GL_RGBA,GL_UNSIGNED_BYTE,px);
                assert(glGetError()==GL_NO_ERROR);
                return px[3];
            };
            assert(alpha(640)==0);
            for(int side:{-1,1}){
                assert(alpha(640+side*436+(eye?-30:30))==(pass?255:0));
                assert(alpha(640+side*300)==255);
            }
        }
    }
    puts("Both controllers, gap, laptop, depth and tracking loss passed in both eyes");
    // Sweep from the palm past the wrist to the bottom edge. The hand
    // and controller observations can drop independently.
    double head[3]{};
    handcut::MatteParams params;
    params.shape=handcut::MatteShape::Mesh;
    pose.bPoseIsValid=true;
    pose.mDeviceToAbsoluteTracking=Identity();
    pose.mDeviceToAbsoluteTracking.m[1][3]=.11f;
    pose.mDeviceToAbsoluteTracking.m[2][3]=-.6f;
    for(int pass=0;pass<4;pass++){
        handcut::Matte scene;
        bool hand=pass<2, controller=pass==0 || pass==2;
        if(hand) handcut::BuildMatte({grip()},{},head,params,scene);
        if(controller) assert(framefix::append(scene,pose,"frame_controller_right"));
        assert(handcut::Project(panel,scene,positions,eyes)==(hand || controller));
        auto out=r.Composite(1,&b,68,b,eyes,{60,40,1280,720});
        r.Finish();
        out=r.Composite(1,&b,68,b,eyes,{60,40,1280,720});
        assert(out);
        glBindFramebuffer(GL_FRAMEBUFFER,out->fbo);
        for(int eye:{0,1}){
            unsigned char column[720][4]{};
            glReadPixels(640+(eye?-26:26),0,1,720,GL_RGBA,GL_UNSIGNED_BYTE,column);
            assert(glGetError()==GL_NO_ERROR);
            assert(column[184][3]==(hand || controller?0:255));
            for(int y=320;y<=666;y++) assert(column[y][3]==(hand?0:255));
            if(hand) for(int y=184;y<320;y++) assert(column[y][3]==0);
        }
    }
    puts("Continuous palm, wrist and forearm with independent tracking loss passed");
    r.DropPanel(1);
}
