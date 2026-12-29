// Dyes an outfit's painted picture for the clans: works out which parts are cloth, cords, lacquer, gold, steel, leather
// or white, and gives only cloth, cords and lacquer the clan's colours. Also writes a shine map and a finer relief.
//   clan_dye JOBS.txt     lines (tab-separated):
//     base   COLOR.png  NORMAL.png|-  OUT_SURFACE.png|-  OUT_NORMAL.png|-
//     shape  MODEL.mdl                                    the garment, so the weave goes round it
//     dye    OUT.png    r,g,b;r,g,b;r,g,b;r,g,b;r,g,b      (top; lower; accent; armor; lace) for the base above; a 4th field "plain":
//                                                       common folk, straw and hemp where samurai wear gold;
//                                                       a 5th: the weave, WEAVE:STRENGTH (asanoha:0.5)
// Build: tools/cpp/build.bat
#include "png.h"
#include "mesh.h"
#include "weaves.h"

static float lin(float c) { return c <= .04045f ? c / 12.92f : std::pow((c + .055f) / 1.055f, 2.4f); }
static F3 lab(float r, float g, float b) {                  // from linear
    float x = (.4124f * r + .3576f * g + .1805f * b) / .9505f, y = .2126f * r + .7152f * g + .0722f * b, z = (.0193f * r + .1192f * g + .9505f * b) / 1.089f;
    auto f = [](float t) { return t > .008856f ? std::cbrt(t) : 7.787f * t + 16 / 116.f; };
    return {116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))};
}
static F3 unlab(F3 c) {
    float y = (c[0] + 16) / 116, x = y + c[1] / 500, z = y - c[2] / 200;
    auto f = [](float t) { return t > .206893f ? t * t * t : (t - 16 / 116.f) / 7.787f; };
    float X = f(x) * .9505f, Y = f(y), Z = f(z) * 1.089f;
    return {3.2406f * X - 1.5372f * Y - .4986f * Z, -.9689f * X + 1.8758f * Y + .0415f * Z, .0557f * X - .2040f * Y + 1.0570f * Z};
}
static float dist(F3 a, F3 b) { float l = (a[0] - b[0]) * .55f, x = a[1] - b[1], y = a[2] - b[2]; return l * l + x * x + y * y; }

enum Role { TOP, LOWER, ACCENT, ARMOR, LACE, GOLD, STEEL, LEATHER, WHITE, ROLES };
static const float ROUGH[ROLES] = {.82f, .84f, .74f, .40f, .66f, .38f, .36f, .58f, .84f}, METAL[ROLES] = {0, 0, .03f, .08f, 0, .52f, .62f, 0, 0};
static const int K = 12;

struct Spot { float u = 0, v = 0, y = 0; bool on = false; };
struct Outfit {
    vector<Spot> spot; Image color, normal; vector<F3> px; vector<std::array<float, ROLES>> role; vector<F3> mean; };

