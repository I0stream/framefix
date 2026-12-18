#pragma once
#include "alignment.h"
#include <openvr.h>
#include <QApplication>
#include <QImage>
#include <QLabel>
#include <QPainter>
#include <memory>

namespace alignment {
// Local diagnostic window only. No overlays, image export or depth submission.
struct Preview {
    QLabel window;
    Camera cameras[2][2];
    double distance;
    vr::IVRSystem *system=nullptr;
    bool init(double metres){
        if(!(metres>.1 && metres<10)) return false;
        distance=metres;
        std::map<std::string,Camera> rig;
        std::string error;
        for(int crop=0;crop<2;crop++){
            if(!load_color_calibration(rig,"left","right",crop,2,error)) return false;
            for(int i=0;i<2;i++){
                auto &c=cameras[crop][i]=rig.at(i?"right":"left");
                // camd decimates at (2x,2y), not the centre of a 2x2 bin.
                c.cx+=.25;
                c.cy+=.25;
            }
        }
        vr::EVRInitError err;
        system=vr::VR_Init(&err,vr::VRApplication_Background);
        if(!system) return false;
        window.setWindowTitle(QString("Alignment at %1 m    Left eye                         Right eye").arg(distance));
        window.setText("Waiting for stereo input");
        window.show();
        return true;
    }
    ~Preview(){ if(system) vr::VR_Shutdown(); }
    Eye view(vr::EVREye e){
        auto t=system->GetEyeToHeadTransform(e);
        auto col=[&](int i)->V3{return {t.m[0][i],t.m[1][i],t.m[2][i]};};
        float l,r,top,bottom;
        system->GetProjectionRaw(e,&l,&r,&top,&bottom);
        return {col(3),col(0),col(1)*-1,col(2)*-1,l,top,(r-l)/width,(bottom-top)/height};
    }
    void draw(const Pixels *raw){
        QPixmap canvas(640,4*162);
        canvas.fill(Qt::black);
        QPainter p(&canvas);
        p.setPen(Qt::white);
        for(int e=0;e<2;e++){
            auto eye=view(e?vr::Eye_Right:vr::Eye_Left);
            for(int row=0;row<4;row++){
                int crop=1-row/2,swap=row%2;
                auto result=compare(cameras[crop],raw,swap,eye,distance);
                int x=e*320,y=row*162;
                QImage im(result.rgb.data(),width,height,width*3,QImage::Format_RGB888);
                p.drawImage(QRect(x+40,y,240,144),im);
                p.drawText(x+4,y+158,QString("%1  %2  %3  %4")
                    .arg(e?"R":"L").arg(crop?"crop":"no crop").arg(swap?"3/0":"0/3")
                    .arg(result.usable?QString::number(result.correlation,'f',3):"insufficient texture"));
            }
        }
        p.end();
        window.setPixmap(canvas);
        window.adjustSize();
    }
};
}
