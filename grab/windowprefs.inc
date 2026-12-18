// Included in ftvr, where the app/display keys become known.
static framefix::WindowPrefs &WindowSettings(){
    static const char *home=std::getenv("HOME");
    static framefix::WindowPrefs prefs(home && *home
        ? std::string(home)+"/.config/framefix-windows.txt" : "");
    return prefs;
}

static std::map<int,bool> pendingCurves;
void RememberWindow(int i, bool curve, bool on){
    if(curve){
        if(TileTiled(i)) return;
        pendingCurves.erase(i);
    }
    auto it=g_tileKey.find(i);
    if(it!=g_tileKey.end() && !WindowSettings().save(it->second,curve,on))
        std::fprintf(stderr,"Framefix could not save window preferences\n");
}

static void RestoreWindow(int i,const std::string &key){
    pendingCurves.erase(i);
    auto it=g_screens.find(i);
    if(it==g_screens.end()) return;
    auto v=WindowSettings().read(key);
    it->second.keepLevel=v[0]=='1';
    if(v[1]!='-') pendingCurves[i]=v[1]=='1';
}

// Wait for a visible, independent panel and a usable pose. Stock tiling
// retains its own arc. Stop applying as soon as the choice takes effect.
static void RestoreCurves(){
    for(auto it=pendingCurves.begin();it!=pendingCurves.end();){
        auto found=g_screens.find(it->first);
        if(found==g_screens.end()){ it=pendingCurves.erase(it); continue; }
        auto &s=found->second;
        if(!s.visible || TileTiled(it->first) || s.drag!=Drag::None){ ++it; continue; }
        if((s.curve>0)!=it->second) ToggleCurve(s);
        if((s.curve>0)==it->second) it=pendingCurves.erase(it);
        else ++it;
    }
}
