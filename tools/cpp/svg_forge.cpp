// Our own SVG renderer: turns the drawings of tools/svg into the game's icon atlas and pictures.
//
//   svg_forge png   IN.svg OUT.png WIDTH [HEIGHT]
//   svg_forge jobs  LIST.txt                 lines: "png|IN.svg|OUT.png|W|H"
//                                            and    "atlas|OUT (without ending)|SIZE|CELLS.txt"  (CELLS: "HEX|IN.svg[|W]")
//
// Understands: svg g defs use symbol path rect circle ellipse line polyline polygon, transforms, fill / stroke (caps, joins,
// dashes, both fill rules), linear and radial gradients, opacity, clipPath, mask, and filters (morphology, blur, offset,
// flood, composite, merge, colour matrix, drop shadow) - all in sRGB. Everything is drawn 6 to 8 times larger, with exact
// coverage across and 5 sub-lines down, then reduced with a sharp Lanczos kernel, so thin lines stay clean at 24 pixels.
#include "png.h"
#include <map>
#include <memory>
#include <mutex>
#include <functional>
#include <filesystem>
#include <cstring>
using std::string; using std::map;
typedef std::array<float, 4> F4;

// ------------------------------------------------------------------------------------------------ the document
struct Node { string tag; map<string, string> a; vector<std::unique_ptr<Node>> kids; Node* up = nullptr;
    const string* get(const string& k) const { auto i = a.find(k); return i == a.end() ? nullptr : &i->second; } };
struct Doc { std::unique_ptr<Node> root; map<string, Node*> ids; };

static Doc parseXml(const string& s) {
    Doc d; d.root = std::make_unique<Node>(); Node* cur = d.root.get(); size_t i = 0, n = s.size();
    auto sp = [&] { while (i < n && isspace((unsigned char)s[i])) i++; };
    while (i < n) {
        if (s[i] != '<') { i++; continue; }
        if (!s.compare(i, 4, "<!--")) { i = s.find("-->", i); if (i == string::npos) break; i += 3; continue; }
        if (s[i + 1] == '?' || s[i + 1] == '!') { i = s.find('>', i) + 1; continue; }
        if (s[i + 1] == '/') { i = s.find('>', i) + 1; if (cur->up) cur = cur->up; continue; }
        i++; auto k = std::make_unique<Node>(); size_t b = i;
        while (i < n && !isspace((unsigned char)s[i]) && s[i] != '>' && s[i] != '/') i++;
        k->tag = s.substr(b, i - b); bool close = false;
        for (;;) {
            sp(); if (i >= n) throw std::runtime_error("the SVG ends inside a tag");
            if (s[i] == '/') { close = true; i++; continue; }
            if (s[i] == '>') { i++; break; }
            b = i; while (i < n && s[i] != '=' && !isspace((unsigned char)s[i])) i++;
            string key = s.substr(b, i - b); sp(); if (s[i] != '=') throw std::runtime_error("attribute without a value: " + key);
            i++; sp(); char q = s[i++]; b = i; while (i < n && s[i] != q) i++;
            k->a[key] = s.substr(b, i - b); i++;
        }
        if (auto st = k->get("style")) {                                                    // style="a:b;c:d" -> attributes
            std::stringstream ss(*st); string kv;
            while (std::getline(ss, kv, ';')) { size_t c = kv.find(':'); if (c == string::npos) continue; size_t x = kv.find_first_not_of(" \n\t"), y = kv.find_first_not_of(' ', c + 1); if (y != string::npos) k->a[kv.substr(x, c - x)] = kv.substr(y); }
        }
        k->up = cur; Node* p = k.get(); if (auto id = p->get("id")) d.ids[*id] = p;
        cur->kids.push_back(std::move(k)); if (!close) cur = p;
    }
    return d;
}

// ------------------------------------------------------------------------------------------------ numbers, matrices
struct Num { const char* p; explicit Num(const string& s) : p(s.c_str()) {}
    void skip() { while (*p && (isspace((unsigned char)*p) || *p == ',')) p++; }
    bool more() { skip(); return *p && (isdigit((unsigned char)*p) || *p == '-' || *p == '+' || *p == '.'); }
    float next() { skip(); char* e; float v = strtof(p, &e); if (e == p) throw std::runtime_error(string("a number was expected at: ") + string(p).substr(0, 30)); p = e; return v; }
    float flag() { skip(); float v = *p == '1' ? 1.f : 0.f; p++; return v; } };
static float num(const Node* n, const char* k, float d = 0) { auto v = n->get(k); if (!v) return d; float f = strtof(v->c_str(), nullptr); return !v->empty() && v->back() == '%' ? f / 100 : f; }
struct M { float a = 1, b = 0, c = 0, d = 1, e = 0, f = 0;                                  // x' = ax + cy + e, y' = bx + dy + f
    M operator*(const M& o) const { return { a * o.a + c * o.b, b * o.a + d * o.b, a * o.c + c * o.d, b * o.c + d * o.d, a * o.e + c * o.f + e, b * o.e + d * o.f + f }; }
    void at(float x, float y, float& X, float& Y) const { X = a * x + c * y + e; Y = b * x + d * y + f; }
    float scale() const { return std::sqrt(std::abs(a * d - b * c)); }
    M inv() const { float k = a * d - b * c; if (std::abs(k) < 1e-12f) return {}; k = 1 / k; return { d * k, -b * k, -c * k, a * k, (c * f - d * e) * k, (b * e - a * f) * k }; } };
