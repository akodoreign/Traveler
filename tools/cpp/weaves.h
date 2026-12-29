// Japanese weaves as formulas: 0 ground .. 1 figure, on a seamless 512 x 512 tile.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <string>
#include <vector>
#include <functional>
static const int WEAVE = 512; static const float PI = 3.14159265f;
static float cell(float a, float n) { a = std::fmod(a, n); return a < 0 ? a + n : a; }
static float grain(int x, int y) { uint32_t h = (x & (WEAVE - 1)) * 374761393u + (y & (WEAVE - 1)) * 668265263u; h = (h ^ (h >> 13)) * 1274126177u; return ((h ^ (h >> 16)) & 65535) / 65535.f; }
static float seg(float px, float py, float ax, float ay, float bx, float by) { float dx = bx - ax, dy = by - ay, t = std::clamp(((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy), 0.f, 1.f); return std::hypot(px - ax - t * dx, py - ay - t * dy); }
static float line(float d, float w) { return std::clamp(w - d + .5f, 0.f, 1.f); }
// distance to the nearest of a hexagon lattice's figures: f gets the offset from the nearest centre
static float hexes(float x, float y, float w, float h, const std::function<float(float, float)>& f) {
    float best = 1e9f;
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) for (int o = 0; o < 2; o++) {
        float cx = (std::floor(x / w) + i + o * .5f) * w, cy = (std::floor(y / h) + j + o * .5f) * h; best = std::min(best, f(x - cx, y - cy));
    }
    return best;
}
typedef std::function<float(float, float)> Pat;
static const std::vector<std::pair<std::string, Pat>>& weaves() {
    static const std::vector<std::pair<std::string, Pat>> all = {
        {"twill", [](float, float) { return 0.f; }},
        {"hemp", [](float x, float y) { return grain((int)x / 2, (int)y / 7) * .55f; }},
        {"asanoha", [](float x, float y) {                  // hemp leaf: hexagon spokes and the inner rhombs
            float w = 128, h = 256;
            return line(hexes(x, y, w, h, [](float a, float b) { float d = 1e9f, r = 74; for (int k = 0; k < 6; k++) { float t = k * PI / 3 + PI / 6, u = t + PI / 3, c = r * std::cos(t), s = r * std::sin(t) * 1.155f, e = r * std::cos(u), g = r * std::sin(u) * 1.155f, mx = (c + e) / 3, my = (s + g) / 3; d = std::min({d, seg(a, b, 0, 0, c, s), seg(a, b, 0, 0, mx, my), seg(a, b, c, s, mx, my), seg(a, b, e, g, mx, my)}); } return d; }), 2.2f); }},
        {"seigaiha", [](float x, float y) {                 // waves: overlapping fans, the lower row in front
            const float R = 64, row = 32; int j0 = (int)std::floor(y / row); float out = 0;
            for (int j = j0 + 2; j >= j0 - 1; j--) { float cy = j * row, off = (j & 1) ? R : 0, cx = std::round((x - off) / (2 * R)) * 2 * R + off, d = std::hypot(x - cx, y - cy); if (d < R && y <= cy) { float q = cell(d, 16); out = line(std::min(std::fabs(q - 15), std::fabs(q + 1)), 2.6f); break; } }
            return out; }},
        {"kikko", [](float x, float y) {                    // tortoiseshell with a small heart
            float w = 85.3333f, h = 128; auto hex = [](float a, float b) { a = std::fabs(a); b = std::fabs(b) * 1.1547f; return std::max(a, a * .5f + b * .866f); };
            float d = hexes(x, y, w, h, hex); return std::max(line(std::fabs(d - 41), 2.4f), line(std::fabs(d - 14), 2.f)); }},
        {"shippo", [](float x, float y) { float r = 32, d = 1e9f; for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) for (int o = 0; o < 2; o++) d = std::min(d, std::fabs(std::hypot(x - (std::floor(x / 64) + i + o * .5f) * 64, y - (std::floor(y / 64) + j + o * .5f) * 64) - r)); return line(d, 2.f); }},
        {"stripe", [](float x, float) { float q = cell(x, 64); return std::max(line(std::fabs(q - 20), 5.f), line(std::fabs(q - 40), 1.6f)); }},
        {"check", [](float x, float y) { bool a = cell(x, 64) < 32, b = cell(y, 64) < 32; return a != b ? .75f : 0.f; }},
        {"komon", [](float x, float y) {                    // small five-petalled blossoms, staggered
            return hexes(x, y, 64, 128, [](float a, float b) { float t = std::atan2(b, a), r = std::hypot(a, b), petal = 10 + 5 * std::fabs(std::cos(t * 2.5f)); return r < 3 ? 1.f : r < petal ? 0.f : 1.f; }) < .5f ? 1.f : 0.f; }},
        {"leather", [](float x, float y) { float a = 0; for (int k = 0; k < 4; k++) { int c = 4 << k; float u = x / c, v = y / c; int i = (int)u, j = (int)v; u -= i; v -= j; int n = WEAVE / c; auto g = [&](int p, int q) { return grain((p % n) * 7 + k * 31, (q % n) * 13 + k * 17); }; a += ((g(i, j) * (1 - u) + g(i + 1, j) * u) * (1 - v) + (g(i, j + 1) * (1 - u) + g(i + 1, j + 1) * u) * v) * .25f; } return a; }},
    };
    return all;
}