static Outfit study(IWICImagingFactory* f, const std::string& color, const std::string& normal) {
    Outfit o; o.color = read(f, color); if (normal != "-") o.normal = read(f, normal);
    size_t n = (size_t)o.color.w * o.color.h; o.px.resize(n);
    float table[256]; for (int i = 0; i < 256; i++) table[i] = lin(i / 255.f);
    for (size_t i = 0; i < n; i++) o.px[i] = lab(table[o.color.d[i * 4]], table[o.color.d[i * 4 + 1]], table[o.color.d[i * 4 + 2]]);
    vector<F3> s; for (size_t i = 0; i < n; i += 37) s.push_back(o.px[i]);
    vector<F3> c = {s[s.size() / 2]};                       // start far apart, always the same way
    while ((int)c.size() < K) {
        float best = -1; F3 pick{};
        for (size_t i = 0; i < s.size(); i += 5) { float d = 1e9f; for (auto& q : c) d = std::min(d, dist(s[i], q)); if (d > best) { best = d; pick = s[i]; } }
        c.push_back(pick);
    }
    vector<float> share(K);
    for (int round = 0; round < 24; round++) {
        vector<F3> sum(K, F3{}); vector<float> cnt(K, 0);
        for (auto& p : s) { int b = 0; for (int k = 1; k < K; k++) if (dist(p, c[k]) < dist(p, c[b])) b = k; for (int j = 0; j < 3; j++) sum[b][j] += p[j]; cnt[b]++; }
        for (int k = 0; k < K; k++) { if (cnt[k]) for (int j = 0; j < 3; j++) c[k][j] = sum[k][j] / cnt[k]; share[k] = cnt[k] / s.size(); }
    }
    vector<int> role(K, -1); vector<float> C(K), H(K);
    float golden = 0;
    for (int k = 0; k < K; k++) { C[k] = std::hypot(c[k][1], c[k][2]); H[k] = std::atan2(c[k][2], c[k][1]) * 57.29578f; if (H[k] < 0) H[k] += 360; if (C[k] > 15 && H[k] > 52 && H[k] < 105 && c[k][0] > 32) golden += share[k]; }
    for (int k = 0; k < K; k++) {
        float L = c[k][0];
        if (C[k] > 15 && H[k] > 52 && H[k] < 105 && L > 32 && golden < .24f) role[k] = GOLD;
        else if (C[k] > 6 && C[k] < 42 && H[k] > 38 && H[k] < 92 && L <= 38) role[k] = LEATHER;
        else if (C[k] < 13 && L > 70) role[k] = WHITE;
        else if (C[k] < 9 && L > 48 && share[k] < .10f) role[k] = STEEL;
    }
    // what is left is dyed: its hues in order of how much there is of each
    vector<std::pair<float, float>> hues;                   // hue, share
    vector<int> group(K, -1);
    for (;;) {
        int b = -1; for (int k = 0; k < K; k++) if (role[k] < 0 && group[k] < 0 && C[k] >= 12 && (b < 0 || share[k] > share[b])) b = k;
        if (b < 0) break;
        float total = 0; for (int k = 0; k < K; k++) if (role[k] < 0 && group[k] < 0 && C[k] >= 12) { float d = std::fabs(H[k] - H[b]); if (std::min(d, 360 - d) < 38) { group[k] = (int)hues.size(); total += share[k]; } }
        hues.push_back({H[b], total});
    }
    vector<int> order(hues.size()); for (size_t i = 0; i < order.size(); i++) order[i] = (int)i;
    std::sort(order.begin(), order.end(), [&](int a, int b) { return hues[a].second > hues[b].second; });
    float neutral = 0; for (int k = 0; k < K; k++) if (role[k] < 0 && group[k] < 0 && c[k][0] >= 20) neutral += share[k];
    bool grey = order.empty() || (hues[order[0]].second < .15f && neutral > hues[order[0]].second);     // a grey garment: the grey is the cloth
    for (int k = 0; k < K; k++) if (role[k] < 0) {
        if (group[k] < 0) role[k] = c[k][0] < 20 ? LOWER : grey ? TOP : ARMOR;
        else {
            int rank = (int)(std::find(order.begin(), order.end(), group[k]) - order.begin()) + (grey ? 1 : 0);
            role[k] = rank == 0 ? (c[k][0] < 17 ? LOWER : TOP) : rank == 1 ? LACE : ACCENT;
        }
    }
    {   // a garment that is dark nearly everywhere still has two cloths: its lighter half is the outer one
        float dark = 0, top = 0; for (int k = 0; k < K; k++) { if (role[k] == LOWER) dark += share[k]; if (role[k] == TOP) top += share[k]; }
        while (dark > .5f && top < .4f) {
            int b = -1; for (int k = 0; k < K; k++) if (role[k] == LOWER && (b < 0 || c[k][0] > c[b][0])) b = k;
            role[b] = TOP; dark -= share[b]; top += share[b];
        }
    }
    o.role.assign(n, {}); o.mean.assign(ROLES, F3{}); vector<float> weight(ROLES, 0);
    for (int k = 0; k < K; k++) { for (int j = 0; j < 3; j++) o.mean[role[k]][j] += c[k][j] * share[k]; weight[role[k]] += share[k]; }
    for (int r = 0; r < ROLES; r++) if (weight[r] > 0) for (int j = 0; j < 3; j++) o.mean[r][j] /= weight[r];
    for (size_t i = 0; i < n; i++) {
        float d[K], low = 1e9f, sum = 0; for (int k = 0; k < K; k++) low = std::min(low, d[k] = dist(o.px[i], c[k]));
        for (int k = 0; k < K; k++) { float w = std::exp((low - d[k]) / 90.f); o.role[i][role[k]] += w; sum += w; }
        for (auto& w : o.role[i]) w /= sum;
    }
    printf("  shares:"); static const char* N[] = {"top", "lower", "accent", "armor", "lace", "gold", "steel", "leather", "white"};
    for (int r = 0; r < ROLES; r++) if (weight[r] > .004f) printf(" %s %.0f%%", N[r], weight[r] * 100);
    printf("\n");
    return o;
}

