// Exercise the same callbacks as the compositor with simulated panel state.
#include "windowprefs.h"
#include <cassert>
enum class Drag { None, Move };
struct Panel {
    bool visible=false, keepLevel=false;
    Drag drag=Drag::None;
    double curve=0;
};
std::map<int,Panel> g_screens;
std::map<int,std::string> g_tileKey;
bool tiled=false;
bool TileTiled(int){return tiled;}
void ToggleCurve(Panel &s){s.curve=s.curve>0?0:1;}
#include "windowprefs.inc"

int main(){
    auto &p=g_screens[1];
    g_tileKey[1]="app:test";
    RememberWindow(1,true,true);
    RememberWindow(1,false,true);
    RestoreWindow(1,g_tileKey[1]);
    RestoreCurves();
    assert(p.keepLevel && !p.curve);
    p.visible=true;
    tiled=true;
    RestoreCurves();
    assert(!p.curve);
    tiled=false;
    p.drag=Drag::Move;
    RestoreCurves();
    assert(!p.curve);
    p.drag=Drag::None;
    RestoreCurves();
    assert(p.curve && pendingCurves.empty());
    RememberWindow(1,true,false);
    RestoreWindow(1,g_tileKey[1]);
    RestoreCurves();
    assert(!p.curve && p.keepLevel);
    RestoreWindow(1,"app:other");
    assert(!p.keepLevel && pendingCurves.empty());
    puts("Window preference callbacks passed");
}