static M transform(const string* s) {
    M m; if (!s) return m; size_t i = 0;
    while ((i = s->find_first_of("mtrs", i)) != string::npos) {
        size_t o = s->find('(', i), c = s->find(')', o); if (o == string::npos || c == string::npos) break;
        string f = s->substr(i, o - i); f = f.substr(0, f.find(' ')); Num q(*s); q.p = s->c_str() + o + 1; vector<float> v; string body = s->substr(o + 1, c - o - 1); Num b(body); while (b.more()) v.push_back(b.next());
        v.resize(std::max<size_t>(v.size(), 1)); const float R = 3.14159265f / 180; M t;
        if (f == "matrix" && v.size() > 5) t = { v[0], v[1], v[2], v[3], v[4], v[5] };
        else if (f == "translate") { t.e = v[0]; t.f = v.size() > 1 ? v[1] : 0; }
        else if (f == "scale") { t.a = v[0]; t.d = v.size() > 1 ? v[1] : v[0]; }
        else if (f == "rotate") { float a = v[0] * R, C = cos(a), S = sin(a); t = { C, S, -S, C, 0, 0 }; if (v.size() > 2) t = M{ 1, 0, 0, 1, v[1], v[2] } * t * M{ 1, 0, 0, 1, -v[1], -v[2] }; }
        else if (f == "skewX") t.c = tan(v[0] * R);
        else if (f == "skewY") t.b = tan(v[0] * R);
        m = m * t; i = c;
    }
    return m;
}
static bool colour(string s, F4& c) {
    static const map<string, uint32_t> names = { {"black",0},{"white",0xffffff},{"red",0xff0000},{"gold",0xffd700},{"gray",0x808080},{"none",0} };
    while (!s.empty() && s.back() == ' ') s.pop_back();
    if (s == "none" || s.empty()) return false;
    uint32_t v = 0; float al = 1;
    if (s[0] == '#') {
        v = strtoul(s.c_str() + 1, nullptr, 16);
        if (s.size() == 4) v = ((v >> 8 & 15) * 17) << 16 | ((v >> 4 & 15) * 17) << 8 | (v & 15) * 17;
        else if (s.size() == 9) { al = (v & 255) / 255.f; v >>= 8; }
    } else if (!s.compare(0, 3, "rgb")) { Num q(s); q.p = strchr(s.c_str(), '(') + 1; float r = q.next(), g = q.next(), b = q.next(); if (q.more()) al = q.next(); c = { r / 255, g / 255, b / 255, al }; return true; }
    else { auto i = names.find(s); if (i == names.end()) throw std::runtime_error("unknown colour " + s); v = i->second; }
    c = { (v >> 16 & 255) / 255.f, (v >> 8 & 255) / 255.f, (v & 255) / 255.f, al }; return true;
}

// ------------------------------------------------------------------------------------------------ shapes
struct P2 { float x, y; };
struct Line { vector<P2> p; bool closed = false; };
typedef vector<Line> Shape;