// Where every pixel sits on the garment: its place in the weave, how high above the ground.
static void place(Outfit& o, const std::string& model) {
    Mesh m = load(model); vector<u8> all(m.s.size(), 1); auto corner = fabricCoords(m, all);
    int w = o.color.w, h = o.color.h; o.spot.assign((size_t)w * h, {}); size_t c = 0;
    for (auto& s : m.s) for (size_t i = 0; i < s.idx.size(); i += 3, c += 3) {
        float x[3], y[3]; for (int k = 0; k < 3; k++) { x[k] = m.v[s.idx[i + k]].uv[0] * w; y[k] = m.v[s.idx[i + k]].uv[1] * h; }
        float area = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0]); if (std::fabs(area) < 1e-6f) continue;
        int x0 = std::max(0, (int)std::floor(std::min({x[0], x[1], x[2]}) - 2)), x1 = std::min(w - 1, (int)std::ceil(std::max({x[0], x[1], x[2]}) + 2)), y0 = std::max(0, (int)std::floor(std::min({y[0], y[1], y[2]}) - 2)), y1 = std::min(h - 1, (int)std::ceil(std::max({y[0], y[1], y[2]}) + 2));
        if ((x1 - x0) * (float)(y1 - y0) > w * h * .25f) continue;
        for (int b = y0; b <= y1; b++) for (int a = x0; a <= x1; a++) {
            float px = a + .5f, py = b + .5f, q1 = ((px - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (py - y[0])) / area, q2 = ((x[1] - x[0]) * (py - y[0]) - (px - x[0]) * (y[1] - y[0])) / area, q0 = 1 - q1 - q2;
            bool in = q0 >= 0 && q1 >= 0 && q2 >= 0; Spot& t = o.spot[(size_t)b * w + a]; if (!in && t.y != 0) continue;      // a two-pixel rim round every patch
            if (in && t.on) continue;
            float q[3] = {q0, q1, q2}; t = {}; for (int k = 0; k < 3; k++) { t.u += q[k] * corner[c + k].u; t.v += q[k] * corner[c + k].v; t.y += q[k] * m.v[s.idx[i + k]].p.y; }
            t.y = std::max(t.y, .01f); t.on = in;
        }
    }
}

