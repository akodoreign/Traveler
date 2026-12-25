// The cloth bones of a skirt: eight columns round the hips, two bones each (hip to knee, knee to ankle). One table for the
// motions (cloth_motion.cpp) and for the garments that hang on them (garment_fit.cpp).
#pragma once
#include <cmath>
#include <string>
namespace skirt {
static const int COLS = 8; static const float ANGLE[COLS] = {0, 36, 90, 144, 180, 216, 270, 324};            // degrees from the front (+x) to the F side (+z)
static const float TOP = 57, KNEE = 31, HEM = 5;                                                               // heights of the joints
static const float DEEP[3] = {9.2f, 10.6f, 12.6f}, WIDE[3] = {12.6f, 13.8f, 15.6f};                            // half depth and width at the joints
static void joint(int col, int row, float* p) { float a = ANGLE[col] * 3.14159265f / 180; p[0] = DEEP[row] * std::cos(a); p[1] = row == 0 ? TOP : row == 1 ? KNEE : HEM; p[2] = WIDE[row] * std::sin(a); }
static std::string name(int col, int seg) { return "skirt" + std::to_string(col) + (seg ? "b" : "a"); }
// which two columns a point hangs between, and how far it is towards the second
static void between(float x, float z, float y, int& a, int& b, float& t) { float k = y > KNEE ? (TOP - y) / (TOP - KNEE) : 1 + (KNEE - y) / (KNEE - HEM); k = k < 0 ? 0 : k > 2 ? 2 : k; int r = k < 1 ? 0 : 1; float f = k - r, dp = DEEP[r] + (DEEP[r + 1] - DEEP[r]) * f, wd = WIDE[r] + (WIDE[r + 1] - WIDE[r]) * f;
    float g = std::atan2(z / wd, x / dp) * 57.29578f; if (g < 0) g += 360; for (a = COLS - 1; a > 0 && ANGLE[a] > g; a--) {} b = (a + 1) % COLS; float hi = b ? ANGLE[b] : 360; t = (g - ANGLE[a]) / (hi - ANGLE[a]); }
}