static void curve(Line& l, P2 a, P2 b, P2 c, P2 d, float tol) {
    float len = std::hypot(b.x - a.x, b.y - a.y) + std::hypot(c.x - b.x, c.y - b.y) + std::hypot(d.x - c.x, d.y - c.y);
    int n = std::clamp((int)(std::sqrt(len / tol) * 1.6f) + 2, 4, 200);
    for (int i = 1; i <= n; i++) { float t = (float)i / n, u = 1 - t; float k0 = u * u * u, k1 = 3 * u * u * t, k2 = 3 * u * t * t, k3 = t * t * t; l.p.push_back({ k0 * a.x + k1 * b.x + k2 * c.x + k3 * d.x, k0 * a.y + k1 * b.y + k2 * c.y + k3 * d.y }); }
}
static void arc(Line& l, P2 p0, float rx, float ry, float rot, bool big, bool sweep, P2 p1, float tol) {
    rx = std::abs(rx); ry = std::abs(ry); if (rx < 1e-6f || ry < 1e-6f || (p0.x == p1.x && p0.y == p1.y)) { l.p.push_back(p1); return; }
    float ph = rot * 3.14159265f / 180, C = cos(ph), S = sin(ph), dx = (p0.x - p1.x) / 2, dy = (p0.y - p1.y) / 2, x = C * dx + S * dy, y = -S * dx + C * dy;
    float k = x * x / (rx * rx) + y * y / (ry * ry); if (k > 1) { rx *= std::sqrt(k); ry *= std::sqrt(k); }
    float q = std::max(0.f, (rx * rx * ry * ry - rx * rx * y * y - ry * ry * x * x) / (rx * rx * y * y + ry * ry * x * x)); q = std::sqrt(q) * (big == sweep ? -1 : 1);
    float cx1 = q * rx * y / ry, cy1 = -q * ry * x / rx, cx = C * cx1 - S * cy1 + (p0.x + p1.x) / 2, cy = S * cx1 + C * cy1 + (p0.y + p1.y) / 2;
    float a0 = atan2((y - cy1) / ry, (x - cx1) / rx), a1 = atan2((-y - cy1) / ry, (-x - cx1) / rx), da = a1 - a0, PI2 = 6.2831853f;
    if (sweep && da < 0) da += PI2; if (!sweep && da > 0) da -= PI2;
    int n = std::clamp((int)(std::abs(da) * std::sqrt(std::max(rx, ry) / tol)) + 2, 4, 240);
    for (int i = 1; i <= n; i++) { float a = a0 + da * i / n, X = rx * cos(a), Y = ry * sin(a); l.p.push_back({ C * X - S * Y + cx, S * X + C * Y + cy }); }
    l.p.back() = p1;
}
static Shape path(const string& s, float tol) {
    Shape out; Num q(s); char cmd = 0; P2 c{ 0,0 }, st{ 0,0 }, last{ 0,0 }; char prev = 0;
    auto cur = [&]() -> Line& { if (out.empty() || out.back().closed) { out.push_back({}); out.back().p.push_back(c); } return out.back(); };
    for (;;) {
        q.skip(); if (!*q.p) break;
        if (isalpha((unsigned char)*q.p)) cmd = *q.p++; else if (cmd == 'M') cmd = 'L'; else if (cmd == 'm') cmd = 'l';
        bool r = islower((unsigned char)cmd); float ox = r ? c.x : 0, oy = r ? c.y : 0; char u = (char)toupper(cmd);
        auto pt = [&] { float x = q.next(), y = q.next(); return P2{ x + ox, y + oy }; };
        if (u == 'M') { c = st = pt(); out.push_back({}); out.back().p.push_back(c); }
        else if (u == 'Z') { if (!out.empty()) out.back().closed = true; c = st; }
        else if (u == 'L') { P2 p = pt(); cur().p.push_back(p); c = p; }
        else if (u == 'H') { float x = q.next() + ox; cur().p.push_back({ x, c.y }); c.x = x; }
        else if (u == 'V') { float y = q.next() + oy; cur().p.push_back({ c.x, y }); c.y = y; }
        else if (u == 'C' || u == 'S') { P2 b = u == 'C' ? pt() : (prev == 'C' || prev == 'S') ? P2{ 2 * c.x - last.x, 2 * c.y - last.y } : c; P2 d = pt(), e = pt(); curve(cur(), c, b, d, e, tol); last = d; c = e; }
        else if (u == 'Q' || u == 'T') { P2 b = u == 'Q' ? pt() : (prev == 'Q' || prev == 'T') ? P2{ 2 * c.x - last.x, 2 * c.y - last.y } : c; P2 e = pt(); curve(cur(), c, { c.x + (b.x - c.x) * 2 / 3, c.y + (b.y - c.y) * 2 / 3 }, { e.x + (b.x - e.x) * 2 / 3, e.y + (b.y - e.y) * 2 / 3 }, e, tol); last = b; c = e; }
        else if (u == 'A') { float rx = q.next(), ry = q.next(), ro = q.next(); bool b = q.flag() > 0, w = q.flag() > 0; P2 e = pt(); arc(cur(), c, rx, ry, ro, b, w, e, tol); c = e; }
        else throw std::runtime_error(string("unknown path command ") + cmd);
        prev = u;
    }
    return out;
}
static Shape shapeOf(const Node* n, float tol) {
    const string& t = n->tag; Shape s;
    if (t == "path") { if (auto d = n->get("d")) s = path(*d, tol); }
    else if (t == "polygon" || t == "polyline") { if (auto d = n->get("points")) { Num q(*d); Line l; while (q.more()) { float x = q.next(), y = q.next(); l.p.push_back({ x, y }); } l.closed = t == "polygon"; s.push_back(l); } }
    else if (t == "line") { Line l; l.p = { { num(n, "x1"), num(n, "y1") }, { num(n, "x2"), num(n, "y2") } }; s.push_back(l); }
    else if (t == "circle" || t == "ellipse") {
        float cx = num(n, "cx"), cy = num(n, "cy"), rx = t == "circle" ? num(n, "r") : num(n, "rx"), ry = t == "circle" ? rx : num(n, "ry"); if (rx <= 0 || ry <= 0) return s;
        Line l; l.p.push_back({ cx + rx, cy }); arc(l, { cx + rx, cy }, rx, ry, 0, false, true, { cx - rx, cy }, tol); arc(l, { cx - rx, cy }, rx, ry, 0, false, true, { cx + rx, cy }, tol); l.p.pop_back(); l.closed = true; s.push_back(l);
    } else if (t == "rect") {
        float x = num(n, "x"), y = num(n, "y"), w = num(n, "width"), h = num(n, "height"), rx = num(n, "rx", -1), ry = num(n, "ry", -1); if (rx < 0) rx = ry; if (ry < 0) ry = rx; rx = std::clamp(rx, 0.f, w / 2); ry = std::clamp(ry, 0.f, h / 2);
        Line l; l.closed = true;
        if (rx <= 0) l.p = { { x,y },{ x + w,y },{ x + w,y + h },{ x,y + h } };
        else { l.p.push_back({ x + rx, y }); auto side = [&](float ax, float ay, float bx, float by) { l.p.push_back({ ax, ay }); arc(l, { ax, ay }, rx, ry, 0, false, true, { bx, by }, tol); };
            side(x + w - rx, y, x + w, y + ry); side(x + w, y + h - ry, x + w - rx, y + h); side(x + rx, y + h, x, y + h - ry); side(x, y + ry, x + rx, y); }
        s.push_back(l);
    }
    return s;
}
// The outline of a stroke as pieces that all turn the same way (so the non-zero rule joins them).
static Shape strokeOf(const Shape& in, float w, const string& cap, const string& join, float miter, const vector<float>& dash, float doff, float tol) {
    Shape out; float h = w / 2;
    auto piece = [&](vector<P2> p) { float a = 0; for (size_t i = 0; i < p.size(); i++) { auto& u = p[i]; auto& v = p[(i + 1) % p.size()]; a += u.x * v.y - v.x * u.y; } if (a < 0) std::reverse(p.begin(), p.end()); Line l; l.p = std::move(p); l.closed = true; out.push_back(std::move(l)); };
    auto disc = [&](P2 c) { int n = std::clamp((int)(6.3f * std::sqrt(h / tol)), 8, 80); vector<P2> p; for (int i = 0; i < n; i++) { float a = 6.2831853f * i / n; p.push_back({ c.x + h * cos(a), c.y + h * sin(a) }); } piece(p); };
    Shape work;
    if (dash.empty()) work = in; else for (auto& l : in) {
        vector<P2> p = l.p; if (l.closed && !p.empty()) p.push_back(p[0]); size_t di = 0; float left = dash[0]; bool on = true; float o = doff; while (o > 0) { if (o >= left) { o -= left; di = (di + 1) % dash.size(); left = dash[di]; on = !on; } else { left -= o; o = 0; } }
        Line c; if (on && !p.empty()) c.p.push_back(p[0]);
        for (size_t i = 1; i < p.size(); i++) { P2 a = p[i - 1], b = p[i]; float L = std::hypot(b.x - a.x, b.y - a.y), t = 0; if (L < 1e-9f) continue;
            while (L - t > left) { t += left; P2 m{ a.x + (b.x - a.x) * t / L, a.y + (b.y - a.y) * t / L }; if (on) { c.p.push_back(m); work.push_back(c); c.p.clear(); } else { c.p.clear(); c.p.push_back(m); } on = !on; di = (di + 1) % dash.size(); left = std::max(dash[di], 1e-3f); }
            left -= L - t; if (on) c.p.push_back(b); }
        if (on && c.p.size() > 1) work.push_back(c);
    }
    for (auto& l : work) {
        vector<P2> p; for (auto& q : l.p) if (p.empty() || std::hypot(q.x - p.back().x, q.y - p.back().y) > 1e-5f) p.push_back(q);
        bool closed = l.closed; if (closed && p.size() > 1 && std::hypot(p[0].x - p.back().x, p[0].y - p.back().y) < 1e-5f) p.pop_back();
        size_t n = p.size(); if (!n) continue; if (n == 1) { if (cap == "round") disc(p[0]); continue; } if (n == 2) closed = false;
        size_t segs = closed ? n : n - 1; vector<P2> dir(segs);
        for (size_t i = 0; i < segs; i++) { P2 a = p[i], b = p[(i + 1) % n]; float L = std::hypot(b.x - a.x, b.y - a.y); dir[i] = { (b.x - a.x) / L, (b.y - a.y) / L }; }
        for (size_t i = 0; i < segs; i++) { P2 a = p[i], b = p[(i + 1) % n], d = dir[i]; if (cap == "square" && !closed) { if (i == 0) { a.x -= d.x * h; a.y -= d.y * h; } if (i + 1 == segs) { b.x += d.x * h; b.y += d.y * h; } }
            float nx = -d.y * h, ny = d.x * h; piece({ { a.x + nx, a.y + ny },{ b.x + nx, b.y + ny },{ b.x - nx, b.y - ny },{ a.x - nx, a.y - ny } }); }
        for (size_t i = closed ? 0 : 1; i < (closed ? n : n - 1); i++) {
            P2 c = p[i], u = dir[(i + segs - 1) % segs], v = dir[i % segs]; float cr = u.x * v.y - u.y * v.x, dt = u.x * v.x + u.y * v.y; if (std::abs(cr) < 1e-4f && dt > 0) continue;
            if (join == "round" || (dt > 0.985f)) { disc(c); continue; }
            float s = cr > 0 ? -1.f : 1.f; P2 a{ c.x - u.y * h * s, c.y + u.x * h * s }, b{ c.x - v.y * h * s, c.y + v.x * h * s }; float half = std::sqrt(std::max(1e-6f, (1 + dt) / 2));      // cos of half the turn
            if (join != "bevel" && 1 / half <= miter) { P2 m{ a.x + b.x - 2 * c.x, a.y + b.y - 2 * c.y }; float ml = std::hypot(m.x, m.y); if (ml > 1e-6f) { float k = h / half / ml; piece({ c, a, { c.x + m.x * k, c.y + m.y * k }, b }); continue; } }
            piece({ c, a, b });
        }
        if (!closed && cap == "round") { disc(p[0]); disc(p[n - 1]); }
    }
    return out;
}

