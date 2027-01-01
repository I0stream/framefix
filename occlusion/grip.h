#pragma once
#include "handcut.h"

// Synthetic right hand at the lower edge of a window, in standing metres.
inline handcut::Hand grip(){
    handcut::Hand h{};
    h.right=h.hasElbow=h.stereo=h.fit=true;
    h.confidence=1;  // Current tracker infers the elbow and reports zero elbow confidence.
    h.p[0][1]=.04f;
    h.elbow[1]=-.22f;
    h.elbow[2]=h.p[0][2]=-.60f;
    for(int finger=0;finger<5;finger++) for(int j=0;j<4;j++){
        auto &p=h.p[1+4*finger+j];
        p[0]=(finger-2)*.018f;
        p[1]=.12f+.018f*(j<2?j:3-j);
        p[2]=-.60f-.014f*j;
    }
    return h;
}
