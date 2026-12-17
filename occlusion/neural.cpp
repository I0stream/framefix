#include "onnxruntime_c_api.h"
#include "scene.h"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <vector>

int main(int argc,char **argv){
    bool sceneOnly=argc==2 && std::string(argv[1])=="scene";
    if(argc>1 && !sceneOnly) return 1;
    depth::Scene scene;
    std::array<V3,2> eyes{{{-.032,0,0},{.032,0,0}}};
    depth::Window panel{{{0,0,-1.2},{1,0,0},{0,1,0},{0,0,1},1.6,.96},1.2,160,96,{}};
    auto a=OrtGetApiBase()->GetApi(ORT_API_VERSION);
    if(!a) return 1;
    auto check=[&](OrtStatus *s){
        if(s){fprintf(stderr,"%s\n",a->GetErrorMessage(s));std::exit(1);}
    };
    OrtEnv *env;
    OrtSessionOptions *opts;
    OrtSession *session;
    OrtAllocator *alloc;
    OrtMemoryInfo *mem;
    check(a->CreateEnv(ORT_LOGGING_LEVEL_ERROR,"depth",&env));
    check(a->CreateSessionOptions(&opts));
    check(a->SetIntraOpNumThreads(opts,2));
    check(a->CreateSession(env,"indoor.onnx",opts,&session));
    check(a->GetAllocatorWithDefaultOptions(&alloc));
    check(a->CreateCpuMemoryInfo(OrtArenaAllocator,OrtMemTypeDefault,&mem));
    char *input,*output;
    check(a->SessionGetInputName(session,0,alloc,&input));
    check(a->SessionGetOutputName(session,0,alloc,&output));
    const char *in[]={input}, *out[]={output};
    OrtTypeInfo *type;
    const OrtTensorTypeAndShapeInfo *info;
    check(a->SessionGetInputTypeInfo(session,0,&type));
    check(a->CastTypeInfoToTensorInfo(type,&info));
    int64_t dims[4];
    check(a->GetDimensions(info,dims,4));
    for(int size:{112,168,518}){
        if(sceneOnly ? size==518 : size==112) continue;
        if((dims[2]>0 && dims[2]!=size) || (dims[3]>0 && dims[3]!=size)) continue;
        int64_t shape[]={1,3,size,size};
        std::vector<float> image(3*size*size);
        for(size_t i=0;i<image.size();i++) image[i]=float(i%251)/64-2;
        OrtValue *x;
        check(a->CreateTensorWithDataAsOrtValue(mem,image.data(),image.size()*sizeof(float),shape,4,
              ONNX_TENSOR_ELEMENT_DATA_TYPE_FLOAT,&x));
        const OrtValue *inputs[]={x};
        std::vector<double> times;
        for(int i=0;i<=(sceneOnly?3:20);i++){
            OrtValue *y=nullptr;
            auto start=std::chrono::steady_clock::now();
            check(a->Run(session,nullptr,in,inputs,1,out,1,&y));
            if(i) times.push_back(std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count());
            OrtTensorTypeAndShapeInfo *result;
            check(a->GetTensorTypeAndShape(y,&result));
            size_t count;
            check(a->GetTensorShapeElementCount(result,&count));
            ONNXTensorElementDataType dtype;
            check(a->GetTensorElementType(result,&dtype));
            if(count!=size_t(size*size) || dtype!=ONNX_TENSOR_ELEMENT_DATA_TYPE_FLOAT) return 2;
            void *data;
            check(a->GetTensorMutableData(y,&data));
            for(size_t j=0;j<count;j++) if(!std::isfinite(static_cast<float*>(data)[j])) return 3;
            if(sceneOnly && i){
                // Synthetic pinhole intrinsics. The inference clock is a lower bound on age.
                depth::Capture c{{},{1,0,0},{0,-1,0},{0,0,-1},size*5./7,size*5./7,(size-1)*.5,(size-1)*.5};
                scene.update(c,static_cast<float*>(data),size,size);
                if(scene.points.empty()) return 4;
                double age=std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-start).count();
                scene.project(eyes,panel,age);
                printf("%d model to scene %.2f ms, %zu points, %s\n",size,age,scene.points.size(),
                       age>50?"expired":"within age budget");
            }
            a->ReleaseTensorTypeAndShapeInfo(result);
            a->ReleaseValue(y);
        }
        if(!sceneOnly){
            std::sort(times.begin(),times.end());
            printf("%d square CPU median %.2f ms p95 %.2f ms\n",size,(times[9]+times[10])/2,times[18]);
        }
        fflush(stdout);
        a->ReleaseValue(x);
    }
    a->ReleaseTypeInfo(type);
    alloc->Free(alloc,input);
    alloc->Free(alloc,output);
    a->ReleaseMemoryInfo(mem);
    a->ReleaseSession(session);
    a->ReleaseSessionOptions(opts);
    a->ReleaseEnv(env);
}