// ------------------------------------------------------------------------------------------------ pixels
struct Layer { int w, h; vector<F4> p; Layer(int W, int H) : w(W), h(H), p((size_t)W * H, F4{ 0,0,0,0 }) {} };      // premultiplied sRGB
struct Mask { int w, h; vector<float> p; Mask(int W, int H, float v = 0) : w(W), h(H), p((size_t)W * H, v) {} };

static Mask fillMask(const Shape& s, const M& m, bool evenodd, int W, int H) {
    struct E { float x0, y0, x1, y1; int d; }; vector<E> es; float lo = 1e9f, hi = -1e9f;
    for (auto& l : s) { size_t n = l.p.size(); if (n < 2) continue; for (size_t i = 0; i < n; i++) { P2 a = l.p[i], b = l.p[(i + 1) % n]; E e; m.at(a.x, a.y, e.x0, e.y0); m.at(b.x, b.y, e.x1, e.y1); lo = std::min({ lo, e.y0, e.y1 }); hi = std::max({ hi, e.y0, e.y1 }); if (e.y0 == e.y1) continue; e.d = 1; if (e.y0 > e.y1) { std::swap(e.x0, e.x1); std::swap(e.y0, e.y1); e.d = -1; } es.push_back(e); } }
    Mask k(W, H); const int SUB = 5; int y0 = std::max(0, (int)std::floor(lo)), y1 = std::min(H, (int)std::ceil(hi)); if (y0 >= y1) return k;
    vector<vector<int>> row(y1 - y0); for (int i = 0; i < (int)es.size(); i++) { int a = std::max(y0, (int)std::floor(es[i].y0)), b = std::min(y1 - 1, (int)std::floor(es[i].y1)); for (int y = a; y <= b; y++) row[y - y0].push_back(i); }
    vector<std::pair<float, int>> x; vector<float> add(W + 2);
    for (int y = y0; y < y1; y++) {
        if (row[y - y0].empty()) continue; float* o = &k.p[(size_t)y * W];
        for (int q = 0; q < SUB; q++) {
            float Y = y + (q + 0.5f) / SUB; x.clear();
            for (int i : row[y - y0]) { auto& e = es[i]; if (Y >= e.y0 && Y < e.y1) x.push_back({ e.x0 + (e.x1 - e.x0) * (Y - e.y0) / (e.y1 - e.y0), e.d }); }
            std::sort(x.begin(), x.end()); int wn = 0;
            for (size_t i = 0; i + 1 < x.size(); i++) {
                wn += x[i].second; if (evenodd ? !(i % 2 == 0) : wn == 0) continue; float a = std::clamp(x[i].first, 0.f, (float)W), b = std::clamp(x[i + 1].first, 0.f, (float)W); if (b <= a) continue;
                int ia = (int)a, ib = (int)b; if (ia == ib) { o[ia] += b - a; continue; } o[ia] += ia + 1 - a; for (int j = ia + 1; j < ib; j++) o[j] += 1; if (ib < W) o[ib] += b - ib;
            }
        }
        for (int j = 0; j < W; j++) o[j] = std::min(1.f, o[j] / SUB);
    }
    return k;
}
static void over(F4& d, const F4& s) { float k = 1 - s[3]; for (int i = 0; i < 4; i++) d[i] = s[i] + d[i] * k; }
struct Stop { float o; F4 c; };
struct Paint { int kind = 0; F4 c{ 0,0,0,1 }; vector<Stop> st; M inv; float x1 = 0, y1 = 0, x2 = 0, y2 = 0, r = 0, fx = 0, fy = 0; int spread = 0;
    F4 ramp(float t) const { if (spread == 1) { t = std::abs(std::fmod(t, 2.f)); if (t > 1) t = 2 - t; } else if (spread == 2) t -= std::floor(t);
        if (t <= st[0].o) return st[0].c; for (size_t i = 1; i < st.size(); i++) if (t <= st[i].o) { float k = (t - st[i - 1].o) / std::max(1e-6f, st[i].o - st[i - 1].o); F4 r; for (int j = 0; j < 4; j++) r[j] = st[i - 1].c[j] + (st[i].c[j] - st[i - 1].c[j]) * k; return r; } return st.back().c; }
    F4 at(float X, float Y) const { if (kind == 1) return c; float x, y; inv.at(X, Y, x, y);
        if (kind == 2) { float dx = x2 - x1, dy = y2 - y1, L = dx * dx + dy * dy; return ramp(L > 0 ? ((x - x1) * dx + (y - y1) * dy) / L : 1); }
        float dx = x - fx, dy = y - fy, cx = x1 - fx, cy = y1 - fy, A = dx * dx + dy * dy, B = dx * cx + dy * cy, C = cx * cx + cy * cy - r * r; if (A < 1e-12f) return ramp(0); float D = B * B - A * C; float s = (B + std::sqrt(std::max(0.f, D))) / A; return ramp(s > 0 ? 1 / s : 1); } };

