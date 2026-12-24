// The arms from above the elbow down to the wrist, for photo mode: under an outfit the game leaves out skin that calm moves never
// show (body_trim.cpp), and with the arms raised a hand would stand free of its sleeve. Photo mode's doubles draw these as well.
//   photo_arms BODY.mdl OUT.tri       OUT: vertices of the body, then as body_trim writes: per surface nothing or its triangles
// Build: tools/cpp/build.bat
#include "mesh.h"
#include <fstream>

int main(int argc, char** argv) try {
    if (argc < 3) { puts("photo_arms BODY.mdl OUT.tri"); return 2; }
    const Mesh m = load(argv[1]); vector<float> arm(m.v.size(), 0);
    for (size_t i = 0; i < m.v.size(); i++) for (auto& [b, w] : m.v[i].w) if (w > 0 && b < (int)m.bones.size()) {
        const std::string& n = m.bones[b]; for (const char* k : {"upper", "fore", "hand", "thumb", "index", "middle", "ring", "little"}) if (n.compare(0, strlen(k), k) == 0) { arm[i] += w; break; }
    }
    auto on = [&](uint32_t i) { return arm[i] > .6f && m.v[i].p.y < 86.f; };
    Out o; o.u4((uint32_t)m.v.size()); o.b((int)m.s.size()); const bool wide = m.v.size() > 65535; size_t kept = 0;
    for (auto& s : m.s) {
        vector<uint32_t> idx; for (size_t t = 0; t + 2 < s.idx.size(); t += 3) if (on(s.idx[t]) && on(s.idx[t + 1]) && on(s.idx[t + 2])) idx.insert(idx.end(), s.idx.begin() + t, s.idx.begin() + t + 3);
        o.b(idx.empty() ? 0 : 1); if (idx.empty()) continue; kept += idx.size() / 3;
        o.b(4); o.b(0); o.b(0); o.b(wide ? 7 : 3); o.u4((uint32_t)idx.size() * (wide ? 4 : 2)); o.u4((uint32_t)idx.size()); for (auto k : idx) if (wide) o.u4(k); else o.u2(k); o.u4(0);
    }
    std::ofstream(argv[2], std::ios::binary).write(o.d.data(), o.d.size()); printf("%s: %zu triangles\n", argv[2], kept); return 0;
} catch (std::exception& e) { fprintf(stderr, "FAILED %s\n", e.what()); return 1; }
