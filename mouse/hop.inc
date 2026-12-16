    const auto movement=edgeMotion;
    edgeMotion={};
    const bool moved=movement.x || movement.y;
    const bool eligible=!dragging && !leftDown && !rightDown && !aimHeld && !carryTurn &&
        !fr.rayMode && !gazeOn && !inGame && !dashboardUp && !framePaused && pass.valid &&
        Length(anchor-pass.anchor)<.001 && fr.tnow-pass.at<std::chrono::milliseconds(180);
    if(!eligible || fr.tnow-edgeSeen>std::chrono::milliseconds(450)) edgeSource.clear();
    if(eligible && moved && !reuse){
        if(edge::panel(pass.key) && !pass.onEdge && !pass.occluded){
            edgeSource=pass.key;
            edgeSeen=fr.tnow;
            edgeStart={pass.yaw,pass.pitch};
        }
        const bool gap=t.onEdge || t.best>=1e8;
        if(!gap && t.key.rfind("frametop.controls.",0)!=0) edgeSource.clear();
        edge::Point delta{std::remainder(yaw-edgeStart.x,360.),pitch-edgeStart.y};
        if(gap && !edgeSource.empty() && visible[edgeSource] &&
           std::hypot(delta.x,delta.y)>.55 && delta.x*movement.x+delta.y*movement.y>0){
            edge::Search search{delta};
            auto ray=[&](edge::Point p){return Direction(yaw+p.x,pitch+p.y);};
            for(const auto &[name,h]:handles){
                if(name==edgeSource || !edge::panel(name) || !visible[name]) continue;
                vr::ETrackingUniverseOrigin origin;
                vr::HmdMatrix34_t matrix{};
                if(overlay->GetOverlayTransformAbsolute(h,&origin,&matrix)!=vr::VROverlayError_None ||
                   origin!=vr::TrackingUniverseStanding) continue;
                auto d=Normalize(Position(matrix)-anchor);
                edge::Point c{std::remainder(std::atan2(-d.x,-d.z)*180/M_PI-yaw,360.),
                              std::asin(std::clamp(d.y,-1.,1.))*180/M_PI-pitch};
                search.consider(name,c,[&](edge::Point p){
                    vr::VROverlayIntersectionResults_t r{};
                    return std::abs(pitch+p.y)<posemath::kPitchClampDeg && Cast(h,anchor,ray(p),&r);
                });
            }
            edgeSource.clear();
            if(!search.key.empty()){
                auto candidate=ray(search.target);
                auto hit=nearest(anchor,candidate);
                if(hit.key==search.key && nearest(fr.eye,Normalize(hit.point-fr.eye)).key==search.key){
                    yaw=std::remainder(yaw+search.target.x,360.);
                    pitch+=search.target.y;
                    dir=candidate;
                    FindTarget(false,dir,t);
                }
            }
        }
    }
