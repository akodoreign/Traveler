// Gives the game's motions (.mot) smooth in-betweens and some life.
//   motion_remaster JOBS.txt        lines (tab-separated): INPUT.mot  OUTPUT.mot  FINE  FLAGS  st:en:loop:fps;st:en:loop:fps;...
// The old files hold 2 to 8 poses per clip and the engine blends them in straight lines. Every old frame becomes FINE frames
// (the game multiplies its time by FINE, see SK3DObject.sk, so all frame numbers in the data stay as they are):
//  - curves through the poses that ease in and out where a movement turns, and never swing past a pose
//  - a clip that ends where the next one begins used to slide into that one's first pose: now a loop closes on its own
//    first pose and any other clip holds its last one (the clip then ends 1/FINE frame earlier: motion_remaster.py says which)
//  - the back bends in the spine and in the chest instead of in one hinge; the shoulders keep their direction
//  - head (and with flag h the hands) trail a little behind the body; clips that stood still breathe
// Build: tools/cpp/build.bat
#include "mesh.h"
#include <map>

struct Q { double w = 1, x = 0, y = 0, z = 0; };
static Q operator*(Q a, Q b) { return {a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z, a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y, a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x, a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w}; }
static Q conj(Q a) { return {a.w, -a.x, -a.y, -a.z}; }
static Q norm(Q a) { double l = std::sqrt(a.w * a.w + a.x * a.x + a.y * a.y + a.z * a.z); return l < 1e-9 ? Q{} : Q{a.w / l, a.x / l, a.y / l, a.z / l}; }
struct D3 { double x = 0, y = 0, z = 0; };
static D3 operator+(D3 a, D3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static D3 operator-(D3 a, D3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static D3 operator*(D3 a, double s) { return {a.x * s, a.y * s, a.z * s}; }
static double dot(D3 a, D3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static double len(D3 a) { return std::sqrt(dot(a, a)); }
static D3 lg(Q q) { q = norm(q); if (q.w < 0) q = {-q.w, -q.x, -q.y, -q.z}; double s = std::sqrt(q.x * q.x + q.y * q.y + q.z * q.z); if (s < 1e-9) return {}; double a = 2 * std::atan2(s, q.w) / s; return {q.x * a, q.y * a, q.z * a}; }
static Q ex(D3 v) { double a = len(v); if (a < 1e-9) return {}; double s = std::sin(a / 2) / a; return {std::cos(a / 2), v.x * s, v.y * s, v.z * s}; }
static D3 turn(Q q, D3 v) { Q r = q * Q{0, v.x, v.y, v.z} * conj(q); return {r.x, r.y, r.z}; }
static D3 atMost(D3 v, double m) { double l = len(v); return l > m ? v * (m / l) : v; }

struct Pose { D3 p, s{1, 1, 1}; Q q; };
struct Part { std::string name; u8 id, parent; bool pivot; float piv[3], bind[16], length; int start; vector<Pose> k; };
struct Motion { u8 ver; vector<Part> part; vector<u8> rest; };
struct Clip { int st, en; bool loop; double fps; bool tail = false, breathes = false; };

static double halfIn(uint16_t h) { int e = h >> 10 & 31, m = h & 1023; double v = e == 0 ? std::ldexp(m, -24) : e == 31 ? 0 : std::ldexp(1024 + m, e - 25); return h & 0x8000 ? -v : v; }
static uint16_t halfOut(double v) { uint16_t s = v < 0 ? 0x8000 : 0; v = std::fabs(v); if (v < std::ldexp(1, -24)) return s; int e; std::frexp(v, &e); e += 14; if (e <= 0) return s | (uint16_t)std::lround(std::ldexp(v, 24));
    int m = (int)std::lround(std::ldexp(v, 25 - e)); if (m == 2048) { m = 1024; e++; } if (e > 30) return s | 0x7bff; return s | (uint16_t)(e << 10 | (m - 1024)); }
struct Rd { vector<u8> d; size_t o = 0; u8 b() { return d.at(o++); } int s() { int v = b() << 8; v |= b(); return (int16_t)v; } uint32_t i() { uint32_t v = 0; for (int k = 0; k < 4; k++) v = v << 8 | b(); return v; } float f() { uint32_t v = i(); float r; memcpy(&r, &v, 4); return r; } double h() { return halfIn((uint16_t)s()); } std::string t() { int n = s() & 0xffff; std::string r; while (n--) r += (char)b(); return r; } };
struct Wr { vector<u8> d; void b(int v) { d.push_back((u8)v); } void s(int v) { b(v >> 8); b(v); } void i(uint32_t v) { s(v >> 16); s(v & 0xffff); } void f(float v) { uint32_t r; memcpy(&r, &v, 4); i(r); } void t(const std::string& v) { s((int)v.size()); for (char c : v) b(c); } };

static Motion read(const std::string& path) {
    std::ifstream f(path, std::ios::binary); Rd r; r.d.assign(std::istreambuf_iterator<char>(f), {}); if (r.d.size() < 8 || memcmp(r.d.data(), "SMOT", 4)) throw std::runtime_error("not a motion"); r.o = 4;
    Motion m; m.ver = r.b(); int n = r.b();
    for (int i = 0; i < n; i++) { Part p; p.name = r.t(); p.id = r.b(); p.parent = r.b(); p.pivot = r.b() != 0; if (p.pivot) for (auto& v : p.piv) v = r.f(); for (auto& v : p.bind) v = r.f(); p.length = r.f(); p.start = r.s(); int end = r.s(); Pose k;
        for (int j = p.start; j <= end; j++) { int g = r.b(); if (!(g & 1)) k.p.x = r.h(), k.p.y = r.h(), k.p.z = r.h(); if (!(g & 2)) k.s.x = r.h(), k.s.y = r.h(), k.s.z = r.h(); if (!(g & 4)) { Q q; q.w = r.h(); q.x = r.h(); q.y = r.h(); q.z = r.h(); k.q = norm(q); } p.k.push_back(k); }
        if (r.i()) throw std::runtime_error("timeline misread"); m.part.push_back(p); }
    m.rest.assign(r.d.begin() + r.o, r.d.end()); return m;
}
static void write(const Motion& m, const std::string& path, int fine) {
    Wr w; for (char c : {'S', 'M', 'O', 'T'}) w.b(c); w.b(m.ver); w.b((int)m.part.size());
    for (auto& p : m.part) { w.t(p.name); w.b(p.id); w.b(p.parent); w.b(p.pivot); if (p.pivot) for (auto v : p.piv) w.f(v); for (auto v : p.bind) w.f(v); w.f(p.length); w.s(p.start * fine); w.s(p.start * fine + (int)p.k.size() - 1);
        uint16_t was[10]; bool first = true; for (auto& k : p.k) { double v[10] = {k.p.x, k.p.y, k.p.z, k.s.x, k.s.y, k.s.z, k.q.w, k.q.x, k.q.y, k.q.z}; uint16_t h[10]; for (int j = 0; j < 10; j++) h[j] = halfOut(v[j]);
            int g = first ? 0 : (memcmp(h, was, 6) ? 0 : 1) | (memcmp(h + 3, was + 3, 6) ? 0 : 2) | (memcmp(h + 6, was + 6, 8) ? 0 : 4); w.b(g); for (int j = 0; j < 10; j++) if (!(g & (j < 3 ? 1 : j < 6 ? 2 : 4))) w.s(h[j]); memcpy(was, h, 20); first = false; }
        w.i(0); }
    // the custom values gain one more: how much finer the timeline is
    Rd r; r.d = m.rest; int n = r.b(); w.b(n + 1); w.t("fine"); w.s(1); w.f((float)fine); w.d.insert(w.d.end(), m.rest.begin() + 1, m.rest.end());
    std::ofstream f(path, std::ios::binary); f.write((const char*)w.d.data(), w.d.size());
}
// tangent at a pose between the movement that arrives and the one that leaves: none where the movement turns back
static D3 ease(D3 in, D3 out) { double a = len(in), b = len(out); if (a < 1e-6 || b < 1e-6 || dot(in, out) <= 0) return {}; D3 dir = in * (1 / a) + out * (1 / b); double l = len(dir); return dir * (2 * a * b / (a + b) / l * (dot(in, out) / (a * b))); }

static void remaster(Motion& m, int F, const std::string& flags, vector<Clip>& clips) {
    int N = (int)m.part[0].k.size(), base = m.part[0].start; for (auto& c : clips) c.st -= base, c.en -= base;
    // which old frame follows which: -1 = the clip ends here and holds
    vector<int> next(N), prev(N, -1); vector<char> tail(N);
    for (int u = 0; u < N; u++) next[u] = u + 1 < N ? u + 1 : -1;
    for (auto& c : clips) { if (c.en > N - 1 && c.en != N) continue; bool inside = false, begins = c.en == N; for (auto& o : clips) { inside |= o.st < c.en && c.en < o.en; begins |= o.st == c.en; } c.tail = begins && !inside; }
    for (int pass = 0; pass < 2; pass++) for (auto& c : clips) if (c.tail && c.loop == (pass == 1)) { tail[c.en - 1] = 1; next[c.en - 1] = c.loop ? c.st : -1; }
    { vector<const Clip*> by; for (auto& c : clips) if (c.tail && c.loop) by.push_back(&c); std::sort(by.begin(), by.end(), [](auto a, auto b) { return a->en - a->st > b->en - b->st; }); for (auto c : by) next[c->en - 1] = c->st; }     // the shortest loop decides
    for (int u = 0; u < N; u++) if (next[u] == u + 1) prev[u + 1] = u; for (int u = 0; u < N; u++) if (next[u] >= 0 && next[u] != u + 1 && prev[next[u]] < 0) prev[next[u]] = u;
    std::map<std::string, int> at; for (size_t i = 0; i < m.part.size(); i++) at[m.part[i].name] = (int)i;
    vector<vector<Pose>> old; for (auto& p : m.part) old.push_back(p.k);
    int total = (N - 1) * F + 1;
    for (size_t b = 0; b < m.part.size(); b++) { auto& k = old[b]; vector<Pose> r(total); vector<D3> w(N), dp(N);
        for (int u = 0; u < N; u++) if (next[u] >= 0) w[u] = lg(conj(k[u].q) * k[next[u]].q), dp[u] = k[next[u]].p - k[u].p;
        auto tan = [&](int u, const vector<D3>& v) { return prev[u] < 0 || next[u] < 0 ? D3{} : ease(v[prev[u]], v[u]); };
        for (int f = 0; f < total; f++) { int u = f / F, j = f % F, e = next[u]; if (!j || e < 0) { r[f] = k[u]; continue; }
            double t = tail[u] ? (double)j / (F - 1) : (double)j / F, t2 = t * t, t3 = t2 * t, a = t3 - 2 * t2 + t, c = -2 * t3 + 3 * t2, d = t3 - t2;
            r[f].q = norm(k[u].q * ex(tan(u, w) * a + w[u] * c + tan(e, w) * d)); r[f].p = k[u].p + tan(u, dp) * a + dp[u] * c + tan(e, dp) * d; r[f].s = k[u].s * (1 - t) + k[e].s * t; }
        m.part[b].k = r; }
    auto world = [&](int b, int f) { Q q; while (true) { q = m.part[b].k[f].q * q; if (!m.part[b].parent) return norm(q); int up = -1; for (size_t i = 0; i < m.part.size(); i++) if (m.part[i].id == m.part[b].parent - 1) up = (int)i; if (up < 0 || up == b) return norm(q); b = up; } };
    auto has = [&](const char* n) { return at.count(n) > 0; };
    // the back: two bends instead of one
    if (has("spine") && has("chest") && flags.find('s') != std::string::npos) { auto &S = m.part[at["spine"]].k, &C = m.part[at["chest"]].k; Q rest = S[0].q; for (int f = 0; f < total; f++) { D3 bend = lg(conj(rest) * S[f].q); if (len(bend) < .003) continue; Q whole = S[f].q * C[f].q, s2 = norm(rest * ex(bend * .6)); S[f].q = s2; C[f].q = norm(conj(s2) * whole); } }
    // what each fine frame came after, inside its own clip
    vector<int> owner(total, -1); { vector<int> by(clips.size()); for (size_t i = 0; i < by.size(); i++) by[i] = (int)i; std::sort(by.begin(), by.end(), [&](int a, int b) { return clips[a].en - clips[a].st > clips[b].en - clips[b].st; });
        for (int i : by) for (int f = clips[i].st * F; f <= std::min(total - 1, clips[i].en * F - (clips[i].tail ? 1 : 0)); f++) if (owner[f] < 0) owner[f] = i; }        // the shortest clip first
    // trailing: a part keeps a little of the direction its parent had a moment ago
    struct Trail { const char* name; double seconds, gain, most; }; vector<Trail> trail; if (flags.find('d') != std::string::npos) trail = {{"neck", .06, .22, .10}, {"head", .08, .30, .14}}; if (flags.find('h') != std::string::npos) trail.push_back({"handN", .06, .55, .38}), trail.push_back({"handF", .06, .55, .38});
    for (auto& t : trail) if (has(t.name)) { int b = at[t.name], up = -1; for (size_t i = 0; i < m.part.size(); i++) if (m.part[i].id == m.part[b].parent - 1) up = (int)i; if (up < 0) continue;
        vector<Q> W(total), out(total); for (int f = 0; f < total; f++) W[f] = world(up, f);
        for (int f = 0; f < total; f++) { out[f] = m.part[b].k[f].q; int i = owner[f]; if (i < 0) continue; auto& c = clips[i]; int first = c.st * F, last = std::min(total - 1, c.en * F - (c.tail ? 1 : 0)); double back = f - t.seconds * c.fps * F; int span = last - first; if (span < 2) continue;
            D3 sum; for (double part : {.5, 1., 1.5}) { double g = f - (f - back) * part; int h = (int)std::floor(g); if (c.loop) { while (h < first) h += span; } else h = std::max(h, first); sum = sum + lg(conj(W[f]) * W[h]) * (1 / 3.); }
            out[f] = norm(ex(atMost(sum * t.gain, t.most)) * m.part[b].k[f].q); }
        for (int f = 0; f < total; f++) m.part[b].k[f].q = out[f]; }
    // breathing where nobody moved at all
    if (flags.find('b') != std::string::npos && has("chest") && has("neck") && has("head") && has("footN")) {
        auto bindAt = [&](const char* n) { auto& p = m.part[at[n]]; return D3{p.bind[12], p.bind[13], p.bind[14]}; }; D3 up = bindAt("head") - bindAt("footN"), side = bindAt(has("thighF") ? "thighF" : "head") - bindAt("thighN"); up = up * (1 / len(up)); side = side - up * dot(side, up); if (len(side) > 1e-6) { side = side * (1 / len(side));
            for (auto& c : clips) if (c.loop) { bool still = true; for (auto& k : old) for (int u = c.st; u < c.en && still; u++) { int e = std::min(u + 1, c.en - 1); still = len(lg(conj(k[u].q) * k[e].q)) < .02; } if (!still) continue;
                int first = c.st * F, last = std::min(total - 1, c.en * F - (c.tail ? 1 : 0)); if (last - first < 5) continue; c.breathes = true;
                for (int f = first; f <= last; f++) { double a = 6.283185307 * (f - first) / (last - first), in = .5 - .5 * std::cos(a + .35 * std::sin(a)); double sway = std::sin(a);
                    Q body = world(at["chest"], f); D3 s2 = turn(conj(body), turn(world(at["pelvis"], f) * conj(world(at["pelvis"], 0)), side));
                    auto& C = m.part[at["chest"]].k[f].q; C = norm(C * ex(s2 * (-.026 * in) + turn(conj(body), up) * (.010 * sway)));
                    for (auto n : {"neck", "head"}) { auto& H = m.part[at[n]].k[f].q; Q hw = world(at[n], f); H = norm(H * ex(turn(conj(hw), turn(body, s2)) * (.0115 * in) + turn(conj(hw), up) * (-.004 * sway))); } } } } }
}
int main(int argc, char** argv) {
    if (argc < 2) return 1; std::ifstream f(argv[1]); std::string line; int bad = 0;
    while (std::getline(f, line)) try { std::stringstream ss(line); std::string in, out, fine, flags, list, c; std::getline(ss, in, '\t'); std::getline(ss, out, '\t'); std::getline(ss, fine, '\t'); std::getline(ss, flags, '\t'); std::getline(ss, list, '\t'); vector<Clip> clips; std::stringstream cs(list);
        while (std::getline(cs, c, ';')) { Clip k{}; int lp = 0; if (sscanf(c.c_str(), "%d:%d:%d:%lf", &k.st, &k.en, &lp, &k.fps) == 4) { k.loop = lp; clips.push_back(k); } }
        Motion m = read(in); int F = std::stoi(fine); size_t was = m.part[0].k.size(); remaster(m, F, flags, clips); write(m, out, F); printf("%s\t%zu -> %zu\ttail", out.c_str(), was, m.part[0].k.size()); for (auto& k : clips) if (k.tail) printf(" %d:%d", k.st + m.part[0].start, k.en + m.part[0].start); printf("\tbreath"); for (auto& k : clips) if (k.breathes) printf(" %d:%d", k.st + m.part[0].start, k.en + m.part[0].start); printf("\n");
    } catch (std::exception& e) { bad++; printf("FAILED %s\n", e.what()); }
    return bad ? 2 : 0;
}
