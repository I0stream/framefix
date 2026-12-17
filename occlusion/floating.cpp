// Verify a nonzero source crop in both eyes using Frametop's synthetic grid.
#include "matte_helpers.h"
#include <GLES2/gl2.h>
#include <cassert>
#include <chrono>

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
    r.DropPanel(1);
}
