// Draws models (.pm) into a picture without the game: for judging the craft tools' work close up.
//   model_view OUT.png WIDTH HEIGHT TURN TILT MAGNIFY ROOT[;ROOT...] [--transparent] MODEL.pm[@dx,dy,dz[,turn]] ...
// ROOTs are searched in order for the model's files ("resource/..."). TURN 0 looks along -x (a person's front), 90 along -z.
// MAGNIFY: units over the picture's height, 0 = whatever fits; "MAG,X,Y" looks at that point of the picture plane. The light copies the game's (mod_pbrlighting, shading_cel).
#include "png.h"
#include "mesh.h"
#include <regex>

struct Mat { V3 col{1, 1, 1}; float rough = .5f, metal = 0; int map[4] = {0, 0, 0, 0}; const Image *t0 = 0, *t1 = 0, *t2 = 0; bool srgb = false; float glow = 0; };
struct Part { Mesh m; vector<Mat> mat; vector<std::array<float, 4>> tan; };
static vector<std::string> roots;
static std::string find(const std::string& n) { for (auto& r : roots) { std::ifstream f(r + "/" + n, std::ios::binary); if (f) return r + "/" + n; } throw std::runtime_error("no file " + n); }
static float lin(float v) { return v <= .04045f ? v / 12.92f : std::pow((v + .055f) / 1.055f, 2.4f); }
static float gam(float v) { v = clampf(v, 0, 1); return v <= .0031308f ? v * 12.92f : 1.055f * std::pow(v, 1 / 2.4f) - .055f; }

