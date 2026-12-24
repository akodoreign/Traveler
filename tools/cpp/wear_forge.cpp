// Hats, headbands and half masks, made upon the very head that wears them (driver: tools/wear_forge.py).
//   wear_forge JOBS.txt      one piece a line: output.mdl <tab> kind <tab> key=value ...
// kasa:  a woven hat with ribs, stitches, a bound rim, a pad and side cords; its place and outline come from the driver.
// band:  a headband, drawn tight round the hair, knotted behind. half: a cloth or lacquered mask over nose and mouth.
// Rays from the middle of the head find the skin and the hair, so nothing cuts in and nothing hangs in the air.
#include "craft_paint.h"

typedef std::map<std::string, std::string> Spec;
static vector<Band> wear;

struct Head {
    struct T { V3 a, e, f; }; vector<T> t; vector<V3> pts;
    Head(const std::string& file, float low = 92) { Mesh m = load(file); for (auto& v : m.v) pts.push_back(v.p); for (auto& s : m.s) for (size_t i = 0; i + 2 < s.idx.size(); i += 3) { V3 a = m.v[s.idx[i]].p, b = m.v[s.idx[i + 1]].p, c = m.v[s.idx[i + 2]].p; if (std::max({a.y, b.y, c.y}) > low) t.push_back({a, b - a, c - a}); } }
    // the farthest skin (or hair) along a ray; below 0: none
    float outmost(V3 o, V3 d, float limit = 16) const {
        float best = -1; for (auto& q : t) { V3 h = cross(d, q.f); float k = dot(q.e, h); if (std::fabs(k) < 1e-9f) continue; k = 1 / k; V3 s = o - q.a; float u = k * dot(s, h); if (u < 0 || u > 1) continue; V3 w = cross(s, q.e); float v = k * dot(d, w); if (v < 0 || u + v > 1) continue; float l = k * dot(q.f, w); if (l > best && l < limit) best = l; } return best; }
};
typedef vector<vector<float>> Grid;     // [row][column]
static Grid sweep(const Grid& g, int w, int h, bool loop, bool high) {
    int n = (int)g.size(), m = (int)g[0].size(); Grid o = g; for (int i = 0; i < n; i++) for (int j = 0; j < m; j++) { float b = g[i][j]; for (int a = -h; a <= h; a++) for (int c = -w; c <= w; c++) { int y = std::clamp(i + a, 0, n - 1), x = loop ? ((j + c) % m + m) % m : std::clamp(j + c, 0, m - 1); b = high ? std::max(b, g[y][x]) : std::min(b, g[y][x]); } o[i][j] = b; } return o; }
static Grid soften(Grid g, int w, int h, bool loop, int times = 2) { int n = (int)g.size(), m = (int)g[0].size(); while (times--) { Grid o = g; for (int i = 0; i < n; i++) for (int j = 0; j < m; j++) { float s = 0; int k = 0; for (int a = -h; a <= h; a++) for (int c = -w; c <= w; c++) { int y = std::clamp(i + a, 0, n - 1), x = loop ? ((j + c) % m + m) % m : std::clamp(j + c, 0, m - 1); s += g[y][x]; k++; } o[i][j] = s / k; } g = o; } return g; }
static void fill(Grid& g, float other) { for (auto& r : g) { float last = -1; for (auto& v : r) if (v > 0) { last = v; break; } if (last < 0) last = other; for (auto& v : r) { if (v <= 0) v = last; last = v; } } }

