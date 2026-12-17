#pragma once
#include "panelmenu.h"

namespace framefix {
// Only physical controller lasers use shorter thresholds. The virtual
// pointer (mouse, gaze and hand rays) keeps Frametop's tap behavior.
inline panelmenu::TapLimits limits(bool controller) {
    if (controller) return {220, .008, .0175};
    return {};
}
}