struct Style { string fill = "black", stroke = "none", cap = "butt", join = "miter", rule = "nonzero", clipRule = "nonzero"; float sw = 1, fo = 1, so = 1, miter = 4, doff = 0; vector<float> dash; F4 cur{ 0,0,0,1 }; };

static void boxBlur(vector<float>& v, int w, int h, float sx, float sy) {
    auto pass = [](float* p, int n, int stride, float s, vector<float>& t) { if (s < 0.05f) return; float r = std::sqrt(4 * s * s + 1) / 2 - 0.5f; int R = (int)r; float f = r - R, k = 1 / (2 * r + 1); t.resize(n + 2 * R + 4); // three box passes with a soft edge
        for (int q = 0; q < 3; q++) { for (int i = 0; i < n; i++) t[i] = p[(size_t)i * stride]; double sum = 0; auto g = [&](int i) { return i < 0 || i >= n ? 0.f : t[i]; }; for (int i = -R; i <= R; i++) sum += g(i);
            for (int i = 0; i < n; i++) { p[(size_t)i * stride] = ((float)sum + f * (g(i - R - 1) + g(i + R + 1))) * k; sum += g(i + R + 1) - g(i - R); } } };
    vector<float> t; for (int y = 0; y < h; y++) pass(&v[(size_t)y * w], w, 1, sx, t); for (int x = 0; x < w; x++) pass(&v[x], h, w, sy, t);
}
static Layer blur(const Layer& a, float s) { Layer o(a.w, a.h); vector<float> v(a.p.size()); for (int k = 0; k < 4; k++) { for (size_t i = 0; i < v.size(); i++) v[i] = a.p[i][k]; boxBlur(v, a.w, a.h, s, s); for (size_t i = 0; i < v.size(); i++) o.p[i][k] = v[i]; } return o; }
// distance (in pixels) to the nearest covered pixel: rounds the ink line evenly at every corner
static vector<float> distance(const Layer& a, bool inside) {
    int w = a.w, h = a.h; const float INF = 1e12f; vector<float> d(a.p.size());
    for (size_t i = 0; i < d.size(); i++) { float v = inside ? 1 - a.p[i][3] : a.p[i][3]; d[i] = v >= 0.5f ? 0.f : INF; }
    auto line = [&](float* p, int n, int st) { vector<float> f(n), z(n + 1); vector<int> v(n); for (int i = 0; i < n; i++) f[i] = p[(size_t)i * st]; int k = 0; v[0] = 0; z[0] = -INF; z[1] = INF;
        for (int q = 1; q < n; q++) { float s; for (;;) { s = ((f[q] + (float)q * q) - (f[v[k]] + (float)v[k] * v[k])) / (2.f * q - 2.f * v[k]); if (s <= z[k] && k > 0) k--; else break; } if (s <= z[k]) { v[k] = q; z[k + 1] = INF; continue; } k++; v[k] = q; z[k] = s; z[k + 1] = INF; }
        k = 0; for (int q = 0; q < n; q++) { while (z[k + 1] < q) k++; float e = (float)(q - v[k]); p[(size_t)q * st] = std::min(INF, e * e + f[v[k]]); } };
    for (int x = 0; x < w; x++) line(&d[x], h, w); for (int y = 0; y < h; y++) line(&d[(size_t)y * w], w, 1);
    for (auto& v : d) v = std::sqrt(v); return d;
}