struct Milliner {
    Craft c; Spec s;
    float num(const char* k, float d) const { auto i = s.find(k); return i == s.end() ? d : std::stof(i->second); }
    std::string str(const char* k, const char* d) const { auto i = s.find(k); return i == s.end() ? d : i->second; }
    V3 col(const char* k, const char* d) const { return hexColor(str(k, d)); }
    bool has(const char* k) const { return s.count(k) > 0; }
    void use(const std::string& m, V3 tint = {1, 1, 1}, float density = 32) { c.strip = band(wear, m); c.tint = tint; c.density = density; }
    vector<float> list(const char* k) const { vector<float> o; std::stringstream q(str(k, "")); std::string x; while (std::getline(q, x, ',')) o.push_back(std::stof(x)); return o; }
    void tassel(V3 o, V3 dir, float r, float l) {
        Move old = c.move; c.move = frame(o, dir, {0, 0, 1}).then(old); c.lathe({{-.1f, .05f}, {0, r * .6f}, {r * .6f, r * .85f}, {r * 1.2f, r * .55f}, {r * 1.45f, r * .7f}}, 12); vector<Ring> v; for (int i = 0; i <= 5; i++) { float t = i / 5.f; Ring g; g.u = c.U(l * t); for (int j = 0; j < 16; j++) { float a = TAU * j / 16, k = r * (.62f + .45f * std::sqrt(t)) * (j & 1 ? .84f : 1.06f); g.p.push_back({k * std::cos(a), r * 1.2f + l * t, k * std::sin(a)}); } v.push_back(g); } c.loft(v, true, true, 2); c.move = old; }

    // ---- the woven hat: everything is drawn round +y with the rim at 0, then set on the head
    void kasa() {
        V3 o{num("ox", 0), num("oy", 115), num("oz", 0)}, up = unit({num("nx", 0), num("ny", 1), num("nz", 0)}); Move place = frame(o, up, {1, 0, 0}); auto R = list("radius"), H = list("height"); bool woven = str("weave", "straw") == "ajiro"; V3 tint = col("color", "c4a86c"), trim = col("trim", "4a3420"), cordc = col("cord", "8c2a22"); float rim = R.back();
        auto at_ = [&](float r) { size_t k = 1; while (k + 1 < R.size() && R[k] < r) k++; float t = clampf((r - R[k - 1]) / (R[k] - R[k - 1]), 0, 1); return mix(H[k - 1], H[k], t); }; c.move = place; int N = 96, M = 18;
        for (int side = 0; side < 2; side++) {     // the outer weave, and the lining a little below
            use(woven ? "ajiro" : "straw", side ? tint * .62f : tint); auto P = [&](int i, int j) { float r = mix(.6f, rim, i / (float)M), a = TAU * j / N, y = at_(r) - (side ? .40f - .22f * i / M : 0); if (!side) y += .035f * std::sin(a * 24) * (r / rim); V3 p{r * std::cos(a), y, r * std::sin(a)}; float reps = woven ? 3.f : 1.f, v = woven ? (r / rim) * 3 : (r / rim); return Corner3{p, reps * j / N, v, V3{1, 1, 1} * (side ? .8f : .86f + .14f * i / M)}; };
            for (int i = 0; i < M; i++) for (int j = 0; j < N; j++) { auto A = P(i, j), B = P(i, j + 1), D = P(i + 1, j), E = P(i + 1, j + 1); if (!side) { c.tri(A, B, E); c.tri(A, E, D); } else { c.tri(A, E, B); c.tri(A, D, E); } }
            // (an open skin: its outside is known, so the turning by volume is put right here)
            for (auto& q : c.piece) { float f = std::floor((q.k[0].v + q.k[1].v + q.k[2].v) / 3); for (auto& k : q.k) { k.v -= f; if ((int)f & 1) k.v = 1 - k.v; k.v = clampf(k.v, 0, 1); k.p = c.move(k.p); k.v = c.strip.y0 + (c.strip.y1 - c.strip.y0) * k.v; k.c = mul(k.c, c.tint); } q.patch = (int)c.crease.size(); c.t.push_back(q); } c.piece.clear(); c.crease.push_back(.8f); c.surfaceOf.push_back(0);
        }
        auto hoop = [&](float r, float dy, float thick, int sides) { vector<V3> p; for (int j = 0; j < 72; j++) { float a = TAU * j / 72; p.push_back({r * std::cos(a), at_(r) + dy, r * std::sin(a)}); } c.cord(p, thick, sides, true); };
        use("cord", woven ? trim : tint * .55f, 60); for (int k = 1; k <= 6; k++) hoop(rim * (.12f + .135f * k), .02f, .07f, 5);        // the stitches
        use(woven ? "lacquer" : "straw", trim); hoop(rim, -.02f, .34f, 9); use("cord", woven ? V3{.62f, .42f, .14f} : trim * .7f, 60); hoop(rim - .42f, .04f, .10f, 6);
        use("wood", V3{.55f, .40f, .22f}); for (int k = 0; k < 8; k++) { float a = TAU * (k + .5f) / 8; vector<V3> p; for (int i = 0; i <= 8; i++) { float r = mix(.4f, rim - .3f, i / 8.f); p.push_back({r * std::cos(a), at_(std::max(r, .6f)) - .50f + .18f * i / 8, r * std::sin(a)}); } c.cord(p, .13f, 6); }
        { use("cord", trim); float y = at_(.6f); c.move = at({0, y, 0}).then(place); if (woven) { use("gold"); c.lathe({{-.25f, 1.5f}, {.0f, 1.45f}, {.25f, 1.05f}, {.45f, .9f}, {.75f, .8f}, {1.0f, .45f}, {1.08f, .05f}}, 22); } else { c.lathe({{-.35f, 1.7f}, {-.05f, 1.5f}, {.45f, .75f}, {.6f, .55f}, {1.15f, .75f}, {1.35f, .3f}, {1.38f, .05f}}, 20); } c.move = place; }
        // the side cords, tied under the lining at the ears
        use("cord", cordc, 50); for (int sg : {-1, 1}) { float z = num("ear", 7.4f), yt = at_(std::min(z, rim - 1)) - .6f, l = num("drop", 5.6f); V3 a = place({.3f, yt, sg * z}); c.move = Move(); vector<V3> p; for (int i = 0; i <= 8; i++) { float t = i / 8.f; p.push_back(a + V3{.35f * std::sin(t * 3), -l * t, sg * .55f * std::sin(t * PI * .5f)}); } c.cord(p, .13f, 6); c.ball(p[6], .26f, .30f, .26f, 10, 6); tassel(p.back(), {0, -1, 0}, .28f, 1.3f); c.move = place; }
        c.move = Move();
    }

