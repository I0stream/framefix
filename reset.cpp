// Observe only reset event types. Never consume the dashboard's own overlay queue.
#include <openvr.h>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <thread>
#include <unistd.h>
#include "screen-buttons.h"

const char *resetName(unsigned type) {
    switch (type) {
    case vr::VREvent_ResetDashboard: return "dashboard";
    case vr::VREvent_StandingZeroPoseReset: return "standing";
    case vr::VREvent_SeatedZeroPoseReset: return "seated";
    default: return nullptr;
    }
}

bool matches(const char *mode, unsigned type) {
    auto name = resetName(type);
    return name && !std::strcmp(mode, name);
}

int main(int argc, char **argv) {
    if (argc != 5) return 2;
    const char *mode = argv[1];
    if (!std::strcmp(mode, "test"))
        return !(matches("dashboard",506) && matches("standing",808) && matches("seated",804)
                 && !matches("probe",506) && !matches("standing",804)
                 && !matches("dashboard",vr::VREvent_DashboardActivated)
                 && !matches("standing",vr::VREvent_ChaperoneUniverseHasChanged));
    vr::EVRInitError err{};
    auto system = vr::VR_Init(&err, vr::VRApplication_Background);
    if (!system) {
        std::fprintf(stderr, "OpenVR unavailable (%d)\n", int(err));
        return 1;
    }
    using namespace std::chrono;
    if (!std::strcmp(mode,"controls")) {
        int result=controls(std::atoi(argv[4]),argv[2],argv[3]);
        vr::VR_Shutdown();
        return result;
    }
    const auto start = steady_clock::now();
    bool ready = false, seen = false;
    while (steady_clock::now() - start < seconds(62)) {
        vr::VREvent_t event{};
        while (system->PollNextEvent(&event, sizeof event)) {
            if (event.eventType == vr::VREvent_Quit) {
                system->AcknowledgeQuit_Exiting();
                vr::VR_Shutdown();
                return 0;
            }
            if (!ready || !resetName(event.eventType) || event.eventAgeSeconds > 1) continue;
            std::printf("Reset signal: %s\n", resetName(event.eventType));
            std::fflush(stdout);
            seen = true;
            if (matches(mode, event.eventType)) {
                vr::VR_Shutdown();
                execl(argv[2], argv[2], argv[3], "reset", nullptr);
                std::perror("screen-row");
                return 1;
            }
        }
        if (!ready && steady_clock::now() - start >= seconds(2)) {
            ready = true;
            std::puts("Ready for 60 seconds. Press SteamVR Reset Position once.");
            std::fflush(stdout);
        }
        std::this_thread::sleep_for(milliseconds(100));
    }
    vr::VR_Shutdown();
    if (!seen) std::puts("No reset signal received.");
    return std::strcmp(mode, "probe") != 0;
}