// ------------------------------------------------------------------------------------------------ the renderer
struct Renderer {
    const Doc& doc; int W, H; int depth = 0;
    Renderer(const Doc& d, int w, int h) : doc(d), W(w), H(h) {}
    const Node* ref(const string& s) const { size_t a = s.find('#'), b = s.find(')'); if (a == string::npos) return nullptr; string id = s.substr(a + 1, (b == string::npos ? s.size() : b) - a - 1); while (!id.empty() && (id.back() == '\'' || id.back() == '"')) id.pop_back(); auto i = doc.ids.find(id); if (i == doc.ids.end()) throw std::runtime_error("missing #" + id); return i->second; }
    static Style inherit(Style s, const Node* n) {
        auto set = [&](const char* k, string& v) { if (auto x = n->get(k)) if (*x != "inherit") v = *x; }; auto setf = [&](const char* k, float& v) { if (auto x = n->get(k)) v = strtof(x->c_str(), nullptr); };
        set("fill", s.fill); set("stroke", s.stroke); set("stroke-linecap", s.cap); set("stroke-linejoin", s.join); set("fill-rule", s.rule); set("clip-rule", s.clipRule);
        setf("stroke-width", s.sw); setf("fill-opacity", s.fo); setf("stroke-opacity", s.so); setf("stroke-miterlimit", s.miter); setf("stroke-dashoffset", s.doff);
        if (auto c = n->get("color")) colour(*c, s.cur);
        if (auto d = n->get("stroke-dasharray")) { s.dash.clear(); if (*d != "none") { Num q(*d); while (q.more()) s.dash.push_back(q.next()); if (s.dash.size() % 2) { auto c = s.dash; s.dash.insert(s.dash.end(), c.begin(), c.end()); } } }
        return s;
    }
    bool paint(const string& v, const Style& st, const M& m, const Shape& s, Paint& p) const {
        if (v == "none") return false; if (v == "currentColor") { p.kind = 1; p.c = st.cur; return true; }
        if (v.compare(0, 4, "url(")) { p.kind = 1; return colour(v, p.c); }
        const Node* g = ref(v); const Node* src = g; vector<const Node*> chain; while (src) { chain.push_back(src); auto h = src->get("href"); if (!h) h = src->get("xlink:href"); src = h && chain.size() < 6 ? ref(*h) : nullptr; }
        auto at = [&](const char* k) -> const string* { for (auto n : chain) if (auto x = n->get(k)) return x; return nullptr; }; auto f = [&](const char* k, float d) { auto x = at(k); if (!x) return d; float q = strtof(x->c_str(), nullptr); return x->back() == '%' ? q / 100 : q; };
        for (auto n : chain) { for (auto& k : n->kids) if (k->tag == "stop") { F4 c{ 0,0,0,1 }; if (auto x = k->get("stop-color")) if (!colour(*x, c)) c = { 0,0,0,0 }; c[3] *= num(k.get(), "stop-opacity", 1); p.st.push_back({ num(k.get(), "offset"), c }); } if (!p.st.empty()) break; }
        if (p.st.empty()) return false;
        M u; auto gu = at("gradientUnits"); if (!gu || *gu != "userSpaceOnUse") { float a = 1e9f, b = 1e9f, c = -1e9f, d = -1e9f; for (auto& l : s) for (auto& q : l.p) { a = std::min(a, q.x); b = std::min(b, q.y); c = std::max(c, q.x); d = std::max(d, q.y); } u = { std::max(c - a, 1e-3f), 0, 0, std::max(d - b, 1e-3f), a, b }; }
        p.inv = (m * u * transform(at("gradientTransform"))).inv(); if (auto x = at("spreadMethod")) p.spread = *x == "reflect" ? 1 : *x == "repeat" ? 2 : 0;
        if (g->tag == "linearGradient") { p.kind = 2; p.x1 = f("x1", 0); p.y1 = f("y1", 0); p.x2 = f("x2", 1); p.y2 = f("y2", 0); }
        else { p.kind = 3; p.x1 = f("cx", .5f); p.y1 = f("cy", .5f); p.r = f("r", .5f); p.fx = f("fx", p.x1); p.fy = f("fy", p.y1); }
        return true;
    }
    void put(Layer& L, const Mask& k, const Paint& p, float op) const { for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { float a = k.p[(size_t)y * W + x]; if (a <= 0) continue; F4 c = p.at(x + .5f, y + .5f); a *= c[3] * op; over(L.p[(size_t)y * W + x], { c[0] * a, c[1] * a, c[2] * a, a }); } }
    void clipShape(const Node* n, const M& m, const Style& up, Mask& out) const {
        Style st = inherit(up, n); M t = m * transform(n->get("transform")); if (n->tag == "g" || n->tag == "clipPath") { for (auto& k : n->kids) clipShape(k.get(), t, st, out); return; }
        if (n->tag == "use") { auto h = n->get("href"); if (!h) h = n->get("xlink:href"); if (h) clipShape(ref(*h), t * M{ 1,0,0,1,num(n,"x"),num(n,"y") }, st, out); return; }
        Shape s = shapeOf(n, 0.12f / std::max(0.01f, t.scale())); if (s.empty()) return; Mask k = fillMask(s, t, st.clipRule == "evenodd", W, H); for (size_t i = 0; i < k.p.size(); i++) out.p[i] = std::max(out.p[i], k.p[i]);
    }
    Layer filter(const Node* f, const Layer& src, float scale) const {
        map<string, Layer> res; Layer last = src; auto in = [&](const Node* n, const char* k) -> Layer { auto x = n->get(k); if (!x) return last; if (*x == "SourceGraphic") return src; if (*x == "SourceAlpha") { Layer a(W, H); for (size_t i = 0; i < a.p.size(); i++) a.p[i][3] = src.p[i][3]; return a; } auto i = res.find(*x); if (i == res.end()) throw std::runtime_error("filter: no result " + *x); return i->second; };
        auto tint = [](Layer& a, const F4& c) { for (auto& q : a.p) { float k = q[3] * c[3]; q = { c[0] * k, c[1] * k, c[2] * k, k }; } };
        auto shift = [&](const Layer& a, float dx, float dy) { Layer o(W, H); int ix = (int)std::floor(dx), iy = (int)std::floor(dy); float fx = dx - ix, fy = dy - iy; auto g = [&](int x, int y) -> F4 { return x < 0 || y < 0 || x >= W || y >= H ? F4{ 0,0,0,0 } : a.p[(size_t)y * W + x]; };
            for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { F4 p = g(x - ix, y - iy), q = g(x - ix - 1, y - iy), r = g(x - ix, y - iy - 1), s = g(x - ix - 1, y - iy - 1); for (int k = 0; k < 4; k++) o.p[(size_t)y * W + x][k] = (p[k] * (1 - fx) + q[k] * fx) * (1 - fy) + (r[k] * (1 - fx) + s[k] * fx) * fy; } return o; };
        for (auto& kp : f->kids) {
            const Node* n = kp.get(); const string& t = n->tag; Layer o(W, H); F4 fc{ 0,0,0,1 }; if (auto c = n->get("flood-color")) colour(*c, fc); fc[3] *= num(n, "flood-opacity", 1);
            if (t == "feGaussianBlur") o = blur(in(n, "in"), num(n, "stdDeviation") * scale);
            else if (t == "feOffset") o = shift(in(n, "in"), num(n, "dx") * scale, num(n, "dy") * scale);
            else if (t == "feFlood") { for (auto& q : o.p) q = { fc[0] * fc[3], fc[1] * fc[3], fc[2] * fc[3], fc[3] }; }
            else if (t == "feMorphology") { Layer a = in(n, "in"); float r = num(n, "radius") * scale; auto op = n->get("operator"); bool dil = op && *op == "dilate"; auto d = distance(a, !dil); for (size_t i = 0; i < d.size(); i++) { float k = dil ? std::max(a.p[i][3], std::clamp(r + 0.5f - d[i], 0.f, 1.f)) : std::min(a.p[i][3], std::clamp(d[i] - r + 0.5f, 0.f, 1.f)); o.p[i] = { 0,0,0,k }; } }
            else if (t == "feDropShadow") { Layer a = in(n, "in"); o = shift(a, num(n, "dx", 2) * scale, num(n, "dy", 2) * scale); tint(o, fc); o = blur(o, num(n, "stdDeviation", 2) * scale); for (size_t i = 0; i < o.p.size(); i++) over(o.p[i], a.p[i]); }
            else if (t == "feMerge") { for (auto& m : n->kids) { Layer a = in(m.get(), "in"); for (size_t i = 0; i < o.p.size(); i++) over(o.p[i], a.p[i]); } }
            else if (t == "feComposite") { Layer a = in(n, "in"), b = in(n, "in2"); auto op = n->get("operator"); string w = op ? *op : "over"; for (size_t i = 0; i < o.p.size(); i++) { float fa = w == "in" ? b.p[i][3] : (w == "out" || w == "xor") ? 1 - b.p[i][3] : w == "atop" ? b.p[i][3] : 1, fb = (w == "in" || w == "out") ? 0 : 1 - a.p[i][3]; for (int k = 0; k < 4; k++) o.p[i][k] = a.p[i][k] * fa + b.p[i][k] * fb; } }
            else if (t == "feColorMatrix") { o = in(n, "in"); vector<float> v; if (auto x = n->get("values")) { Num q(*x); while (q.more()) v.push_back(q.next()); } if (v.size() == 20) for (auto& q : o.p) { float a = q[3]; F4 c{ 0,0,0,a }; if (a > 1e-5f) for (int k = 0; k < 3; k++) c[k] = q[k] / a; F4 r; for (int k = 0; k < 4; k++) r[k] = std::clamp(v[k * 5] * c[0] + v[k * 5 + 1] * c[1] + v[k * 5 + 2] * c[2] + v[k * 5 + 3] * c[3] + v[k * 5 + 4], 0.f, 1.f); q = { r[0] * r[3], r[1] * r[3], r[2] * r[3], r[3] }; } }
            else throw std::runtime_error("filter step not known: " + t);
            if (auto r = n->get("result")) res.insert_or_assign(*r, o); last = std::move(o);
        }
        return last;
    }
    void node(const Node* n, const M& m, const Style& up, Layer& L) {
        const string& t = n->tag; if (t == "defs" || t == "symbol" || t == "clipPath" || t == "mask" || t == "filter" || t == "linearGradient" || t == "radialGradient" || t == "title" || t == "desc" || t == "metadata") return;
        if (auto d = n->get("display")) if (*d == "none") return; if (++depth > 60) throw std::runtime_error("drawings nested too deep");
        Style st = inherit(up, n); M x = m * transform(n->get("transform")); float op = num(n, "opacity", 1); auto cl = n->get("clip-path"), mk = n->get("mask"), fl = n->get("filter");
        bool own = op < 1 || cl || mk || fl; std::unique_ptr<Layer> tmp; if (own) tmp = std::make_unique<Layer>(W, H); Layer& T = own ? *tmp : L;
        if (t == "g" || t == "svg" || t == "a") for (auto& k : n->kids) node(k.get(), x, st, T);
        else if (t == "use") { auto h = n->get("href"); if (!h) h = n->get("xlink:href"); if (!h) throw std::runtime_error("use without href"); const Node* r = ref(*h); M y = x * M{ 1,0,0,1,num(n,"x"),num(n,"y") }; if (r->tag == "symbol") { Style s2 = inherit(st, r); for (auto& k : r->kids) node(k.get(), y, s2, T); } else node(r, y, st, T); }
        else {
            float tol = 0.12f / std::max(0.01f, x.scale()); Shape s = shapeOf(n, tol); Paint p, q;
            if (!s.empty()) {
                if (t != "line" && paint(st.fill, st, x, s, p)) put(T, fillMask(s, x, st.rule == "evenodd", W, H), p, st.fo);
                if (st.sw > 0 && paint(st.stroke, st, x, s, q)) put(T, fillMask(strokeOf(s, st.sw, st.cap, st.join, st.miter, st.dash, st.doff, tol), x, false, W, H), q, st.so);
            }
        }
        if (own) {
            if (fl && *fl != "none") *tmp = filter(ref(*fl), *tmp, x.scale());
            if (cl && *cl != "none") { const Node* c = ref(*cl); Mask k(W, H); clipShape(c, x, Style(), k); for (size_t i = 0; i < k.p.size(); i++) for (auto& v : tmp->p[i]) v *= k.p[i]; }
            if (mk && *mk != "none") { const Node* c = ref(*mk); Layer k(W, H); for (auto& q : c->kids) node(q.get(), x, Style(), k); for (size_t i = 0; i < k.p.size(); i++) { auto& q = k.p[i]; float v = q[0] * .2126f + q[1] * .7152f + q[2] * .0722f; for (auto& z : tmp->p[i]) z *= v; } }
            for (size_t i = 0; i < L.p.size(); i++) { F4 c = tmp->p[i]; if (c[3] <= 0) continue; for (auto& v : c) v *= op; over(L.p[i], c); }
        }
        depth--;
    }
};