    // ---- a tight band; its height at each side (y0..y7, from the front round) comes from the driver
    void headband() {
        Head h(str("face", "")); auto Y = list("level"), D = list("deep"); V3 mid{num("cx", 0), 0, num("cz", 0)}; const int M = 120, N = 6; auto Q = [&](const vector<float>& v, float j) { float x = j * v.size() / M; int k = (int)x; float t = x - k; int n = (int)v.size(); t = t * t * (3 - 2 * t); return mix(v[k % n], v[(k + 1) % n], t); };
        Grid g(N + 1, vector<float>(M)); std::atomic<int> next{0}; auto work = [&] { for (int j; (j = next++) < M;) { float a = TAU * j / M; for (int i = 0; i <= N; i++) g[i][j] = h.outmost({mid.x, Q(Y, (float)j) + Q(D, (float)j) * (i / (float)N - .5f) * 1.0f, mid.z}, {std::cos(a), 0, std::sin(a)}); } }; vector<std::thread> th; for (int i = 0; i < 4; i++) th.emplace_back(work); for (auto& x : th) x.join();
        fill(g, 7); g = sweep(sweep(g, 3, 0, true, false), 3, 0, true, true); Grid keep = g;
        for (auto& row : g) {   // cloth under tension spans the hollows: the hull of the row
            vector<float> o = row; for (int j = 0; j < M; j++) { float best = row[j]; for (int a = 1; a <= 22; a++) for (int b = 1; b <= 22; b++) { if (a + b > 40) continue; float A = TAU * a / M, B = TAU * b / M, ra = row[(j - a + M) % M], rb = row[(j + b) % M]; float r = ra * rb * std::sin(A + B) / (ra * std::sin(A) + rb * std::sin(B)); if (r > best) best = r; } o[j] = best; } row = o; }
        g = soften(g, 2, 1, true, 2); for (int i = 0; i <= N; i++) for (int j = 0; j < M; j++) g[i][j] = std::max(g[i][j], keep[i][j] - .15f);
        use(str("cloth", "linen"), col("color", "a03228"), 40); vector<Ring> r; for (int j = 0; j <= M; j++) { int q = j % M; float a = TAU * q / M, cs = std::cos(a), sn = std::sin(a); Ring k; k.u = c.U(48.f * j / M); auto P = [&](int i, float off) { float t = i / (float)N, y = Q(Y, (float)q) + Q(D, (float)q) * (t - .5f), fold = .10f * std::sin(t * 9.4f + 1.2f * std::sin(a * 2) + a * 3) + .05f * std::sin(t * 17 + a * 5); float R = g[i][q] + off + (off > .2f ? fold : 0); k.p.push_back({mid.x + R * cs, y, mid.z + R * sn}); }; for (int i = 0; i <= N; i++) P(i, i == 0 || i == N ? .24f : .34f); for (int i = N; i >= 0; i--) P(i, .06f); r.push_back(k); }
        c.loft(r, false, false, 0, 40);
        // the knot behind, its two ends
        int back = M / 2; float R = g[N / 2][back] + .35f, y = Q(Y, (float)back); V3 k{mid.x - R, y, mid.z}; c.ball(k + V3{-.25f, 0, 0}, .62f, .78f, .70f, 14, 9); for (int sg : {-1, 1}) { vector<V3> p, o; for (int i = 0; i <= 6; i++) { float t = i / 6.f; p.push_back(k + V3{-.35f - .5f * std::sin(t * PI), .25f * std::sin(t * PI) - .2f * t, sg * (.3f + 2.0f * std::sin(t * PI * .8f))}); o.push_back(unit(V3{-1, .4f * std::cos(t * PI), 0})); } c.band(p, o, [&](float t) { return .7f + .7f * std::sin(t * PI); }, .30f, .5f); }
        c.bone = 1; float l = num("tail", 11); for (int sg : {-1, 1}) { vector<V3> p, o; float L = l * (sg > 0 ? 1.f : .84f); for (int i = 0; i <= 16; i++) { float t = i / 16.f; p.push_back(k + V3{-.45f - 1.3f * t - .5f * std::sin(t * 4 + sg), -.3f - L * t, sg * (.35f + .9f * t + .35f * std::sin(t * 5))}); o.push_back(unit(V3{-1, 0, sg * (.25f + .35f * std::sin(t * 6))})); } c.band(p, o, [&](float t) { return 1.05f + .55f * t; }, .16f, .4f); } c.bone = 0;
    }

