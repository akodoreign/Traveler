// Paints the materials of armour (armour_sheet.h): lacquered scales, plates, hammered iron, mail, gilt, lacing, leather, fur.
//   smith FOLDER      -> FOLDER/armour_color_srgb.png, armour_normal.png, armour_shine.png
// Everything is grey and takes its colour from the garment. Build: tools/cpp/one.bat smith
#ifdef UJI_PLATES
#define TRAVELER_SHEET_SIZE 4096
#endif
#include "craft_paint.h"
#include "armour_sheet.h"
static float bump(float x) { return std::sqrt(clampf(1 - x * x, 0, 1)); }
static void smithBand(const Band& b, vector<Px>& px, int) {
    const int W = SHEET, H = b.h; const float in = (float)(H - 2 * PAD); const std::string& n = b.name; Ink ink(W, H); if (n == "carved") { vines(ink, 12, H * .034f); for (int i = 0; i < 12; i++) ink.blossom(W * (i + .25f) / 12.f, H * .5f, H * .13f, .3f * i); }
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        Px o; float u = (x + .5f) / W, v = (y + .5f - PAD) / in, vc = clampf(v, 0, 1), vw = v - std::floor(v); float grain = fbm(u, vw, 120, 10, 3, 401), cloud = fbm(u, vw, 14, 3, 3, 402);
        if (n == "kozane") {            // scales side by side, each over its neighbour; rounded heads, holes for the lacing
            float s = x / 64.f, f = s - std::floor(s); int id = (int)s; float lift = hash1(id, 0, 403); float top = .05f + .13f * std::pow(std::fabs(f - .42f) * 1.9f, 2.4f) + .02f * lift; float in1 = step3(top - .012f, top + .012f, vc); float edge = std::exp(-std::pow(f / .05f, 2.f)) + std::exp(-std::pow((1 - f) / .05f, 2.f)); float round = .55f + .45f * bump((f - .55f) / .6f);
            o.c = V3{.88f, .88f, .88f} * ((.62f + .38f * round) * (.95f + .07f * cloud) * (.94f + .1f * lift)); o.c = o.c * (1 - .55f * clampf(edge, 0, 1)); float rubbed = std::exp(-std::pow((f - .14f) / .05f, 2.f)) * step3(.35f, .75f, grain); o.c = o.c + V3{.16f, .16f, .15f} * rubbed; o.h = (f * 3.2f + round * 5.5f) * in1; o.rough = .22f + .10f * grain; o.metal = .10f; o.ao = (1 - .5f * clampf(edge, 0, 1));
            o.c = mix(V3{.10f, .10f, .10f}, o.c, in1); o.ao *= mix(.45f, 1, in1); float rim = std::exp(-std::pow((vc - top - .02f) / .012f, 2.f)) * in1; o.c = o.c + V3{.13f, .13f, .13f} * rim; for (float hy : {.26f, .38f, .50f}) for (float hx : {.32f, .70f}) { float d = std::hypot((f - hx) * 64, (vc - hy) * in) / 4.4f; float k = clampf(1.4f - d, 0, 1); o.c = o.c * (1 - .85f * k); o.h -= 3 * k; o.ao *= 1 - .5f * k; }
        } else if (n == "plate") {      // smooth lacquer on hammered iron
            float dent = fbm(u, vw, 26, 3, 2, 404), sp = step3(.70f, .8f, fbm(u, vw, 260, 24, 2, 405)); o.c = V3{.90f, .90f, .90f} * (.93f + .10f * cloud); float hair = step3(.80f, .86f, fbm(u, vw, 30, 90, 3, 406)); o.c = o.c + V3{.05f, .05f, .05f} * hair; o.rough = .17f + .06f * cloud + .10f * sp + .12f * hair; o.metal = .10f; o.h = dent * 5;
        } else if (n == "hammered") {   // the marks of the hammer left to be seen, russet iron under thin lacquer
            float best = 9, second = 9; float sx = x / 28.4444f, sy = (y - PAD) / 26.f; int cx = (int)std::floor(sx), cy = (int)std::floor(sy); for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) { int a = cx + i, c = cy + j, w = wrapi(a, 72), q = wrapi(c, 7); float d = std::hypot(sx - a - .5f - .7f * (hash1(w, q, 407) - .5f), sy - c - .5f - .7f * (hash1(w, q, 408) - .5f)); if (d < best) second = best, best = d; else if (d < second) second = d; }
            float ridge = 1 - step3(0, .22f, second - best); o.c = V3{.80f, .80f, .80f} * (.80f + .24f * grain + .16f * ridge); o.h = best * best * 9 + grain * 1.3f; o.rough = .40f + .14f * grain - .10f * ridge; o.metal = .34f; o.ao = .86f + .14f * step3(0, .5f, best);
        } else if (n == "worn") {       // old lacquer, chipped to the leather
            float chip = fbm(u, vw, 36, 5, 5, 409), k = step3(.61f, .635f, chip), rim = std::exp(-std::pow((chip - .615f) / .012f, 2.f)), scr = step3(.76f, .82f, fbm(u + .02f * vw, vw, 40, 60, 3, 410)); o.c = V3{.84f, .84f, .84f} * (.80f + .26f * cloud); o.c = mix(o.c, V3{.40f, .32f, .25f} * (.7f + .6f * grain), k); o.c = o.c * (1 - .25f * scr) + V3{.10f, .10f, .10f} * rim; o.rough = mix(.36f + .12f * grain + .15f * scr, .8f, k); o.metal = .08f * (1 - k); o.h = 3 * (1 - k) - scr + grain * .8f;
        } else if (n == "fishscale") {  // rows of round scales, each row over the one below; the rows join above and below
            const int R = 4; float h = (float)H / R; o.h = -9; for (int k = -1; k < 3; k++) { int row = (int)std::floor(y / h) - k + 1; float off = wrapi(row, 2) * .5f, sx = x / 64.f + off; int id = (int)std::floor(sx); float f = sx - id - .5f, d = (y / h - row) / 1.55f; if (d < 0 || d > 1) continue; float low = 1 - 1.15f * std::pow(std::fabs(f) * 1.75f, 2.6f); if (d > low || std::fabs(f) > .485f) continue; float e = std::min((low - d) * 1.55f * h, (.485f - std::fabs(f)) * 64), rim = 1 - step3(0, 6, e), id2 = hash1(wrapi(id, 32), wrapi(row, R), 411);
                o.c = V3{.88f, .88f, .88f} * (.55f + .5f * d) * (.90f + .16f * id2) * (.95f + .1f * grain); o.c = o.c + V3{.12f, .12f, .12f} * std::exp(-std::pow((e - 5) / 2.5f, 2.f)); o.h = 5 * d + 4 * bump(f * 1.9f) - 3 * rim; o.rough = .24f + .12f * grain; o.metal = .16f; o.ao = .55f + .45f * step3(0, .55f, d); float hole = clampf(1.3f - std::hypot(f * 64, (d - .62f) * 1.55f * h) / 3.6f, 0, 1); o.c = o.c * (1 - .5f * hole) + V3{.10f, .10f, .10f} * hole; o.h += 3 * hole; }
        } else if (n == "mail") {       // small rings, each through four others
            float best = 0, hh = 0; for (int L = 0; L < 2; L++) { float sx = x / 16.f + L * .5f, sy = (y + L * 8) / 16.f; float fx = sx - std::floor(sx) - .5f, fy = sy - std::floor(sy) - .5f; float r = std::hypot(fx, fy), t = bump((r - .43f) / .13f); if (std::fabs(r - .43f) > .13f) t = 0; float over = L ? fx : -fx; float q = t * (1 + .35f * over); if (q > best) best = q, hh = t * 3 + over * 3 + 2; } o.c = mix(V3{.06f, .06f, .065f}, V3{.62f, .64f, .68f} * (.8f + .3f * grain), best); o.h = hh; o.metal = .5f * best; o.rough = .42f; o.ao = .45f + .55f * clampf(best * 1.4f, 0, 1);
        } else if (n == "steel" || n == "trim") {
            float br = fbm(u, vw, 40, 60, 3, 412); o.c = V3{.90f, .90f, .90f} * (.88f + .16f * br) * (.95f + .08f * cloud); o.rough = .27f + .12f * br; o.metal = n == "trim" ? .72f : .60f; o.h = br * .8f + cloud;
        } else if (n == "carved") {     // gilt, engraved with vines on a ground of small beads
            float cx = std::fmod(x + (y / 6 % 2) * 3.f, 6.f) - 3, cy = std::fmod((float)y, 6.f) - 3, bead = clampf(1 - std::hypot(cx, cy) / 2.8f, 0, 1), q = ink.at(x, y); float brd = vc < .07f || vc > .93f ? 1.f : 0.f; q = std::max(q, brd); o.c = mix(V3{.42f, .40f, .38f} * (.6f + .6f * bead), V3{.96f, .96f, .96f}, q); o.h = mix(bead * 1.6f, 6, q); o.metal = .72f; o.rough = mix(.48f, .22f, q); o.ao = mix(.6f + .4f * bead, 1, q);
        } else if (n == "kebiki") {     // close lacing: silk braids side by side, hanging down
            float s = x / 32.f, f = s - std::floor(s); int id = (int)s; float c = std::fabs(f - .5f) * 2, y2 = (y - PAD) / 11.f + c * .9f + hash1(id, 1, 413), k = y2 - std::floor(y2), t = std::sin(PI * k), body = bump(c * .96f), th = std::fabs(std::sin((y * .9f + (f > .5f ? -1 : 1) * x * 1.1f) * 1.3f)); o.c = V3{.92f, .92f, .92f} * ((.50f + .50f * body) * (.76f + .24f * t) * (.93f + .09f * th) * (.93f + .1f * hash1(id, 0, 414))); o.h = body * 6 + t * 1.6f + th * .4f; o.rough = .56f; o.ao = .45f + .55f * body;
            float hole = step3(.075f, .045f, vc); o.c = o.c * (1 - .5f * hole); o.ao *= 1 - .4f * hole;
        } else if (n == "braid") {
            float c = std::fabs(vw - .5f) * 2, a = x / 10.6667f + c * 1.2f, k = a - std::floor(a), t = std::sin(PI * k), body = bump(c * .93f); o.c = V3{.92f, .92f, .92f} * (.55f + .45f * body) * (.70f + .30f * t); o.h = body * 5 + t * 2.4f; o.rough = .56f; o.ao = .55f + .45f * body * (.6f + .4f * t);
        } else if (n == "cord") {
            float a = u * 128 + vw * 2, f = a - std::floor(a), t = std::sin(PI * f), th = noise(x * .5f, f * 9, W / 2, 0, 81); o.c = V3{.92f, .92f, .92f} * (.52f + .48f * t) * (.92f + .14f * th); o.h = t * 4 + th * .8f; o.rough = .56f; o.ao = .5f + .5f * t;
        } else if (n == "leather") {    // smoked hide with a small stamped ground of diamonds
            float g = fbm(u, vw, 190, 15, 4, 415), cr = std::fabs(fbm(u, vw, 70, 6, 3, 416) - .5f) * 2; float a = std::fabs(std::fmod((x + y + 4096) / 32.f, 1.f) - .5f) * 2, d = std::fabs(std::fmod((x - y + 4096) / 32.f, 1.f) - .5f) * 2, st = std::max(step3(.90f, .97f, a), step3(.90f, .97f, d)); o.c = V3{.86f, .86f, .86f} * (.68f + .38f * g) * (.80f + .26f * step3(0, .2f, cr)) * (1 - .22f * st); o.h = g * 2.2f + step3(0, .15f, cr) - st * 2.5f; o.rough = .50f + .16f * g; o.ao = 1 - .25f * st;
        } else if (n == "fur") {
            float g = noise(x * .125f + 3 * noise(x * .03125f, vw * 3, 64, 0, 201), v * 26, 256, 0, 202), h2 = noise(x * .25f, v * 9, 512, 0, 203); o.c = V3{.92f, .92f, .92f} * (.42f + .62f * (g * .45f + h2 * .55f)); o.h = h2 * 3; o.rough = .72f;
        }
        px[(size_t)y * W + x] = o;
    }
}
int main(int argc, char** argv) {
    if(argc != 2) return 1;
#ifdef UJI_PLATES
    // Paint at native 4K resolution. Keep the tailor's material-band UVs.
    std::stringstream scaled;
    for (const auto& band : bandsOf(ARMOUR)) scaled << band.name << " " << 2 * band.h << " ";
    paintSheets(scaled.str().c_str(), std::string(argv[1]) + "/side_uji_plates", smithBand);
#else
    paintSheets(ARMOUR, std::string(argv[1]) + "/armour", smithBand);
#endif
    return 0;
}