int main(int argc, char** argv) try {
    if (argc < 9) { fprintf(stderr, "see the head of model_view.cpp\n"); return 1; }
    int W = atoi(argv[2]), H = atoi(argv[3]); float turn = (float)atof(argv[4]) * .0174533f, tilt = (float)atof(argv[5]) * .0174533f, mag = (float)atof(argv[6]); float shift[2] = {0, 0}; bool aim = false; { auto c = std::string(argv[6]).find(','); if (c != std::string::npos) aim = sscanf_s(argv[6] + c, ",%f,%f", shift, shift + 1) == 2; }
    { std::stringstream s(argv[7]); std::string r; while (std::getline(s, r, ';')) roots.push_back(r); }
    CoInitializeEx(0, COINIT_MULTITHREADED); Com<IWICImagingFactory> f;
    ok(CoCreateInstance(CLSID_WICImagingFactory, 0, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&f)), "imaging");
    std::map<std::string, std::unique_ptr<Image>> pics;
    vector<Part> parts;
    bool transparent = std::string(argv[8]) == "--transparent";
    for (int a = transparent ? 9 : 8; a < argc; a++) {
        std::string n = argv[a]; float d[4] = {0, 0, 0, 0}; auto at = n.find('@');
        if (at != std::string::npos) { sscanf_s(n.c_str() + at, "@%f,%f,%f,%f", d, d + 1, d + 2, d + 3); n.resize(at); }
        std::string t; { std::ifstream in(find(n), std::ios::binary); std::stringstream ss; ss << in.rdbuf(); t = ss.str(); }
        std::string dir = n.substr(0, n.rfind('/') + 1); std::smatch m; Part p;
        std::regex_search(t, m, std::regex("modeldata = \"([^\"]+)\"")); p.m = load(find(dir + m[1].str()));
        float c = std::cos(d[3] * .0174533f), s = std::sin(d[3] * .0174533f);
        for (auto& v : p.m.v) { auto r = [&](V3 q) { return V3{q.x * c - q.z * s, q.y, q.x * s + q.z * c}; }; v.p = r(v.p) + V3{d[0], d[1], d[2]}; v.n = r(v.n); }
        std::string body = t.substr(t.find("material")); std::regex blk("\\{([^{}]*)\\}");
        for (std::sregex_iterator i(body.begin(), body.end(), blk), e; i != e; ++i) {
            std::string b = (*i)[1]; Mat k; auto val = [&](const char* key) { std::smatch q; return std::regex_search(b, q, std::regex(std::string(key) + " = ([^\\r\\n]+)")) ? q[1].str() : std::string(); };
            uint32_t u = val("basecol").empty() ? 0xffffffff : (uint32_t)std::stoul(val("basecol"), 0, 16); k.col = {(u >> 24) / 255.f, (u >> 16 & 255) / 255.f, (u >> 8 & 255) / 255.f};
            if (!val("rough").empty()) k.rough = std::stof(val("rough")); if (!val("metal").empty()) k.metal = std::stof(val("metal"));
            uint32_t tm = val("texmap").empty() ? 0 : (uint32_t)std::stoul(val("texmap"), 0, 0); for (int j = 0; j < 4; j++) k.map[j] = tm >> (24 - 8 * j) & 255;
            uint32_t mp = val("mparam").empty() ? 0 : (uint32_t)std::stoul(val("mparam"), 0, 0); k.glow = (mp >> 16 & 255) / 255.f;
            const Image** slot[3] = {&k.t0, &k.t1, &k.t2};
            for (int j = 0; j < 3; j++) { std::string x = val(("texture" + std::to_string(j)).c_str()); if (x.size() < 3 || x[0] != '"') continue;
                x = x.substr(1, x.rfind('"') - 1); std::string full = x[0] == '/' ? x.substr(1) : dir + x; if (j == 0) k.srgb = x.find("_srgb") != std::string::npos;
                auto& im = pics[full]; if (!im) im = std::make_unique<Image>(read(f.p, find(full))); *slot[j] = im.get(); }
            p.mat.push_back(k);
        }
        p.tan = tangents(p.m); parts.push_back(std::move(p));
    }
    V3 fw{-std::cos(turn) * std::cos(tilt), -std::sin(tilt), -std::sin(turn) * std::cos(tilt)}, right = unit(cross(fw, {0, 1, 0})), up = cross(right, fw);
    float lo[2] = {1e9f, 1e9f}, hi[2] = {-1e9f, -1e9f};
    for (auto& p : parts) for (auto& v : p.m.v) { float q[2] = {dot(v.p, right), dot(v.p, up)}; for (int k = 0; k < 2; k++) { lo[k] = std::min(lo[k], q[k]); hi[k] = std::max(hi[k], q[k]); } }
    const int S = 3; int w = W * S, h = H * S; float px = mag > 0 ? h / mag : std::min(w / (hi[0] - lo[0]), h / (hi[1] - lo[1])) * .95f, cx = (lo[0] + hi[0]) / 2, cy = (lo[1] + hi[1]) / 2; if (aim) { cx = shift[0]; cy = shift[1]; }
    vector<float> depth((size_t)w * h, 1e9f); vector<V3> out((size_t)w * h); for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) out[(size_t)y * w + x] = {.28f, .33f, .36f};
    auto tex = [](const Image& im, float u, float v, float* r) { u = (u - std::floor(u)) * im.w - .5f; v = (v - std::floor(v)) * im.h - .5f; int x = (int)std::floor(u), y = (int)std::floor(v); float a = u - x, b = v - y;
        auto A = const_cast<Image&>(im).at(x, y), B = const_cast<Image&>(im).at(x + 1, y), C = const_cast<Image&>(im).at(x, y + 1), D = const_cast<Image&>(im).at(x + 1, y + 1);
        for (int k = 0; k < 4; k++) r[k] = ((A[k] * (1 - a) + B[k] * a) * (1 - b) + (C[k] * (1 - a) + D[k] * a) * b) / 255; };
    V3 sun = unit(right * .55f + up * .75f + fw * -.65f), sky = up; int back = 0;
    for (auto& p : parts) for (size_t s = 0; s < p.m.s.size(); s++) { const Mat& k = p.mat[std::min(s, p.mat.size() - 1)]; auto& ix = p.m.s[s].idx;
        for (size_t i = 0; i < ix.size(); i += 3) {
            const Vert* v[3]; float X[3], Y[3], Z[3]; for (int j = 0; j < 3; j++) { v[j] = &p.m.v[ix[i + j]]; X[j] = w / 2.f + (dot(v[j]->p, right) - cx) * px; Y[j] = h / 2.f - (dot(v[j]->p, up) - cy) * px; Z[j] = dot(v[j]->p, fw); }
            float A = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0]); if (std::fabs(A) < 1e-9f) continue;
            if (A < 0) { back++; }     // (winding is only counted)
            int x0 = std::max(0, (int)std::floor(std::min({X[0], X[1], X[2]}))), x1 = std::min(w - 1, (int)std::ceil(std::max({X[0], X[1], X[2]}))), y0 = std::max(0, (int)std::floor(std::min({Y[0], Y[1], Y[2]}))), y1 = std::min(h - 1, (int)std::ceil(std::max({Y[0], Y[1], Y[2]})));
            for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
                float fx = x + .5f, fy = y + .5f, b1 = ((fx - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (fy - Y[0])) / A, b2 = ((X[1] - X[0]) * (fy - Y[0]) - (fx - X[0]) * (Y[1] - Y[0])) / A, b0 = 1 - b1 - b2;
                if (b0 < 0 || b1 < 0 || b2 < 0) continue; float z = b0 * Z[0] + b1 * Z[1] + b2 * Z[2]; if (z >= depth[(size_t)y * w + x]) continue; depth[(size_t)y * w + x] = z;
                V3 n = unit(v[0]->n * b0 + v[1]->n * b1 + v[2]->n * b2); float uv[2] = {v[0]->uv[0] * b0 + v[1]->uv[0] * b1 + v[2]->uv[0] * b2, v[0]->uv[1] * b0 + v[1]->uv[1] * b1 + v[2]->uv[1] * b2}, c[3], t[4];
                for (int q = 0; q < 3; q++) c[q] = k.col[q] * (v[0]->c[q] * b0 + v[1]->c[q] * b1 + v[2]->c[q] * b2);
                float rough = k.rough, metal = k.metal, ao = 1;
                if (k.t0) { tex(*k.t0, uv[0], uv[1], t); for (int q = 0; q < 3; q++) c[q] *= k.srgb ? lin(t[q]) : t[q]; }
                if (k.t2) { tex(*k.t2, uv[0], uv[1], t); for (int q = 0; q < 4; q++) { if (k.map[q] == 2) rough *= t[q]; if (k.map[q] == 3) metal *= t[q]; if (k.map[q] == 4) ao *= t[q]; } }
                if (k.t1) { tex(*k.t1, uv[0], uv[1], t); float a = t[0] * 2 - 1, b = t[1] * 2 - 1; auto T0 = p.tan[ix[i]], T1 = p.tan[ix[i + 1]], T2 = p.tan[ix[i + 2]]; V3 T{T0[0] * b0 + T1[0] * b1 + T2[0] * b2, T0[1] * b0 + T1[1] * b1 + T2[1] * b2, T0[2] * b0 + T1[2] * b1 + T2[2] * b2};
                    V3 nv = T * a - cross(n, T) * (T0[3] * b); n = unit(n * (1 / (1 + len(nv))) + nv); }
                V3 e = fw * -1; float NoV = std::max(dot(n, e), 1e-3f), r2 = rough * rough * .9975f + .0025f; V3 hh = unit(e + sun); float raw = dot(n, sun), NoL = clampf(raw, 0, 1), NoH = clampf(dot(n, hh), 0, 1), LoH = clampf(dot(sun, hh), 0, 1);
                float wrap = clampf((raw + .22f) / 1.22f, 0, 1); wrap *= wrap * (1.55f - .55f * wrap);
                float d = (NoH * r2 - NoH) * NoH + 1, D = r2 / (3.1416f * d * d), kk = r2 / 2, V = .25f / ((NoL * (1 - kk) + kk) * (NoV * (1 - kk) + kk) + 1e-4f), F5 = std::pow(1 - LoH, 5.f);
                V3 rf = n * (2 * dot(n, e)) - e; float hz = dot(rf, sky), blur = .15f + rough; float env = .12f + .75f * clampf((hz + blur * .5f) / (blur) , 0, 1) * (1 - .4f * clampf(hz, 0, 1)), amb = .30f + .20f * dot(n, sky);
                V3 col; float* o[3] = {&col.x, &col.y, &col.z};
                for (int q = 0; q < 3; q++) { float dif = c[q] * (1 - metal), f0 = .04f + (c[q] - .04f) * metal, fr = f0 + (std::max(1 - rough, f0) - f0) * std::pow(1 - NoV, 5.f);
                    *o[q] = ao * (dif * (amb + wrap * 1.28f) + fr * env + NoL * 3.1f * std::min(D * V, 40.f) * (f0 + (1 - f0) * F5)) + c[q] * k.glow * k.glow * 3; }
                out[(size_t)y * w + x] = col;
            }
        }
    }
    Image im; im.w = W; im.h = H; im.d.resize((size_t)W * H * 4, 255);
    // Straight alpha from the subpixel depth mask, so edges composite on any judge card.
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        float r[3] = {}; int hits = 0;
        for (int j = 0; j < S * S; j++) {
            size_t pixel = (size_t)(y * S + j / S) * w + x * S + j % S;
            if (transparent && depth[pixel] == 1e9f) continue;
            hits++;
            V3 c = out[pixel];
            for (int k = 0; k < 3; k++) r[k] += std::min(c[k], 1.5f);
        }
        for (int k = 0; k < 3; k++) im.at(x, y)[k] = hits ? (uint8_t)std::lround(gam(r[k] / hits) * 255) : 0;
        im.at(x, y)[3] = (uint8_t)std::lround(255.f * hits / (S * S));
    }
    write(f.p, argv[1], im, transparent); size_t tris = 0; for (auto& p : parts) for (auto& s : p.m.s) tris += s.idx.size() / 3;
    printf("%zu triangles, %d of them seen from behind\n", tris, back); return 0;
} catch (std::exception& e) { fprintf(stderr, "%s\n", e.what()); return 1; }