    // ---- over nose and mouth
    void half() {
        Head h(str("face", "")); bool hard = str("style", "cloth") == "lacquer"; float nx = num("nosex", 9), ny = num("nosey", 105), cy = num("chin", 99);      // (tip of the nose, underside of the chin)
        float cz = num("cz", 0); V3 C{nx - 7.4f, (ny * .45f + cy * .55f), cz}; float lift = num("lift", 1.0f), side = num("side", 78) * TAU / 360; const int M = 72, N = 26; auto phi = [&](int j) { return side * (2.f * j / M - 1); };
        auto lat = [&](int i, int j) { float p = std::fabs(phi(j)) / side, top = std::atan2(ny + lift * (1 - .75f * p * p) + .5f * p * p - C.y, 7.4f), bot = mix(-1.12f, std::atan2(-1.0f, 7.0f), std::pow(p, 1.35f)); return mix(top, bot, i / (float)N); };
        Grid g(N + 1, vector<float>(M + 1)); std::atomic<int> next{0}; auto way = [&](int i, int j) { float a = phi(j), e = lat(i, j); return V3{std::cos(a) * std::cos(e), std::sin(e), std::sin(a) * std::cos(e)}; }; auto work = [&] { for (int j; (j = next++) <= M;) for (int i = 0; i <= N; i++) g[i][j] = h.outmost(C, way(i, j), 13); }; vector<std::thread> th; for (int i = 0; i < 4; i++) th.emplace_back(work); for (auto& x : th) x.join();
        fill(g, 7); { Grid thin = sweep(sweep(g, 4, 0, false, false), 4, 0, false, true); for (int i = 0; i <= N; i++) for (int j = 0; j <= M; j++) if (std::fabs(phi(j)) > .62f) g[i][j] = thin[i][j]; }     // (single locks of hair at the sides may lie over the cloth)
        { Grid wide = sweep(g, 2, 1, false, true); for (int i = 0; i <= N; i++) for (int j = 0; j <= M; j++) if (std::fabs(phi(j)) < .5f) g[i][j] = wide[i][j] + .06f; }     // (the tip of a nose is narrower than the net)
        Grid keep = g; g = sweep(sweep(g, hard ? 3 : 5, hard ? 3 : 4, false, true), hard ? 3 : 5, hard ? 3 : 4, false, false); g = soften(g, hard ? 2 : 3, 2, false, 2); for (int i = 0; i <= N; i++) for (int j = 0; j <= M; j++) g[i][j] = std::max(g[i][j], keep[i][j]);
        g = soften(g, 1, 1, false, 1); V3 tint = col("color", "281e24"); auto P = [&](int i, int j, float off) { return C + way(i, j) * (g[i][j] + off); };
        auto relief = [&](int i, int j) { float t = i / (float)N, p = phi(j) / side, q = std::fabs(p), f = 0; if (hard) { f += .16f * std::exp(-std::pow((t - .42f - .20f * q) / .05f, 2.f)) * step3(.12f, .3f, q); f -= .10f * std::exp(-std::pow((t - .60f + .22f * q * q) / .022f, 2.f)) * (1 - step3(.42f, .55f, q)); f += .12f * std::exp(-std::pow((t - .54f + .2f * q * q) / .05f, 2.f)) * (1 - step3(.35f, .5f, q)); f += .10f * std::exp(-std::pow(p / .06f, 2.f)) * (1 - step3(.25f, .45f, t)); }
            else { for (int k = 0; k < 4; k++) { float s0 = mix(.18f + .17f * k, .30f + .08f * k, q * q); f += (.10f + .03f * (k & 1)) * std::exp(-std::pow((t - s0 - .02f * std::sin(p * 5 + k)) / .045f, 2.f)) * (.35f + .65f * q) * (1 - .25f * k * (1 - q)); } f += .05f * std::sin(p * 21 + t * 6) * step3(.55f, 1, t); } return f; };
        use(hard ? "lacquer" : str("cloth", "clothweave"), tint, 40); vector<Ring> r; for (int j = 0; j <= M; j++) { Ring k; k.u = c.U(8.f * (phi(j) + side)); for (int i = 0; i <= N; i++) k.p.push_back(P(i, j, (hard ? .34f : .26f) + relief(i, j) - (i == 0 || i == N ? .07f : 0))); for (int i = N; i >= 0; i -= 2) k.p.push_back(P(i, j, .07f)); r.push_back(k); } c.loft(r, true, true, 0, hard ? 34.f : 55.f);
        auto edge = [&](int i, float rad) { vector<V3> p; for (int j = 1; j < M; j++) p.push_back(P(i, j, (hard ? .33f : .22f))); c.cord(p, rad, 7); };
        if (hard) { use("gold"); edge(0, .13f); edge(N, .13f); for (int sg : {-1, 1}) for (int k = 0; k < 3; k++) { int j = M / 2 + sg * (15 + 6 * k); vector<V3> p; for (int i = 0; i <= 10; i++) { float t = i / 10.f; int a = (int)(N * (.24f + .05f * k + .30f * t)); int b = std::clamp(j + (int)(sg * 5 * std::sin(t * 3.0f)), 0, M); p.push_back(P(a, b, .44f)); } c.cord(curve(p, 2), [](float t) { return .03f + .09f * std::sin(t * PI); }, 6); } }
        else { use(str("cloth", "clothweave"), tint * .8f, 40); edge(0, .11f); edge(N, .11f); }
        // the ties: over the ears and on round the head; into thick hair they sink
        use("cord", col("tie", hard ? "8c2a22" : "141014"), 50); for (int sg : {-1, 1}) { V3 from = P(N * 4 / 10, sg < 0 ? 0 : M, .2f); vector<V3> p; V3 O{C.x - 1.5f, 0, cz}; float a0 = std::atan2((from.z - O.z), from.x - O.x) * sg, r0 = std::hypot(from.x - O.x, from.z - O.z); vector<float> R; const int K = 22; for (int i = 0; i <= K; i++) { float t = i / (float)K, a = mix(a0, PI, t), y = from.y + .8f * std::sin(t * PI * .8f); R.push_back(h.outmost({O.x, y, O.z}, {std::cos(a), 0, sg * std::sin(a)}, 13)); } float big = 0; for (int i = K / 2; i <= K; i++) big = std::max(big, R[i]); bool sink = big > num("thick", 9.4f); 
            for (int i = 0; i <= K; i++) { float t = i / (float)K, a = mix(a0, PI, t), y = from.y + .8f * std::sin(t * PI * .8f), q = i ? (R[i] > 0 ? R[i] : r0) : r0; if (i > 1 && i < K) q = std::max({q, (R[i - 1] + R[i + 1]) / 2}); q += .10f; if (sink && t > .22f) { if (t > .55f) break; q -= (t - .22f) * 9; } p.push_back({O.x + q * std::cos(a), y, O.z + sg * q * std::sin(a)}); } if (p.size() > 3) c.cord(curve(p, 2), .12f, 6); if (!sink && sg > 0) { V3 k = p.back(); c.ball(k + V3{-.2f, 0, 0}, .3f, .34f, .36f, 10, 6); for (int q : {-1, 1}) c.cord({k + V3{-.25f, 0, 0}, k + V3{-.5f, -.9f, q * .4f}, k + V3{-.45f, -2.0f, q * .6f}}, .10f, 6); } }
    }
    void make() { std::string k = s["kind"]; if (k == "kasa") kasa(); else if (k == "band") headband(); else if (k == "half") half(); else throw std::runtime_error("no such piece: " + k); }
};

