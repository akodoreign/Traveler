// Sculpts real hands for the people's bodies: palm, five jointed fingers, knuckles, nails, tendons and a forearm that runs
// up into the sleeve, as one smooth surface (signed distances -> surface nets), tied to the finger bones.
//   hand_forge BONES.txt IN.mdl OUT.mdl SURFACE WIDTH GRID
// BONES.txt (tools/hand_forge.py): NAME x y z of every bone of the resting figure. SURFACE: number of the old hands' surface.
// WIDTH: 1 = a man's hands, .88 = a woman's. GRID: distance between points (.2).
// The resting hand hangs: fingers down (-y), thumb to the front (+x), palm to the body (+z for the N hand, -z for F).
// Build: tools/cpp/build.bat
#include "mesh.h"
struct Hand {
    int side; float k; std::map<std::string, V3> b; std::string s;                   // side +1: palm looks to +z
    V3 wrist, knuckle[4], mid[4], last[4], tip[4], t0, t1, t2, tip5; vector<std::array<float, 5>> arm;    // y, cx, cz, rx, rz
    V3 back(float x) const { return {0, 0, -x * side}; }
};
static float smin(float a, float b, float k) { float h = std::max(k - std::fabs(a - b), 0.f) / k; return std::min(a, b) - h * h * h * k / 6; }
static float cone(V3 p, V3 a, V3 b, float r1, float r2) {                             // a capsule with two radii
    V3 d = b - a; float l2 = dot(d, d), t = clampf(dot(p - a, d) / l2, 0, 1); return len(p - (a + d * t)) - (r1 + (r2 - r1) * t);
}
static float ball(V3 p, V3 c, V3 r) { V3 q{(p.x - c.x) / r.x, (p.y - c.y) / r.y, (p.z - c.z) / r.z}; float l = len(q); V3 g{q.x / r.x, q.y / r.y, q.z / r.z}; return l < 1e-5f ? -std::min({r.x, r.y, r.z}) : l * (l - 1) / std::max(len(g), 1e-6f); }
static const float FR[4][4] = {{.535f, .495f, .445f, .385f}, {.55f, .505f, .455f, .395f}, {.525f, .48f, .43f, .375f}, {.465f, .42f, .375f, .325f}};
static float finger(const Hand& h, int i, V3 p) {
    float k = h.k; V3 dor = h.back(1); const float* r = FR[i];
    float d = cone(p, h.knuckle[i], h.mid[i], r[0] * k, r[1] * .94f * k);
    d = smin(d, cone(p, h.mid[i], h.last[i], r[1] * k, r[2] * .95f * k), .10f);
    d = smin(d, cone(p, h.last[i], h.tip[i], r[2] * k, r[3] * k), .09f);
    d = smin(d, len(p - (h.mid[i] + dor * (.07f * k))) - r[1] * .985f * k, .2f);       // the joints stand out on the back
    d = smin(d, len(p - (h.last[i] + dor * (.05f * k))) - r[2] * .985f * k, .16f);
    V3 pad = (h.last[i] * .25f + h.tip[i] * .75f) - dor * (.10f * k); d = smin(d, len(p - pad) - r[3] * 1.02f * k, .14f);   // the soft tip
    V3 belly = (h.knuckle[i] * .45f + h.mid[i] * .55f) - dor * (.13f * k); d = smin(d, len(p - belly) - r[1] * .97f * k, .3f);
    return d;
}
static float thumb(const Hand& h, V3 p) {
    float k = h.k; float d = cone(p, h.t0, h.t1, .70f * k, .56f * k); d = smin(d, cone(p, h.t1, h.t2, .55f * k, .47f * k), .15f);
    d = smin(d, cone(p, h.t2, h.tip5, .475f * k, .37f * k), .12f); d = smin(d, len(p - h.t2) - .505f * k, .14f); return d;
}
static float palm(const Hand& h, V3 p) {
    float k = h.k, d = 1e9f; V3 dor = h.back(1); static const float cx[4] = {.62f, .22f, -.22f, -.62f};
    for (int i = 0; i < 4; i++) { V3 c = h.wrist + V3{cx[i] * k, -.55f, 0}; d = smin(d, cone(p, c, h.knuckle[i] - dor * (.06f * k), .76f * k, FR[i][0] * 1.12f * k), .9f); }
    d = smin(d, ball(p, (h.t0 + h.t1) * .5f + (h.wrist - h.t0) * .12f - dor * (.12f * k), {.95f * k, 1.55f, .78f * k}), .55f);           // the ball of the thumb
    d = smin(d, ball(p, h.wrist * .45f + h.knuckle[3] * .55f - dor * (.30f * k), {.62f * k, 1.65f, .62f * k}), .5f);                   // the other heel
    V3 hollow = (h.knuckle[1] + h.knuckle[2]) * .27f + h.wrist * .46f - dor * (1.55f * k); d = -smin(-d, len(p - hollow) - .92f * k, .35f);  // the hollow of the palm
    for (int i = 0; i < 4; i++) d = smin(d, len(p - (h.knuckle[i] + dor * (.16f * k))) - FR[i][0] * .86f * k, .35f);                   // knuckles
    for (int i = 0; i < 4; i++) d = smin(d, cone(p, h.wrist + V3{cx[i] * .7f * k, -.4f, 0} + dor * (.60f * k), h.knuckle[i] + dor * (.42f * k), .06f, .08f), .42f);     // tendons
    return d;
}
static float fore(const Hand& h, V3 p) {
    auto& a = h.arm; float y = clampf(p.y, a.front()[0], a.back()[0]); size_t i = 0; while (i + 2 < a.size() && a[i + 1][0] < y) i++;
    float t = (y - a[i][0]) / (a[i + 1][0] - a[i][0]); t = clampf(t, 0, 1); t = t * t * (3 - 2 * t); auto at = [&](int k) { return a[i][k] + (a[i + 1][k] - a[i][k]) * t; };
    float qx = (p.x - at(1)) / at(3), qz = (p.z - at(2)) / at(4), l = std::sqrt(qx * qx + qz * qz), side = (l - 1) * std::min(at(3), at(4));
    float cap = std::max(a.front()[0] - p.y, p.y - a.back()[0]); return cap > 0 ? std::sqrt(cap * cap + std::max(side, 0.f) * std::max(side, 0.f)) : side;
}
static float shape(const Hand& h, V3 p) {
    float f = 1e9f; for (int i = 0; i < 4; i++) f = std::min(f, finger(h, i, p));
    float d = smin(palm(h, p), f, .34f); d = smin(d, thumb(h, p), .42f); return smin(d, fore(h, p), .9f);
}
static V3 slope(const Hand& h, V3 p, float e = .02f) { return unit({shape(h, p + V3{e, 0, 0}) - shape(h, p - V3{e, 0, 0}), shape(h, p + V3{0, e, 0}) - shape(h, p - V3{0, e, 0}), shape(h, p + V3{0, 0, e}) - shape(h, p - V3{0, 0, e})}); }

