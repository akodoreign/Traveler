// How beautiful is every map? Rokugan is always beautiful, even where it is deadly: this tool looks at a photograph of each map, taken by the
// game itself, and measures light, depth, richness of colour and the tint of its whites. It says which maps are dull and what each one needs.
//   map_colours LIST.tsv OUT.tsv THREADS       LIST: map, picture, class (field snow cave night shadow arena hall)
//   OUT: map class | light depth richness grey hues red blue | needed: exposure x, richness +, red, blue | score 0..100
// The numbers "needed" are for the last step of the game's picture (system/shader/pbrsprite.skfx, pbrmix), which this tool can undo and redo.
// Build: tools/cpp/build.bat
#include "mesh.h"
#include "png.h"
#include <mutex>
struct Aim { const char* name; float light, rich; };
static const Aim AIMS[] = {{"field", .52f, .30f}, {"snow", .74f, .16f}, {"cave", .38f, .24f}, {"night", .36f, .28f}, {"shadow", .38f, .27f}, {"arena", .52f, .28f}, {"hall", .47f, .29f}};
static float lin(float c) { return c <= .04045f ? c / 12.92f : std::pow((c + .055f) / 1.055f, 2.4f); }
static float srgb(float c) { return c <= .0031308f ? c * 12.92f : 1.055f * std::pow(c, 1 / 2.4f) - .055f; }
static float film(float x) { return x * (2.51f * x + .03f) / (x * (2.43f * x + .59f) + .14f); }
static float unfilm(float y) { float a = 0, b = 60; y = std::min(y, .995f); for (int i = 0; i < 44; i++) { float m = (a + b) / 2; (film(m) < y ? a : b) = m; } return (a + b) / 2; }
static float bend(float c) { return c + (c * c * (3 - 2 * c) - c) * .16f; }
static float unbend(float y) { float a = 0, b = 1; for (int i = 0; i < 24; i++) { float m = (a + b) / 2; (bend(m) < y ? a : b) = m; } return (a + b) / 2; }
static float before(float seen) { return unfilm(lin(unbend(seen))); }                          // the light in the scene behind a brightness on the screen
static float after(float light) { return bend(srgb(clampf(film(light), 0, 1))); }

struct Seen { float light = 0, lo = 0, hi = 0, rich = 0, grey = 0, hues = 0, red = 0, blue = 0; };
static Seen look(const Image& im) {
    vector<float> L; L.reserve(im.d.size() / 4); double rich = 0, grey = 0, n = 0, hx[12] = {0}; vector<std::array<float, 4>> pale;
    for (size_t i = 0; i < im.d.size() / 4; i += 3) {
        float r = im.d[i * 4] / 255.f, g = im.d[i * 4 + 1] / 255.f, b = im.d[i * 4 + 2] / 255.f, l = r * .2126f + g * .7152f + b * .0722f, mx = std::max({r, g, b}), mn = std::min({r, g, b}), c = mx - mn;
        if (mx < .02f) continue;                                                                 // the black beyond the map's edge says nothing
        L.push_back(l); rich += c; n++; if (c < .07f) grey++;
        if (c > .08f) { float h = mx == r ? (g - b) / c : mx == g ? 2 + (b - r) / c : 4 + (r - g) / c; if (h < 0) h += 6; hx[(int)(h * 2) % 12] += c; }
        if (c < .22f * mx) pale.push_back({l, r, g, b});
    }
    Seen s; if (n < 1000) return s; std::sort(L.begin(), L.end()); s.lo = L[(size_t)(L.size() * .08)]; s.light = L[L.size() / 2]; s.hi = L[(size_t)(L.size() * .96)]; s.rich = (float)(rich / n); s.grey = (float)(grey / n);
    double all = 0; for (double h : hx) all += h; if (all > 0) for (double h : hx) if (h > 0) s.hues -= (float)(h / all * std::log(h / all) / std::log(12.));            // 0 one colour, 1 all of them
    if (pale.size() > n * .04) { std::sort(pale.begin(), pale.end(), [](auto& a, auto& b) { return a[0] > b[0]; }); size_t k = std::max<size_t>(200, pale.size() / 5); k = std::min(k, pale.size()); double a[3] = {0, 0, 0}; for (size_t i = 0; i < k; i++) for (int c = 0; c < 3; c++) a[c] += lin(pale[i][c + 1]); s.red = (float)(a[0] / a[1] - 1); s.blue = (float)(a[2] / a[1] - 1); }
    return s;
}
int main(int argc, char** argv) {
    if (argc < 4) return 1; vector<std::array<std::string, 3>> jobs; std::ifstream f(argv[1]); std::string l; while (std::getline(f, l)) { std::stringstream ss(l); std::array<std::string, 3> j; for (auto& x : j) std::getline(ss, x, '\t'); if (!j[1].empty()) jobs.push_back(j); }
    vector<std::string> out(jobs.size()); std::atomic<size_t> next{0}; vector<std::thread> t;
    for (int i = 0; i < atoi(argv[3]); i++) t.emplace_back([&] {
        CoInitializeEx(0, COINIT_MULTITHREADED); IWICImagingFactory* wic = nullptr; CoCreateInstance(CLSID_WICImagingFactory, 0, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&wic));
        for (size_t q; (q = next++) < jobs.size();) {
            auto& j = jobs[q]; Aim aim = AIMS[0]; for (auto& a : AIMS) if (j[2] == a.name) aim = a; Seen s = look(read(wic, j[1])); char b[400];
            if (s.light <= 0) { snprintf(b, 400, "%s\t%s\tblack", j[0].c_str(), j[2].c_str()); out[q] = b; continue; }
            if (j[2] == "field" && s.light > .55f && s.grey > .55f) j[2] = "snow", aim = AIMS[1];       // white as far as the eye sees: snow, whatever the map is called
            // light: two thirds of the way to where this kind of place is at its best; what is bright already must not burn out
            float want = s.light + (aim.light - s.light) * .66f, x = before(want) / std::max(1e-4f, before(s.light)); if (x > 1) x = std::min(x, std::max(1.f, before(.93f) / std::max(1e-4f, before(s.hi)))); x = clampf(x, .88f, 2.4f);
            float more = clampf((aim.rich - s.rich) * 1.9f, -.10f, .55f), red = 0, blue = 0;    // whites: snow and stone lose most of a dirty tint, night and caves keep their mood
            float k = aim.name[0] == 's' && aim.name[1] == 'n' ? .85f : j[2] == "field" || j[2] == "arena" ? .35f : 0; red = clampf(-s.red * k, -.12f, .12f); blue = clampf(-s.blue * k, -.10f, .22f);
            float after_light = after(before(s.light) * x), score = 100 * (.36f * clampf(1 - std::fabs(s.light - aim.light) / .30f, 0, 1) + .34f * clampf(s.rich / aim.rich, 0, 1) + .15f * clampf((s.hi - s.lo) / .5f, 0, 1) + .15f * clampf(1 - s.grey, 0, 1));
            snprintf(b, 400, "%s\t%s\t%.3f\t%.3f\t%.3f\t%.3f\t%.3f\t%.3f\t%.3f\t%.3f\t%.3f\t%.3f\t%.3f\t%.1f\t%.3f", j[0].c_str(), j[2].c_str(), s.light, s.hi - s.lo, s.rich, s.grey, s.hues, s.red, s.blue, x, more, red, blue, score, after_light); out[q] = b;
        } });
    for (auto& q : t) q.join(); std::ofstream o(argv[2]); for (auto& s : out) o << s << "\n"; printf("%zu maps measured\n", jobs.size()); return 0;
}