int main(int argc, char** argv) try {
    if (argc != 2) { fprintf(stderr, "see the head of wear_forge.cpp\n"); return 1; }
    wear = bandsOf(WEAR); std::ifstream in(argv[1]); std::string line; int bad = 0;
    while (std::getline(in, line)) { if (!line.empty() && line.back() == '\r') line.pop_back(); if (line.empty()) continue; std::stringstream ss(line); std::string out, kind, kv; std::getline(ss, out, '\t'); std::getline(ss, kind, '\t'); Milliner w; w.s["kind"] = kind; while (std::getline(ss, kv, '\t')) { auto e = kv.find('='); if (e == std::string::npos) w.s[kv] = "1"; else w.s[kv.substr(0, e)] = kv.substr(e + 1); }
        try { w.make(); Mesh m = w.c.finish(kind == "band" ? vector<std::string>{"head", "tail"} : vector<std::string>{"head"}); auto t = tangents(m); save(m, out, &t); printf("%s: %zu points, %zu triangles\n", out.c_str(), m.v.size(), m.s[0].idx.size() / 3); }
        catch (std::exception& e) { printf("%s FAILED: %s\n", out.c_str(), e.what()); bad = 1; } }
    return bad;
} catch (std::exception& e) { fprintf(stderr, "%s\n", e.what()); return 1; }