// A sharp reduction (Lanczos, a = 2) in premultiplied colour, kept inside its neighbours so edges never ring.
static Image reduce(const Layer& a, int w, int h) {
    auto kern = [](float x) { x = std::abs(x); if (x < 1e-5f) return 1.f; if (x >= 2) return 0.f; float p = 3.14159265f * x; return 2 * sin(p) * sin(p / 2) / (p * p); };
    struct K { int at; vector<float> v; }; auto plan = [&](int n, int m) { vector<K> k(m); float s = (float)n / m; for (int i = 0; i < m; i++) { float c = (i + .5f) * s; int l = std::max(0, (int)std::floor(c - 2 * s)), r = std::min(n - 1, (int)std::ceil(c + 2 * s)); k[i].at = l; float t = 0; for (int j = l; j <= r; j++) { float v = kern((j + .5f - c) / s); k[i].v.push_back(v); t += v; } for (auto& v : k[i].v) v /= t; } return k; };
    auto kx = plan(a.w, w), ky = plan(a.h, h); vector<F4> t((size_t)w * a.h);
    for (int y = 0; y < a.h; y++) for (int x = 0; x < w; x++) { F4 c{ 0,0,0,0 }; for (size_t j = 0; j < kx[x].v.size(); j++) { auto& q = a.p[(size_t)y * a.w + kx[x].at + j]; for (int k = 0; k < 4; k++) c[k] += q[k] * kx[x].v[j]; } t[(size_t)y * w + x] = c; }
    Image im; im.w = w; im.h = h; im.d.resize((size_t)w * h * 4);
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { F4 c{ 0,0,0,0 }; for (size_t j = 0; j < ky[y].v.size(); j++) { auto& q = t[(size_t)(ky[y].at + j) * w + x]; for (int k = 0; k < 4; k++) c[k] += q[k] * ky[y].v[j]; }
        float al = std::clamp(c[3], 0.f, 1.f); uint8_t* o = im.at(x, y); for (int k = 0; k < 3; k++) o[k] = al > 0.002f ? (uint8_t)std::clamp(c[k] / al * 255 + .5f, 0.f, 255.f) : 0; o[3] = (uint8_t)(al * 255 + .5f); }
    return im;
}
static Image render(const string& file, int w, int h) {
    std::ifstream f(std::filesystem::path(wide(file).c_str()), std::ios::binary); if (!f) throw std::runtime_error("cannot open " + file); std::stringstream ss; ss << f.rdbuf(); Doc d = parseXml(ss.str());
    const Node* svg = nullptr; for (auto& k : d.root->kids) if (k->tag == "svg") svg = k.get(); if (!svg) throw std::runtime_error("no <svg> in " + file);
    float vx = 0, vy = 0, vw = num(svg, "width", 128), vh = num(svg, "height", 128); if (auto v = svg->get("viewBox")) { Num q(*v); vx = q.next(); vy = q.next(); vw = q.next(); vh = q.next(); }
    if (h <= 0) h = (int)std::lround(w * vh / vw); int big = std::max(w, h), k = big <= 72 ? 8 : big <= 140 ? 5 : big <= 300 ? 3 : 2; Layer L(w * k, h * k);
    float s = std::min(w * k / vw, h * k / vh); M m{ s, 0, 0, s, (w * k - vw * s) / 2 - vx * s, (h * k - vh * s) / 2 - vy * s }; Renderer r(d, L.w, L.h); r.node(svg, m, Style(), L); return reduce(L, w, h);
}
static vector<uint8_t> pngBytes(IWICImagingFactory* f, const Image& im) {
    vector<uint8_t> bgr(im.d.size()); for (size_t i = 0; i < im.d.size(); i += 4) { bgr[i] = im.d[i + 2]; bgr[i + 1] = im.d[i + 1]; bgr[i + 2] = im.d[i]; bgr[i + 3] = im.d[i + 3]; }
    Com<IStream> s; Com<IWICBitmapEncoder> e; Com<IWICBitmapFrameEncode> fr; WICPixelFormatGUID fmt = GUID_WICPixelFormat32bppBGRA; ok(CreateStreamOnHGlobal(0, TRUE, &s), "stream");
    ok(f->CreateEncoder(GUID_ContainerFormatPng, 0, &e), "encoder"); ok(e->Initialize(s.p, WICBitmapEncoderNoCache), "encoder"); ok(e->CreateNewFrame(&fr, 0), "frame"); ok(fr->Initialize(0), "frame"); ok(fr->SetSize(im.w, im.h), "size"); ok(fr->SetPixelFormat(&fmt), "format");
    ok(fr->WritePixels(im.h, im.w * 4, (UINT)bgr.size(), bgr.data()), "pixels"); ok(fr->Commit(), "commit"); ok(e->Commit(), "commit");
    STATSTG st; ok(s->Stat(&st, STATFLAG_NONAME), "stat"); vector<uint8_t> o((size_t)st.cbSize.QuadPart); LARGE_INTEGER z{}; s->Seek(z, STREAM_SEEK_SET, 0); ULONG got; ok(s->Read(o.data(), (ULONG)o.size(), &got), "read"); return o;
}
static vector<string> split(const string& s, char c) { vector<string> o; std::stringstream ss(s); string t; while (std::getline(ss, t, c)) { while (!t.empty() && (t.back() == '\r' || t.back() == '\n')) t.pop_back(); o.push_back(t); } return o; }

