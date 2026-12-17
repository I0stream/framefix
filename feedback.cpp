// A transient non-interactive headset notification. No camera or desktop capture.
#include <openvr.h>
#include <cairo.h>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstring>
#include <thread>
#include <unistd.h>
#include <string>
#include <vector>

int main(int argc, char **argv) {
    if (argc!=3) return 2;
    constexpr int w=896,h=104;
    bool error=std::strcmp(argv[1],"error")==0;
    bool recording=std::strcmp(argv[1],"start")==0;
    std::vector<unsigned char> pixels(w*h*4);
    auto surface=cairo_image_surface_create_for_data(pixels.data(),CAIRO_FORMAT_ARGB32,w,h,4*w);
    auto cr=cairo_create(surface);
    cairo_set_source_rgb(cr,.05,.09,.15);
    cairo_rectangle(cr,0,0,w,h);
    cairo_fill(cr);
    if(error || recording) cairo_set_source_rgb(cr,1,.38,.32);
    else cairo_set_source_rgb(cr,.38,.92,.76);
    cairo_arc(cr,48,52,15,0,2*M_PI);
    cairo_fill(cr);
    cairo_select_font_face(cr,"sans",CAIRO_FONT_SLANT_NORMAL,CAIRO_FONT_WEIGHT_BOLD);
    cairo_set_font_size(cr,43);
    cairo_text_extents_t ext;
    cairo_text_extents(cr,argv[2],&ext);
    if(ext.width>785) cairo_set_font_size(cr,43*785/ext.width);
    cairo_set_source_rgb(cr,1,1,1);
    cairo_move_to(cr,90,67);
    cairo_show_text(cr,argv[2]);
    auto status=cairo_status(cr);
    cairo_destroy(cr);
    cairo_surface_flush(surface);
    cairo_surface_destroy(surface);
    if(status!=CAIRO_STATUS_SUCCESS) return 3;
    for(size_t i=0;i<pixels.size();i+=4) std::swap(pixels[i],pixels[i+2]);
    if(!std::strcmp(argv[1],"test")) return 0;

    vr::EVRInitError err;
    if(!vr::VR_Init(&err,vr::VRApplication_Background)) return 4;
    auto overlay=vr::VROverlay();
    vr::VROverlayHandle_t id{};
    auto key="framefix.feedback."+std::to_string(getpid());
    vr::HmdMatrix34_t pose={{{1,0,0,0},{0,1,0,-.20f},{0,0,1,-1.f}}};
    bool ok=overlay && !overlay->CreateOverlay(key.c_str(),"Framefix",&id) &&
        !overlay->SetOverlayWidthInMeters(id,.48f) &&
        !overlay->SetOverlayTransformTrackedDeviceRelative(id,vr::k_unTrackedDeviceIndex_Hmd,&pose) &&
        !overlay->SetOverlayRaw(id,pixels.data(),w,h,4) &&
        !overlay->ShowOverlay(id);
    if(ok) std::this_thread::sleep_for(std::chrono::milliseconds(1700));
    if(overlay && id) overlay->DestroyOverlay(id);
    vr::VR_Shutdown();
    return ok ? 0 : 5;
}
