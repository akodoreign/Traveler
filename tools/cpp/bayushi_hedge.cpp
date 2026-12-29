// Open the shrine walkway in M586. Reuse both edges of each hedge face and
// the earth beneath it. Only the triangle lists change in this packed model.
#include "mesh.h"

using Index = uint32_t;

static void require(bool ok) {
    if (!ok) throw std::runtime_error("unexpected M586 mesh");
}

static void stitch(Mesh& m, size_t group, float x) {
    const bool earth = group == 2;
    std::map<float, Index> rows[2];
    for (Index i : m.s[group].idx) {
        const auto& v = m.v[i];
        int edge = v.p.x == x ? 0 : v.p.x == x + .5f ? 1 : -1;
        if (edge < 0) continue;
        if (earth) {
            if (v.p.z >= 5 && v.p.z <= 6 && v.p.y == 2) rows[edge][v.p.z] = i;
        } else {
            if (v.p.z > 4.92f && v.p.z < 5.075f && v.uv[0] < -18)
                rows[edge][v.p.y] = i;
        }
    }
    auto& left = rows[0];
    auto& right = rows[1];
    require(left.size() >= (earth ? 6 : 9) && right.size() >= (earth ? 6 : 9));
    auto l = left.begin(), r = right.begin();
    while (std::next(l) != left.end() || std::next(r) != right.end()) {
        auto a = l->second, b = r->second;
        bool useLeft = std::next(r) == right.end() ||
            (std::next(l) != left.end() && std::next(l)->first <= std::next(r)->first);
        auto c = useLeft ? (++l)->second : (++r)->second;
        V3 n = cross(m.v[b].p - m.v[a].p, m.v[c].p - m.v[a].p);
        if ((earth ? n.y : n.z) < 0) std::swap(a, b);
        m.s[group].idx.insert(m.s[group].idx.end(), {a, b, c});
    }
}

int main(int argc, char** argv) {
    if (argc != 3) return 2;
    Mesh m = load(argv[1]);
    require(m.v.size() == 272766 && m.s.size() == 8);
    for (float x : {26.5f, 29.5f, 32.5f}) {
        for (int group : {6, 7}) {
            auto& idx = m.s[group].idx;
            vector<Index> out;
            for (size_t i = 0; i < idx.size(); i += 3) {
                V3 p = (m.v[idx[i]].p + m.v[idx[i+1]].p + m.v[idx[i+2]].p) * (1.f/3);
                if (p.x >= x - .08f && p.x <= x + .58f && p.z >= 5.065f && p.z <= 6.085f) continue;
                out.insert(out.end(), idx.begin() + i, idx.begin() + i + 3);
            }
            size_t n = (idx.size() - out.size()) / 3;
            require(group == 6 ? n >= 4 && n <= 6 : n >= 180 && n <= 210);
            idx.swap(out);
        }
        stitch(m, 2, x);
        stitch(m, 7, x);
    }

    In in;
    std::ifstream f(argv[1], std::ios::binary);
    std::stringstream ss; ss << f.rdbuf(); in.d = ss.str();
    in.o = 9;
    int nc = in.b(); in.u4();
    while (nc--) {
        in.b(); int type = in.b(); in.b(); int dim = in.b();
        in.u2(); in.u4(); auto count = in.u4();
        in.o += count * dim * typeSize(type);
    }
    in.u4(); require(in.b() == m.s.size());
    Out out; out.d = in.d.substr(0, in.o);
    for (auto& surface : m.s) {
        auto flags = in.u4();
        require((flags & 255) == 7);
        auto size = in.u4(); require(in.u4() * 4 == size);
        in.o += size;
        out.u4(flags);
        out.u4((uint32_t)surface.idx.size() * 4);
        out.u4((uint32_t)surface.idx.size());
        for (Index i : surface.idx) out.u4(i);
        out.u4(in.u4());
    }
    out.d += in.d.substr(in.o);
    std::ofstream result(argv[2], std::ios::binary);
    result.write(out.d.data(), out.d.size());
    require(result.good());
    return 0;
}
