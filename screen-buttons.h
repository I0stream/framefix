#pragma once
#include <array>
#include <cmath>
#include <string>
#include <sys/wait.h>

struct ScreenButton {
    vr::VROverlayHandle_t id{}, screen{};
    bool shown = false;

    bool create(int n, bool add) {
        auto ov = vr::VROverlay();
        std::array<unsigned char,64*64*4> pixels{};
        for (int i=0; i<4096; ++i) {
            int x=i%64-32, y=i/64-32;
            if (x*x+y*y>31*31) continue;
            bool ink = add ? (std::min(abs(x),abs(y))<=2 && std::max(abs(x),abs(y))<=17)
                           : (abs(abs(x)-abs(y))<=3 && abs(x)+abs(y)<=24);
            auto p=pixels.data()+4*i;
            p[0]=ink?255:add?10:160;
            p[1]=ink?255:add?115:46;
            p[2]=ink?255:add?111:62;
            p[3]=255;
        }
        auto key="framefix.screen.button."+std::to_string(n);
        return !ov->CreateOverlay(key.c_str(),add?"Add screen":"Hide screen",&id)
            && !ov->SetOverlayWidthInMeters(id,.09f)
            && !ov->SetOverlayInputMethod(id,vr::VROverlayInputMethod_Mouse)
            && !ov->SetOverlayFlag(id,vr::VROverlayFlags_MakeOverlaysInteractiveIfVisible,true)
            && !ov->SetOverlayRaw(id,pixels.data(),64,64,4);
    }

    bool update(bool enabled) {
        auto ov=vr::VROverlay();
        vr::HmdMatrix34_t pose{};
        vr::HmdVector2_t corner{};
        bool visible=enabled && screen && ov->IsOverlayVisible(screen)
            && !ov->GetOverlayMouseScale(screen,&corner)
            && corner.v[0]>0 && corner.v[1]>0
            && !ov->GetTransformForOverlayCoordinates(screen,vr::TrackingUniverseStanding,corner,&pose);
        if (visible) {
            // Just above and to the right of the top corner, clear of neighbouring panels.
            for (auto &row:pose.m) row[3]+=.065f*(row[0]+row[1]);
            visible=!ov->SetOverlayTransformAbsolute(id,vr::TrackingUniverseStanding,&pose);
        }
        if (visible && !shown) visible=!ov->ShowOverlay(id);
        if (!visible && shown) ov->HideOverlay(id);
        vr::VREvent_t ev{};
        bool clicked=false;
        while (ov->PollNextOverlayEvent(id,&ev,sizeof ev))
            if (shown && visible && ev.eventType==vr::VREvent_MouseButtonDown &&
                ev.data.mouse.button==vr::VRMouseButton_Left && ev.eventAgeSeconds<.4f) clicked=true;
        shown=visible;
        return clicked;
    }
};

inline int controls(int mainScreen, const char *script, const char *root) {
    auto ov=vr::VROverlay();
    if (!ov || mainScreen<1 || mainScreen>3) return 1;
    ScreenButton buttons[3];
    for (int i=0;i<3;++i)
        if (!buttons[i].create(i+1,i+1==mainScreen)) return 1;
    int tick=0, cooldown=0;
    for (;;) {
        vr::VREvent_t ev{};
        while (vr::VRSystem()->PollNextEvent(&ev,sizeof ev))
            if (ev.eventType==vr::VREvent_Quit) {
                vr::VRSystem()->AcknowledgeQuit_Exiting();
                return 0;
            }
        bool spare=false;
        for (int i=0;i<3;++i) {
            auto &b=buttons[i];
            if (tick%20==0) {
                auto key="frametop.screen."+std::to_string(i+1);
                if (ov->FindOverlay(key.c_str(),&b.screen)) b.screen=0;
            }
            if (i+1!=mainScreen && b.screen && !ov->IsOverlayVisible(b.screen)) spare=true;
        }
        for (int i=0;i<3;++i) {
            bool add=i+1==mainScreen;
            if (!buttons[i].update(!add || spare) || cooldown) continue;
            auto action=add?std::string("add"):std::to_string(i+1);
            auto pid=fork();
            if (!pid) {
                execl(script,script,root,action.c_str(),nullptr);
                _exit(127);
            }
            if (pid>0) waitpid(pid,nullptr,0);
            cooldown=10;
        }
        if (cooldown) --cooldown;
        ++tick;
        std::this_thread::sleep_for(std::chrono::milliseconds(50));
    }
}