static Hand measure(const Mesh& m, const std::map<std::string, V3>& bone, const std::string& s, float width) {
    Hand h; h.s = s; h.side = s == "N" ? 1 : -1; h.k = width; auto at = [&](const std::string& n) { return bone.at(n); };
    h.wrist = at("hand" + s); const char* F[4] = {"index", "middle", "ring", "little"}; static const float tipLen[4] = {1.32f, 1.42f, 1.36f, 1.12f};
    for (int i = 0; i < 4; i++) { h.knuckle[i] = at(F[i] + s + "1"); h.mid[i] = at(F[i] + s + "2"); h.last[i] = at(F[i] + s + "3"); h.tip[i] = h.last[i] + unit(h.last[i] - h.mid[i]) * (tipLen[i] * (.6f + .4f * width)); }
    h.t1 = at("thumb" + s + "1"); h.t2 = at("thumb" + s + "2"); h.t0 = h.wrist * .68f + h.t1 * .32f + h.back(-.35f); h.tip5 = h.t2 + unit(h.t2 - h.t1) * 1.5f;
    // the old arm says how thick this one is
    int b = -1; for (size_t i = 0; i < m.bones.size(); i++) if (m.bones[i] == "fore" + s) b = (int)i;
    h.arm.push_back({h.wrist.y - .5f, h.wrist.x, h.wrist.z, 1.28f * width, .80f * width}); h.arm.push_back({h.wrist.y + 1.2f, h.wrist.x, h.wrist.z, 1.20f * width, .88f * width});
    V3 elbow = at("fore" + s), dir = (elbow - h.wrist) * (1 / (elbow.y - h.wrist.y));
    for (float y = h.wrist.y + 3; y < h.wrist.y + 5.f; y += 1.1f) { float lo[2] = {1e9f, 1e9f}, hi[2] = {-1e9f, -1e9f}; int n = 0;
        for (auto i : m.s[0].idx) { auto& v = m.v[i]; float w = 0; for (auto& q : v.w) if (q.first == b) w += q.second; if (w < .8f || std::fabs(v.p.y - y) > 1.3f) continue; n++; lo[0] = std::min(lo[0], v.p.x); hi[0] = std::max(hi[0], v.p.x); lo[1] = std::min(lo[1], v.p.z); hi[1] = std::max(hi[1], v.p.z); }
        V3 c = h.wrist + dir * (y - h.wrist.y); float t = (y - h.wrist.y) / 9, wantX = (1.22f + .55f * t) * width, wantZ = (.95f + .60f * t) * width;
        if (n > 20) { wantX = std::min(wantX, (hi[0] - lo[0]) * .46f); wantZ = std::min(wantZ, (hi[1] - lo[1]) * .46f); } h.arm.push_back({y, c.x, c.z, wantX, wantZ}); }
    return h;
}
static void grow(Mesh& m, const Hand& h, float g, Surface& out) {
    V3 lo{h.wrist.x - 4.2f, h.tip[1].y - 1, h.wrist.z - 3.4f}, hi{h.wrist.x + 4.2f, h.arm.back()[0] + .6f, h.wrist.z + 3.4f}; int nx = (int)((hi.x - lo.x) / g) + 2, ny = (int)((hi.y - lo.y) / g) + 2, nz = (int)((hi.z - lo.z) / g) + 2;
    vector<float> v((size_t)nx * ny * nz); auto id = [&](int x, int y, int z) { return ((size_t)z * ny + y) * nx + x; };
    { vector<std::thread> t; for (int k = 0; k < 6; k++) t.emplace_back([&, k] { for (int z = k; z < nz; z += 6) for (int y = 0; y < ny; y++) for (int x = 0; x < nx; x++) v[id(x, y, z)] = shape(h, lo + V3{x * g, y * g, z * g}); }); for (auto& q : t) q.join(); }
    vector<int> cell((size_t)nx * ny * nz, -1); std::map<std::string, int> name; for (size_t i = 0; i < m.bones.size(); i++) name[m.bones[i]] = (int)i;
    auto bone = [&](const std::string& n) { auto [it, fresh] = name.insert({n, (int)m.bones.size()}); if (fresh) m.bones.push_back(n); return it->second; };
    const char* F[4] = {"index", "middle", "ring", "little"}; const int hand = bone("hand" + h.s), arm = bone("fore" + h.s); int fb[4][3], tb[2] = {bone("thumb" + h.s + "1"), bone("thumb" + h.s + "2")}; for (int i = 0; i < 4; i++) for (int j = 0; j < 3; j++) fb[i][j] = bone(F[i] + h.s + std::to_string(j + 1));
    auto ramp = [](float x) { x = clampf(x, 0, 1); return x * x * (3 - 2 * x); };
    for (int z = 0; z + 1 < nz; z++) for (int y = 0; y + 1 < ny; y++) for (int x = 0; x + 1 < nx; x++) {
        V3 sum; int n = 0; float c[8]; for (int i = 0; i < 8; i++) c[i] = v[id(x + (i & 1), y + (i >> 1 & 1), z + (i >> 2 & 1))];
        for (int i = 0; i < 8; i++) for (int a = 0; a < 3; a++) { int j = i | 1 << a; if (j == i || (c[i] < 0) == (c[j] < 0)) continue; float t = c[i] / (c[i] - c[j]); V3 p{(float)(i & 1), (float)(i >> 1 & 1), (float)(i >> 2 & 1)}; (a == 0 ? p.x : a == 1 ? p.y : p.z) = t; sum = sum + p; n++; }
        if (!n) continue;
        V3 p = lo + (V3{(float)x, (float)y, (float)z} + sum * (1.f / n)) * g; for (int i = 0; i < 4; i++) p = p - slope(h, p) * (shape(h, p) * .8f);
        Vert q; q.p = p; q.n = slope(h, p, .035f);
        // who moves it: the nearest finger, joint by joint; the palm; the forearm
        float best = 1e9f; int f = 0; for (int i = 0; i < 4; i++) { float d = finger(h, i, p); if (d < best) best = d, f = i; } float dt = thumb(h, p), dp = palm(h, p);
        std::map<int, float> w; float left = 1; ArmShare as = armShare(p, 1, true); float hd = p.y > h.wrist.y + 2 ? 0 : as.hand + (p.y < 60.7f ? 1 - as.hand : 0); w[arm] = as.fore * (1 - hd) / std::max(1e-6f, as.fore + as.hand + as.upper) + 0; if (p.y > h.wrist.y + 2) w[arm] = as.fore, w[bone("upper" + h.s)] = as.upper; else w[arm] = 1 - hd; left = hd;
        auto along = [&](V3 a, V3 b) { return dot(p - a, unit(b - a)); };
        if (dt < std::min(best, dp) + .25f && p.y < h.wrist.y - .2f) {
            float s1 = ramp((along(h.t1, h.t2) + 1.0f) / 1.5f), s2 = ramp((along(h.t2, h.tip5) + .3f) / .6f), share = ramp((std::min(best, dp) + .25f - dt) / .35f); s1 *= share; w[tb[1]] += left * s1 * s2; w[tb[0]] += left * s1 * (1 - s2); left *= 1 - s1;
        } else {
            float s1 = ramp((along(h.knuckle[f], h.mid[f]) + .45f) / .8f), s2 = ramp((along(h.mid[f], h.last[f]) + .28f) / .56f), s3 = ramp((along(h.last[f], h.tip[f]) + .24f) / .48f);
            w[fb[f][2]] += left * s1 * s2 * s3; w[fb[f][1]] += left * s1 * s2 * (1 - s3); w[fb[f][0]] += left * s1 * (1 - s2); left *= 1 - s1;
        }
        w[hand] += left; vector<std::pair<float, int>> o; for (auto& [b, s] : w) if (s > .003f) o.push_back({s, b}); std::sort(o.rbegin(), o.rend()); if (o.size() > 4) o.resize(4); float s = 0; for (auto& a : o) s += a.first; for (size_t i = 0; i < o.size(); i++) q.w[i] = {o[i].second, o[i].first / s};
        // painted light: hollows between the fingers, creases at the joints, warm knuckles and tips, pale nails
        float open = 1; for (float r : {.25f, .5f, .9f}) open = std::min(open, clampf(.42f + .58f * shape(h, p + q.n * r) / r, 0, 1)); float light = .60f + .40f * open; V3 dor = h.back(1); bool behind = dot(q.n, dor) > 0; float red = 0;
        V3 J[8]; for (int i = 0; i < 4; i++) J[i * 2] = h.mid[i], J[i * 2 + 1] = h.last[i]; for (int i = 0; i < 8; i++) { V3 d = p - J[i]; if (len(d) > .8f) continue; float y0 = d.y; if (behind) { for (float o1 : {-.13f, 0.f, .13f}) light -= .07f * std::exp(-(y0 - o1) * (y0 - o1) / .0022f) * ramp(dot(q.n, dor) * 1.6f); red = std::max(red, .5f * std::exp(-dot(d, d) / .25f)); } else light -= .16f * std::exp(-y0 * y0 / .004f); }
        for (int i = 0; i < 4; i++) { V3 d = p - h.knuckle[i]; if (behind) red = std::max(red, .55f * std::exp(-dot(d, d) / .5f)); else light -= .12f * std::exp(-(d.y + .55f) * (d.y + .55f) / .006f) * (std::fabs(d.x) < .6f); red = std::max(red, .6f * std::exp(-dot(p - h.tip[i], p - h.tip[i]) / .22f)); }
        if (!behind) { V3 a = h.wrist + V3{.35f, -1.4f, 0}, b2 = h.knuckle[0] + V3{.3f, 1.05f, 0}, c1 = h.knuckle[3] + V3{-.2f, .75f, 0}, c2 = h.knuckle[0] + V3{-.35f, .35f, 0}, e1 = h.knuckle[3] + V3{0, 1.45f, 0}; auto line = [&](V3 s1, V3 e, float bend) { V3 d = e - s1; float t = clampf(((p.x - s1.x) * d.x + (p.y - s1.y) * d.y) / (d.x * d.x + d.y * d.y), 0, 1); float cx = s1.x + d.x * t + bend * std::sin(t * 3.14159f), cy = s1.y + d.y * t; float r2 = (p.x - cx) * (p.x - cx) + (p.y - cy) * (p.y - cy); return .16f * std::exp(-r2 / .0045f); }; light -= line(a, b2, -.55f) + line(c1, c2, 0) + line(e1, b2, 0); }
        float nail = 0; for (int i = 0; i < 5; i++) { V3 a = i < 4 ? h.last[i] : h.t2, e = i < 4 ? h.tip[i] : h.tip5, u = unit(e - a); float l = len(e - a), t = dot(p - a, u) / l; V3 out1 = i < 4 ? dor : unit(cross(u, V3{0, 0, 1}) * -1.f, {1, 0, 0}); if (i == 4) out1 = unit(V3{.75f, .1f, -.55f * h.side}); float r = (i < 4 ? FR[i][3] : .37f) * h.k; V3 off = p - (a + u * (t * l)); float side1 = len(off - out1 * dot(off, out1)); if (dot(q.n, out1) > .35f && t > .45f && t < 1.22f && side1 < r * .80f) { float edge = std::min({(t - .45f) * l, (1.22f - t) * l, r * .80f - side1}); nail = ramp(edge / .10f); if (edge < .09f) light -= .10f; } }
        q.c[0] = clampf(light * (1 + .02f * red) + nail * .06f, 0, 1); q.c[1] = clampf(light * (1 - .13f * red) + nail * .03f, 0, 1); q.c[2] = clampf(light * (1 - .11f * red) + nail * .05f, 0, 1); q.uv[0] = p.x * .1f; q.uv[1] = p.y * .1f;
        cell[id(x, y, z)] = (int)m.v.size(); m.v.push_back(q);
    }
    auto quad = [&](int a, int b, int c, int d) { if (a < 0 || b < 0 || c < 0 || d < 0) return; uint32_t q[4] = {(uint32_t)a, (uint32_t)b, (uint32_t)c, (uint32_t)d}; V3 n = m.v[a].n + m.v[b].n + m.v[c].n + m.v[d].n; if (dot(cross(m.v[b].p - m.v[a].p, m.v[c].p - m.v[a].p) + cross(m.v[c].p - m.v[a].p, m.v[d].p - m.v[a].p), n) < 0) std::swap(q[1], q[3]); bool other = len(m.v[q[0]].p - m.v[q[2]].p) > len(m.v[q[1]].p - m.v[q[3]].p); if (other) out.idx.insert(out.idx.end(), {q[0], q[1], q[3], q[1], q[2], q[3]}); else out.idx.insert(out.idx.end(), {q[0], q[1], q[2], q[0], q[2], q[3]}); };
    for (int z = 1; z + 1 < nz; z++) for (int y = 1; y + 1 < ny; y++) for (int x = 1; x + 1 < nx; x++) { bool in = v[id(x, y, z)] < 0;
        if (in != (v[id(x + 1, y, z)] < 0)) quad(cell[id(x, y - 1, z - 1)], cell[id(x, y, z - 1)], cell[id(x, y, z)], cell[id(x, y - 1, z)]);
        if (in != (v[id(x, y + 1, z)] < 0)) quad(cell[id(x - 1, y, z - 1)], cell[id(x, y, z - 1)], cell[id(x, y, z)], cell[id(x - 1, y, z)]);
        if (in != (v[id(x, y, z + 1)] < 0)) quad(cell[id(x - 1, y - 1, z)], cell[id(x, y - 1, z)], cell[id(x, y, z)], cell[id(x - 1, y, z)]); }
}
int main(int argc, char** argv) {
    if (argc < 7) return 1;
    try {
        std::map<std::string, V3> bone; { std::ifstream f(argv[1]); std::string n; V3 p; while (f >> n >> p.x >> p.y >> p.z) bone[n] = p; }
        Mesh m = load(argv[2]); int s = atoi(argv[4]); float width = (float)atof(argv[5]), g = (float)atof(argv[6]); size_t was = m.s[s].idx.size() / 3; Surface fresh;
        for (std::string side : {"N", "F"}) grow(m, measure(m, bone, side, width), g, fresh); m.s[s] = fresh;
        // the arm of the body itself: it moves from the part that clothes hide to the hands' surface, so there is always one whole arm
        { std::map<std::string, int> id; for (size_t i = 0; i < m.bones.size(); i++) id[m.bones[i]] = (int)i; vector<char> arm(m.v.size(), 0); int armBones[6] = {id["upperN"], id["upperF"], id["foreN"], id["foreF"], id["handN"], id["handF"]};
          vector<float> share(m.v.size(), 0); for (auto i : m.s[0].idx) { float w = 0; for (auto& q : m.v[i].w) for (int b : armBones) if (q.first == b) w += q.second; share[i] = w; }
          // even out the share over the shoulder, then tie the arm the way its sleeves are tied
          std::map<std::array<int, 3>, vector<uint32_t>> spot; for (auto i : m.s[0].idx) { V3 p = m.v[i].p; spot[{(int)std::lround(p.x * 200), (int)std::lround(p.y * 200), (int)std::lround(p.z * 200)}].push_back(i); }
          for (int t = 0; t < 10; t++) { vector<float> sum(m.v.size(), 0), n(m.v.size(), 0); for (size_t i = 0; i < m.s[0].idx.size(); i += 3) for (int k = 0; k < 3; k++) for (int j = 1; j < 3; j++) { auto a = m.s[0].idx[i + k], b = m.s[0].idx[i + (k + j) % 3]; sum[a] += share[b]; n[a]++; }
              for (auto& [at, same] : spot) { float s1 = 0, n1 = 0; for (auto i : same) s1 += sum[i], n1 += n[i]; if (n1 > 0) { float v = .5f * share[same[0]] + .5f * s1 / n1; for (auto i : same) share[i] = v; } } }
          size_t moved = 0; vector<uint32_t> stay; for (size_t i = 0; i < m.s[0].idx.size(); i += 3) { auto* t = &m.s[0].idx[i]; float w = std::min({share[t[0]], share[t[1]], share[t[2]]}); auto& to = w > .5f ? m.s[s].idx : stay; to.insert(to.end(), t, t + 3); moved += w > .5f; } m.s[0].idx = stay;
          for (auto& [at, same] : spot) for (auto i : same) if (share[i] > .02f && !arm[i]) { arm[i] = 1; auto& v = m.v[i]; int side = v.p.z > 0; float a = clampf((share[i] - .12f) / .76f, 0, 1); a = a * a * (3 - 2 * a); ArmShare q = armShare(v.p, a, true); std::map<int, float> w; float rest = 0; for (auto& x : v.w) { bool isArm = false; for (int b : armBones) isArm |= b == x.first; if (!isArm && x.second > 0) w[x.first] += x.second, rest += x.second; } if (rest > 0) for (auto& x : w) x.second *= (1 - a) / rest; else q = armShare(v.p, 1, true);
              w[armBones[side]] += q.upper; w[armBones[2 + side]] += q.fore; w[armBones[4 + side]] += q.hand; vector<std::pair<float, int>> o; for (auto& [b, x] : w) if (x > .003f) o.push_back({x, b}); std::sort(o.rbegin(), o.rend()); if (o.size() > 4) o.resize(4); float sum = 0; for (auto& x : o) sum += x.first; for (int k = 0; k < 4; k++) v.w[k] = k < (int)o.size() ? std::pair<int, float>{o[k].second, o[k].first / sum} : std::pair<int, float>{0, 0.f}; }
          // the forearm and the new hand are cut level and a smooth sleeve of skin is lofted between the two cuts: one arm without a seam
          { size_t from = m.s[s].idx.size() - moved * 3; vector<uint32_t> hand(m.s[s].idx.begin(), m.s[s].idx.begin() + from), fore(m.s[s].idx.begin() + from, m.s[s].idx.end()); const float LOW = bone.at("handN").y + 1.6f, HIGH = bone.at("handN").y + 6.8f;
            auto cut = [&](vector<uint32_t>& idx, float y, bool above) { vector<uint32_t> o; std::map<std::pair<uint32_t, uint32_t>, uint32_t> seam; auto in = [&](uint32_t i) { return above ? m.v[i].p.y >= y : m.v[i].p.y <= y; }; auto mid = [&](uint32_t a, uint32_t b) { auto key = std::minmax(a, b); auto f = seam.find(key); if (f != seam.end()) return f->second; float t = (y - m.v[a].p.y) / (m.v[b].p.y - m.v[a].p.y); Vert v = m.v[t < .5f ? a : b]; v.p = m.v[a].p * (1 - t) + m.v[b].p * t; v.n = unit(m.v[a].n * (1 - t) + m.v[b].n * t); m.v.push_back(v); return seam[key] = (uint32_t)m.v.size() - 1; };
                for (size_t i = 0; i < idx.size(); i += 3) { uint32_t t[3] = {idx[i], idx[i + 1], idx[i + 2]}; vector<uint32_t> poly; for (int k = 0; k < 3; k++) { uint32_t a = t[k], b = t[(k + 1) % 3]; if (in(a)) poly.push_back(a); if (in(a) != in(b)) poly.push_back(mid(a, b)); } for (size_t k = 2; k < poly.size(); k++) o.insert(o.end(), {poly[0], poly[k - 1], poly[k]}); } idx = o; };
            float WIND = 0; for (size_t i = 0; i < fore.size(); i += 3) WIND += dot(unit(cross(m.v[fore[i + 1]].p - m.v[fore[i]].p, m.v[fore[i + 2]].p - m.v[fore[i]].p)), m.v[fore[i]].n) > 0 ? 1.f : -1.f; const int A = 72, R = 14; for (int side = 0; side < 2; side++) { float sg = side ? 1.f : -1.f; struct Ring { float x, z, r[A]; V3 c[A], n[A]; }; auto ring = [&](const vector<uint32_t>& idx, float y) { Ring q{}; vector<std::array<float, 4>> segs; vector<std::array<V3, 4>> col; float lo[2] = {1e9f, 1e9f}, hi[2] = {-1e9f, -1e9f};
                    for (size_t i = 0; i < idx.size(); i += 3) { if (m.v[idx[i]].p.z * sg < 0) continue; float e[4]; int n = 0; std::array<V3, 4> cn; for (int k = 0; k < 3 && n < 2; k++) { V3 a = m.v[idx[i + k]].p, b = m.v[idx[i + (k + 1) % 3]].p; if ((a.y < y) != (b.y < y)) { float t = (y - a.y) / (b.y - a.y); e[n * 2] = a.x + (b.x - a.x) * t; e[n * 2 + 1] = a.z + (b.z - a.z) * t; auto &va = m.v[idx[i + k]], &vb = m.v[idx[i + (k + 1) % 3]]; cn[n * 2] = V3{va.c[0], va.c[1], va.c[2]} * (1 - t) + V3{vb.c[0], vb.c[1], vb.c[2]} * t; cn[n * 2 + 1] = va.n * (1 - t) + vb.n * t; n++; } } if (n == 2) { segs.push_back({e[0], e[1], e[2], e[3]}); col.push_back(cn); for (int k = 0; k < 2; k++) { lo[0] = std::min(lo[0], e[k * 2]); hi[0] = std::max(hi[0], e[k * 2]); lo[1] = std::min(lo[1], e[k * 2 + 1]); hi[1] = std::max(hi[1], e[k * 2 + 1]); } } }
                    if (segs.empty()) throw std::runtime_error("the wrist has no ring"); q.x = (lo[0] + hi[0]) / 2; q.z = (lo[1] + hi[1]) / 2; for (int a = 0; a < A; a++) { float t = a * 6.2831853f / A, dx = std::cos(t), dz = std::sin(t); q.r[a] = -1; q.c[a] = {1, 1, 1}; q.n[a] = {dx, 0, dz}; for (size_t i = 0; i < segs.size(); i++) { auto& g = segs[i]; float ax = g[0] - q.x, az = g[1] - q.z, bx = g[2] - q.x, bz = g[3] - q.z, ca = dx * az - dz * ax, cb = dx * bz - dz * bx; if (ca * cb > 0 || ca == cb) continue; float u = ca / (ca - cb), r = (ax + (bx - ax) * u) * dx + (az + (bz - az) * u) * dz; if (r > q.r[a]) q.r[a] = r, q.c[a] = col[i][0] * (1 - u) + col[i][2] * u, q.n[a] = unit(col[i][1] * (1 - u) + col[i][3] * u); } }
                    for (int pass = 0; pass < A; pass++) for (int a = 0; a < A; a++) if (q.r[a] < 0) { int b = (a + 1) % A, c = (a + A - 1) % A; if (q.r[b] > 0) q.r[a] = q.r[b], q.c[a] = q.c[b]; else if (q.r[c] > 0) q.r[a] = q.r[c], q.c[a] = q.c[c]; } return q; };
                Ring b0 = ring(hand, LOW), b1 = ring(hand, LOW - .5f), t0 = ring(fore, HIGH), t1 = ring(fore, HIGH + .8f); uint32_t base = (uint32_t)m.v.size(); float H = HIGH - LOW; vector<Vert> g; for (int k = 0; k <= R; k++) for (int a = 0; a < A; a++) { float t = k / (float)R, h00 = (1 + 2 * t) * (1 - t) * (1 - t), h10 = t * (1 - t) * (1 - t), h01 = t * t * (3 - 2 * t), h11 = t * t * (t - 1); auto mix4 = [&](float p0, float s0, float p1, float s1) { return h00 * p0 + h10 * H * clampf(s0, -.35f, .35f) + h01 * p1 + h11 * H * clampf(s1, -.35f, .35f); };
                        float th = a * 6.2831853f / A, r = mix4(b0.r[a], (b0.r[a] - b1.r[a]) / .5f, t0.r[a], (t1.r[a] - t0.r[a]) / .8f), x = mix4(b0.x, 0, t0.x, (t1.x - t0.x) / .8f), z = mix4(b0.z, 0, t0.z, (t1.z - t0.z) / .8f); Vert v{}; v.p = {x + r * std::cos(th), LOW + H * t, z + r * std::sin(th)}; for (int q = 0; q < 3; q++) v.c[q] = (&b0.c[a].x)[q] * (1 - t) + (&t0.c[a].x)[q] * t; ArmShare w = armShare(v.p, 1, true); v.w[0] = {armBones[side], w.upper}; v.w[1] = {armBones[2 + side], w.fore}; v.w[2] = {armBones[4 + side], w.hand}; std::sort(v.w.begin(), v.w.begin() + 3, [](auto& l, auto& r) { return l.second > r.second; }); g.push_back(v); }
                for (int k = 0; k <= R; k++) for (int a = 0; a < A; a++) { V3 du = g[k * A + (a + 1) % A].p - g[k * A + (a + A - 1) % A].p, dv = g[std::min(k + 1, R) * A + a].p - g[std::max(k - 1, 0) * A + a].p; V3 n = unit(cross(dv, du)); float th = a * 6.2831853f / A; if (n.x * std::cos(th) + n.z * std::sin(th) < 0) n = n * -1.f; float t = k / (float)R, lo = 1 - clampf(t / .3f, 0, 1), hi = 1 - clampf((1 - t) / .3f, 0, 1); lo = lo * lo * (3 - 2 * lo); hi = hi * hi * (3 - 2 * hi); g[k * A + a].n = unit(n * (1 - lo - hi) + b0.n[a] * lo + t0.n[a] * hi); } m.v.insert(m.v.end(), g.begin(), g.end());
                auto tri = [&](uint32_t a, uint32_t b, uint32_t c) { V3 f = cross(m.v[b].p - m.v[a].p, m.v[c].p - m.v[a].p); if (dot(f, m.v[a].n) * WIND < 0) std::swap(b, c); fresh.idx.insert(fresh.idx.end(), {a, b, c}); }; if (!side) fresh.idx.clear(); for (int k = 0; k < R; k++) for (int a = 0; a < A; a++) { uint32_t p0 = base + k * A + a, p1 = base + k * A + (a + 1) % A; tri(p0, p1, p1 + A); tri(p0, p1 + A, p0 + A); } }
            cut(hand, LOW, false); cut(fore, HIGH, true); auto& all = m.s[s].idx; all = hand; all.insert(all.end(), fore.begin(), fore.end()); all.insert(all.end(), fresh.idx.begin(), fresh.idx.end()); }
          printf("%zu triangles of the arms joined to the hands\n", moved); }
        vector<int> to(m.v.size(), -1); vector<Vert> v; for (auto& q : m.s) for (auto& i : q.idx) { if (to[i] < 0) to[i] = (int)v.size(), v.push_back(m.v[i]); i = to[i]; } m.v.swap(v); m.weights = true;
        auto tan = tangents(m); save(m, argv[3], m.tangents ? &tan : nullptr); printf("%s: hands %zu -> %zu triangles, %zu points, %zu bones\n", argv[3], was, fresh.idx.size() / 3, m.v.size(), m.bones.size());
    } catch (std::exception& e) { printf("FAILED %s\n", e.what()); return 2; }
    return 0;
}
