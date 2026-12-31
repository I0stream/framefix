// Local ring probe. Report timing and coverage only. No image files or display.
#include "preview.h"
#include "fhring.h"
#include "masks.h"
#include "rectify.h"
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
#include <cstring>

using Clock=std::chrono::steady_clock;
static uint64_t now(){
    return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now().time_since_epoch()).count();
}
template<class T> bool readAt(int fd,T &out,uint64_t offset){
    return pread(fd,&out,sizeof(out),offset)==ssize_t(sizeof(out));
}
static void report(const char *label,std::vector<double> v){
    std::sort(v.begin(),v.end());
    printf("%s median %.3f p95 %.3f\n",label,v[(v.size()-1)/2],v[(v.size()*95-1)/100]);
}

int main(int argc,char **argv){
    if(argc!=2 && argc!=3) return 2;
    std::unique_ptr<QApplication> app;
    std::unique_ptr<alignment::Preview> preview;
    const bool showMasks=argc==3 && !strcmp(argv[2],"masks");
    if(argc==3){
        char *end=nullptr;
        double distance=showMasks?4*masks::foot:strtod(argv[2],&end);
        if(!showMasks && *end) return 2;
        app=std::make_unique<QApplication>(argc,argv);
        preview=std::make_unique<alignment::Preview>();
        if(!preview->init(distance)) return 9;
        if(showMasks) preview->window.setWindowTitle("4 ft test panel · white cutouts · left / right");
    }
    int fd=open(argv[1],O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC);
    struct stat st{};
    fh_ring_hdr_t h{};
    if(fd<0 || fstat(fd,&st) || !S_ISREG(st.st_mode) || st.st_uid!=getuid() ||
       !readAt(fd,h,0) || memcmp(h.magic,FH_RING_MAGIC,8) || h.version!=FH_RING_VERSION ||
       h.file_bytes!=uint64_t(st.st_size) || h.header_bytes!=sizeof(h) || h.ncams>FH_RING_MAX_CAMS) return 3;
    std::map<std::string,Camera> cams;
    std::string error;
    if(!load_color_calibration(cams,"left","right",true,2,error)) return 4;
    auto &a=cams.at("left"),&b=cams.at("right");
    depth::Rectifier r(a,b,W,H,96);
    int index[2]={-1,-1};
    masks::Pair raw;
    std::vector<unsigned char> rect[2];
    for(unsigned i=0;i<h.ncams;i++){
        auto &c=h.cams[i];
        if(!(c.flags&FH_CAM_COLOR) || (c.flags&FH_CAM_DARK)) continue;
        // Explicit hypothesis matching the stock color calibration defaults.
        int e=c.node==0?0:c.node==3?1:-1;
        if(e<0 || index[e]>=0 || c.format!=FH_FMT_GREY8 || int(c.width)!=r.stride[e] ||
           int(c.height)!=r.rows[e] || c.stride!=c.width || !c.nslots || c.nslots>16 ||
           c.slot_offset<sizeof(h) || c.slot_offset>h.file_bytes ||
           c.slot_bytes<sizeof(fh_ring_slot_t)+uint64_t(c.width)*c.height ||
           c.slot_bytes>(h.file_bytes-c.slot_offset)/c.nslots) return 5;
        index[e]=i;
        raw[e].resize(size_t(c.width)*c.height);
    }
    if(index[0]<0 || index[1]<0) return 6;
    std::vector<double> remap,match,age,coverage,reverse;
    uint64_t start=now(),last[2]={0,0};
    uint64_t lastDraw=0;
    while(now()-start<5000000000ULL){
        if(preview){
            app->processEvents();
            if(!preview->window.isVisible()) return 0;
            if(lastDraw && now()-lastDraw>(showMasks?50000000:300000000)){
                preview->window.setText("Waiting for fresh stereo input");
                lastDraw=0;
            }
            if(now()-lastDraw<(showMasks?33000000:100000000)){usleep(5000);continue;}
        }
        usleep(1500);
        uint64_t pos[2],n[2];
        fh_ring_slot_t slot[2];
        bool ok=true;
        for(int e=0;e<2;e++){
            auto &c=h.cams[index[e]];
            if(!readAt(fd,n[e],offsetof(fh_ring_hdr_t,cams)+index[e]*sizeof(c)+offsetof(fh_ring_cam_t,latest))
                || n[e]<=last[e]) {ok=false;break;}
            pos[e]=c.slot_offset+(n[e]%c.nslots)*c.slot_bytes;
            auto &s=slot[e];
            if(!readAt(fd,s,pos[e]) || s.seq!=2*n[e]+2 || s.frame!=n[e] || !s.capture_ns ||
               s.dqbuf_ns<start || s.publish_ns<s.dqbuf_ns || s.publish_ns>now()) {ok=false;break;}
        }
        if(!ok || std::abs(double(slot[0].capture_ns)-slot[1].capture_ns)>3000000) continue;
        auto earliest=std::min(slot[0].dqbuf_ns,slot[1].dqbuf_ns);
        if(now()-earliest>50000000) continue;
        for(int e=0;e<2;e++){
            uint64_t seq;
            if(pread(fd,raw[e].data(),raw[e].size(),pos[e]+sizeof(fh_ring_slot_t))!=ssize_t(raw[e].size()) ||
               !readAt(fd,seq,pos[e]) || seq!=slot[e].seq) {ok=false;break;}
        }
        if(!ok) continue;
        if(preview){
            if(now()-earliest>50000000) continue;

            if(showMasks){
                std::array<V3,2> eyes{preview->view(vr::Eye_Left).origin,preview->view(vr::Eye_Right).origin};
                auto mask=masks::project(r,a.origin,raw,(now()-earliest)/1e6,
                    (double(slot[0].capture_ns)-slot[1].capture_ns)/1e6,eyes,true);
                if(now()-earliest>50000000) continue;
                QImage image(2*W,H,QImage::Format_Grayscale8);
                for(int e=0;e<2;e++) for(int y=0;y<H;y++) for(int x=0;x<W;x++)
                    image.scanLine(y)[x+e*W]=mask[e][y*W+x]?255:0;
                preview->window.setPixmap(QPixmap::fromImage(image.scaled(4*W,2*H)));
            } else preview->draw(raw.data());
            lastDraw=showMasks?earliest:now();
            for(int e=0;e<2;e++) last[e]=n[e];
            age.push_back((now()-earliest)/1e6);
            continue;
        }
        Image image[2];
        auto t0=now();
        for(int e=0;e<2;e++){
            last[e]=n[e];
            if(!r.apply(e,raw[e],rect[e])) return 7;
            std::copy(rect[e].begin(),rect[e].end(),image[e].begin());
        }
        auto t1=now();
        auto d=reciprocal(image[0],image[1]);
        auto t2=now();
        if(t2-earliest>50000000) continue;
        auto valid=[](const Image &v){return 100.*std::count_if(v.begin(),v.end(),[](auto x){return x!=0;})/v.size();};
        remap.push_back((t1-t0)/1e6);
        match.push_back((t2-t1)/1e6);
        age.push_back((t2-earliest)/1e6);
        coverage.push_back(valid(d));
        reverse.push_back(valid(reciprocal(image[1],image[0])));
    }
    printf("Fresh live pairs %zu\n",age.size());
    if(age.size()<10) return 8;
    if(preview){
        report("Dequeue to preview preparation ms",age);
        return 0;
    }
    report("Remap ms",remap);
    report("Match ms",match);
    report("Dequeue to disparity ms",age);
    report("Reciprocal coverage percent",coverage);
    report("Reverse disparity control percent",reverse);
}
