#pragma once
#include "tilememory.h"
#include <cstdio>
#include <cstdlib>
#include <unistd.h>

namespace framefix {
// Two independent, optional choices. '-' leaves the layout's value alone.
struct WindowPrefs {
    dashtiles::Memory memory;
    std::string path;
    explicit WindowPrefs(std::string file): path(std::move(file)) {
        auto *f=std::fopen(path.c_str(),"r");
        if(!f) return;
        char buf[4096];
        std::string text;
        while(auto n=std::fread(buf,1,sizeof buf,f)){
            text.append(buf,n);
            if(text.size()>1024*1024) break;
        }
        if(!std::ferror(f) && text.size()<=1024*1024) memory.Load(text);
        std::fclose(f);
    }
    std::string read(const std::string &key) const {
        auto v=memory.Get(key);
        return v.size()==2 && v.find_first_not_of("-01")==std::string::npos ? v : "--";
    }
    bool save(const std::string &key,bool curve,bool on){
        if(key.empty() || path.empty()) return false;
        auto v=read(key);
        v[curve?1:0]=on?'1':'0';
        auto next=memory;
        if(!next.Set(key,v)) return true;
        auto text=next.Text(),tmp=path+".XXXXXX";
        int fd=mkstemp(tmp.data());
        if(fd<0) return false;
        bool ok=write(fd,text.data(),text.size())==ssize_t(text.size());
        if(close(fd)!=0 || !ok || rename(tmp.c_str(),path.c_str())!=0){
            unlink(tmp.c_str());
            return false;
        }
        memory=std::move(next);
        return true;
    }
};
}