int main(int argc, char** argv) {
    try {
        vector<string> lines; string mode = argc > 1 ? argv[1] : "";
        if (mode == "png" && argc > 4) lines.push_back(string("png|") + argv[2] + "|" + argv[3] + "|" + argv[4] + "|" + (argc > 5 ? argv[5] : "0"));
        else if (mode == "jobs" && argc > 2) { std::ifstream f(argv[2]); string l; while (std::getline(f, l)) if (!l.empty() && l[0] != '#') lines.push_back(l); }
        else { puts("svg_forge png IN.svg OUT.png W [H] | svg_forge jobs LIST.txt"); return 1; }
        struct Job { string in, out; int w, h, atlas; uint32_t cp; vector<uint8_t> png; }; vector<Job> jobs; vector<string> atlases;
        for (auto& l : lines) {
            auto p = split(l, '|'); if (p[0] == "png") jobs.push_back({ p[1], p[2], std::stoi(p[3]), p.size() > 4 ? std::stoi(p[4]) : 0, -1, 0, {} });
            else if (p[0] == "atlas") { std::ifstream f(p[3]); string c; int size = std::stoi(p[2]); while (std::getline(f, c)) { auto q = split(c, '|'); if (q.size() < 2) continue; int w = q.size() > 2 ? (int)std::lround(size * std::stof(q[2])) : size; jobs.push_back({ q[1], "", w, size, (int)atlases.size(), (uint32_t)std::stoul(q[0], nullptr, 16), {} }); } atlases.push_back(p[1]); }
        }
        std::atomic<size_t> next{ 0 }; std::atomic<int> bad{ 0 }; std::mutex say; vector<std::thread> th;
        for (int t = 0; t < 4; t++) th.emplace_back([&] {
            CoInitializeEx(0, COINIT_MULTITHREADED); { Com<IWICImagingFactory> f; ok(CoCreateInstance(CLSID_WICImagingFactory, 0, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&f)), "imaging");
            for (size_t i; (i = next++) < jobs.size();) { auto& j = jobs[i]; try { Image im = render(j.in, j.w, j.h); if (j.atlas < 0) write(f.p, j.out, im, true); else j.png = pngBytes(f.p, im); } catch (std::exception& e) { bad++; std::lock_guard<std::mutex> g(say); printf("%s: %s\n", j.in.c_str(), e.what()); } } }
            CoUninitialize(); });
        for (auto& t : th) t.join();
        for (int a = 0; a < (int)atlases.size(); a++) {                                        // the engine's own atlas: PNGs end to end and an index
            vector<const Job*> v; for (auto& j : jobs) if (j.atlas == a && !j.png.empty()) v.push_back(&j); std::sort(v.begin(), v.end(), [](auto x, auto y) { return x->cp < y->cp; });
            std::ofstream b(atlases[a] + ".bin", std::ios::binary), o(atlases[a] + ".json", std::ios::binary); size_t at = 0; o << "[";
            for (size_t i = 0; i < v.size(); i++) { auto& j = *v[i]; o << (i ? "," : "") << "{\"cp\":" << j.cp << ",\"h\":" << j.h << ",\"offs\":" << at << ",\"size\":" << j.png.size() << ",\"w\":" << j.w << "}"; b.write((const char*)j.png.data(), j.png.size()); at += j.png.size(); }
            o << "]"; printf("%s: %zu icons, %.1f MB\n", atlases[a].c_str(), v.size(), at / 1048576.0);
        }
        printf("%zu drawings, %d failed\n", jobs.size(), bad.load()); return bad ? 1 : 0;
    } catch (std::exception& e) { printf("%s\n", e.what()); return 1; }
}