// The game reads a picture named ..._srgb as sRGB and any other as plain linear light: dyed pictures are linear, and so
// are the palettes (gear_palette.NATIVE_CLANS).
static void dye(IWICImagingFactory* f, const Outfit& o, const std::string& out, const std::array<F3, 5>& pal, bool plain, const std::string& weave) {
    const vector<float>* pat = nullptr; float strong = 0;
    static const vector<vector<float>> table = [] {
        vector<vector<float>> all;
        for (auto& w : weaves()) { vector<float> t(WEAVE * WEAVE); for (int y = 0; y < WEAVE; y++) for (int x = 0; x < WEAVE; x++) for (int q = 0; q < 4; q++) t[y * WEAVE + x] += w.second(x + (q & 1) * 2 - .5f, y + (q >> 1) * 2 - .5f) / 4; all.push_back(t); }
        return all; }();
    if (auto p = weave.find(':'); p != std::string::npos) { strong = (float)atof(weave.c_str() + p + 1); for (size_t w = 0; w < weaves().size(); w++) if (weaves()[w].first == weave.substr(0, p)) pat = &table[w]; }
    Image im = o.color; F3 to[ROLES];
    for (int r = 0; r < ROLES; r++) {
        if (r < 5) {
            to[r] = lab(pal[r][0] / 255, pal[r][1] / 255, pal[r][2] / 255);
            float lift = r == TOP ? 1.f : r == ARMOR ? 1.08f : r == LOWER ? 1.05f : 1.f;
            to[r][0] = to[r][0] * lift * (plain ? .92f : 1) + 2; to[r][1] *= plain ? 1.25f : 1.12f; to[r][2] *= plain ? 1.25f : 1.12f;
        } else to[r] = o.mean[r];
    }
    to[GOLD] = {std::max(o.mean[GOLD][0], 62.f), 15, 52}; if (plain) to[GOLD] = {std::max(o.mean[GOLD][0], 50.f), 7, 26}; to[LEATHER] = {std::max(o.mean[LEATHER][0], 20.f), 11, 17};
    to[STEEL] = {std::max(o.mean[STEEL][0], 58.f), -1, -4}; to[WHITE] = {std::max(o.mean[WHITE][0], 84.f), 1, 7};
    for (size_t i = 0; i < o.px.size(); i++) {
        F3 c{};
        for (int r = 0; r < ROLES; r++) {
            float w = o.role[i][r]; if (w < .004f) continue;
            float d = o.px[i][0] - o.mean[r][0], L = to[r][0] + d * (d > 0 ? 1.15f : .85f * std::min(1.f, to[r][0] / 34)), s = std::clamp(L / std::max(to[r][0], 1.f), .55f, 1.35f), stay = r < 5 ? .16f : .45f;
            c[0] += w * L; c[1] += w * (to[r][1] * s + (o.px[i][1] - o.mean[r][1]) * stay); c[2] += w * (to[r][2] * s + (o.px[i][2] - o.mean[r][2]) * stay);
        }
        if (!o.spot.empty() && o.spot[i].y > 0) {
            const Spot& t = o.spot[i]; auto& role = o.role[i]; float cloth = role[TOP] + role[LOWER] + role[ACCENT] * .5f, fold = std::clamp(c[0] / 40, .35f, 1.25f);
            auto lay = [&](F3 to_, float a, float keep) { float L = to_[0] * (keep + (1 - keep) * fold); c[0] += (L - c[0]) * a; c[1] += (to_[1] - c[1]) * a; c[2] += (to_[2] - c[2]) * a; };
            if (pat) {                      // the figure: a step towards the trim colour, lighter than its ground
                // One point of the picture covers about four threads: they are averaged (128 squares a repeat) and blended.
                const int F = WEAVE / 128; float x = (t.u - std::floor(t.u)) * 128 - .5f, y = (t.v - std::floor(t.v)) * 128 - .5f; int x0 = (int)std::floor(x), y0 = (int)std::floor(y);
                auto cell = [&](int cx, int cy) { float q = 0; for (int b = 0; b < F; b++) for (int a = 0; a < F; a++) q += (*pat)[(size_t)((cy & 127) * F + b) * WEAVE + (cx & 127) * F + a]; return q / (F * F); };
                float fx = x - x0, fy = y - y0, p = (cell(x0, y0) * (1 - fx) + cell(x0 + 1, y0) * fx) * (1 - fy) + (cell(x0, y0 + 1) * (1 - fx) + cell(x0 + 1, y0 + 1) * fx) * fy;
                F3 figure = {std::min(c[0] * 1.35f + 9, 92.f), c[1] * .6f + to[LACE][1] * .4f, c[2] * .6f + to[LACE][2] * .4f};
                float a = p * strong * cloth; for (int k = 0; k < 3; k++) c[k] += (figure[k] - c[k]) * a;
            }
            float dust = std::clamp((11 - t.y) / 11, 0.f, 1.f); dust = dust * dust * (plain ? .55f : .28f); if (dust > 0) lay({38, 6, 14}, dust, .5f);
        }
        c[0] = std::clamp(c[0], 2.f, 97.f); F3 v = unlab(c);
        for (int k = 0; k < 3; k++) im.d[i * 4 + k] = (uint8_t)std::lround(std::clamp(v[k], 0.f, 1.f) * 255);
    }
    write(f, out, im);
}

static void surface(IWICImagingFactory* f, const Outfit& o, const std::string& out) {     // red = roughness, green = metal; half size
    int w = o.color.w / 2, h = o.color.h / 2; Image im; im.w = w; im.h = h; im.d.assign((size_t)w * h * 4, 255);
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
        float r = 0, m = 0;
        for (int q = 0; q < 4; q++) {
            size_t i = (size_t)(y * 2 + (q >> 1)) * o.color.w + x * 2 + (q & 1);
            float a = 0, b = 0; for (int k = 0; k < ROLES; k++) { a += o.role[i][k] * ROUGH[k]; b += o.role[i][k] * METAL[k]; }
            r += a - (o.px[i][0] - 45) * .0012f; m += b;
        }
        uint8_t* p = im.at(x, y); p[0] = (uint8_t)std::lround(std::clamp(r / 4, .1f, 1.f) * 255); p[1] = (uint8_t)std::lround(std::clamp(m / 4, 0.f, 1.f) * 255); p[2] = 0;
    }
    write(f, out, im);
}

