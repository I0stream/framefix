#pragma once
#include "panelmenu.h"

namespace framefix {
// Short mouse clicks remain menu taps. Leave room for a soft trigger pull
// on controllers, but start a deliberate sweep earlier.
inline panelmenu::TapLimits limits(bool pointer, bool handRay, bool controller) {
    if (pointer && !handRay) return {170, .008, .012};
    if (controller) return {400, .012, .035};
    return {};
}
}