static void relief(IWICImagingFactory* f, const Outfit& o, const std::string& out) {
    Image im = o.normal; int w = o.color.w, h = o.color.h; if (im.w != w || im.h != h) { write(f, out, im); return; }
    vector<float> H((size_t)w * h);                         // height: painted light and dark up close, and a woven ground
    auto L = [&](int x, int y) { return o.px[(size_t)((y + h) % h) * w + (x + w) % w][0]; };
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
        size_t i = (size_t)y * w + x; float a = 0; for (int q = -3; q <= 3; q += 3) for (int p = -3; p <= 3; p += 3) a += L(x + p, y + q);
        float cloth = o.role[i][TOP] + o.role[i][LOWER] + o.role[i][WHITE] + .5f * o.role[i][ACCENT];
        float weave = ((x + y) % 4 < 2 ? 1.f : -1.f) * ((x - y + 4096) % 8 < 4 ? 1.f : .6f);
        H[i] = std::clamp(o.px[i][0] - a / 9, -14.f, 14.f) * .055f + weave * .05f * cloth;
    }
    auto at = [&](int x, int y) { return H[(size_t)((y + h) % h) * w + (x + w) % w]; };
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
        uint8_t* p = im.at(x, y); float n[3]; for (int k = 0; k < 3; k++) n[k] = p[k] / 127.5f - 1;
        n[0] -= (at(x + 1, y) - at(x - 1, y)) * .5f; n[1] -= (at(x, y + 1) - at(x, y - 1)) * .5f;
        float l = std::sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]); if (l < 1e-5f) continue;
        for (int k = 0; k < 3; k++) p[k] = (uint8_t)std::lround((n[k] / l + 1) * 127.5f);
    }
    write(f, out, im);
}

int main(int argc, char** argv) {
    if (argc < 2) { puts("clan_dye JOBS.txt"); return 2; }
    std::ifstream in(argv[1]); std::string line; vector<vector<vector<std::string>>> sets;
    while (std::getline(in, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        vector<std::string> a; std::stringstream ss(line); std::string x; while (std::getline(ss, x, '\t')) a.push_back(x);
        if (a.size() >= 5 && a[0] == "base") sets.push_back({a}); else if (a.size() >= 2 && !sets.empty()) sets.back().push_back(a);
    }
    std::atomic<size_t> next{0}; std::atomic<int> bad{0}; vector<std::thread> crew;
    for (int t = 0; t < (int)std::max(1u, std::thread::hardware_concurrency() / 2); t++) crew.emplace_back([&] {
        CoInitializeEx(0, COINIT_MULTITHREADED);
        { Com<IWICImagingFactory> f; CoCreateInstance(CLSID_WICImagingFactory, 0, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&f));
          for (size_t i; (i = next++) < sets.size();) try {
              auto& s = sets[i]; Outfit o = study(f.p, s[0][1], s[0][2]);
              printf("%s\n", s[0][1].c_str());
              if (s[0][3] != "-") surface(f.p, o, s[0][3]);
              if (s[0][4] != "-" && !o.normal.d.empty()) relief(f.p, o, s[0][4]);
              for (size_t j = 1; j < s.size(); j++) {
                  if (s[j][0] == "shape") { place(o, s[j][1]); continue; }
                  std::array<F3, 5> pal{}; std::string t = s[j][2]; for (auto& c : t) if (c == ',' || c == ';') c = ' ';
                  std::stringstream ss(t); for (auto& c : pal) for (auto& v : c) ss >> v;
                  dye(f.p, o, s[j][1], pal, s[j].size() > 3 && s[j][3] == "plain", s[j].size() > 4 ? s[j][4] : "");
              }
          } catch (std::exception& e) { printf("FAILED %s: %s\n", sets[i][0][1].c_str(), e.what()); bad++; } }
        CoUninitialize();
    });
    for (auto& t : crew) t.join();
    printf("%zu outfits, %d failed\n", sets.size(), bad.load());
    return bad ? 1 : 0;
}
