#pragma once

#include <vector>
#include <string>
#include <unordered_map>
#include <cmath>
#include <cstdint>
#include <algorithm>
#include <random>

#include <stdexcept>
namespace RokuganKit::Unified {

constexpr float PI = 3.14159265358979323846f;
constexpr float TWO_PI = 6.28318530717958647692f;
constexpr float RAD_TO_DEG = 57.2957795130823208768f;

// =============================================================================
// 1. CORE MATH & GEOMETRY TYPES
// =============================================================================
struct Vec2 {
    float x = 0.0f, y = 0.0f;
};

struct Vec3 {
    float x = 0.0f, y = 0.0f, z = 0.0f;
    Vec3 operator+(const Vec3& o) const { return {x + o.x, y + o.y, z + o.z}; }
    Vec3 operator-(const Vec3& o) const { return {x - o.x, y - o.y, z - o.z}; }
    Vec3 operator*(float s) const { return {x * s, y * s, z * s}; }
    Vec3& operator+=(const Vec3& o) { x += o.x; y += o.y; z += o.z; return *this; }
    float length() const { return std::sqrt(x * x + y * y + z * z); }
    Vec3 normalize() const {
        float l = length();
        return l > 1e-8f ? Vec3{x / l, y / l, z / l} : Vec3{0.0f, 1.0f, 0.0f};
    }
};

struct Vec4 {
    float x = 0.0f, y = 0.0f, z = 0.0f, w = 1.0f;
};

struct Color3 { Color3 operator*(float k) const { return {r*k,g*k,b*k}; }
    float r = 0.0f, g = 0.0f, b = 0.0f;
};

struct Quat {
    float x = 0.0f, y = 0.0f, z = 0.0f, w = 1.0f;
    Quat conjugate() const { return {-x, -y, -z, w}; }
    float lengthSq() const { return x * x + y * y + z * z + w * w; }
    Quat normalize() const {
        float l = std::sqrt(lengthSq());
        return l > 1e-6f ? Quat{x / l, y / l, z / l, w / l} : Quat{0.0f, 0.0f, 0.0f, 1.0f};
    }
    Quat operator*(const Quat& r) const {
        return {
            w * r.x + x * r.w + y * r.z - z * r.y,
            w * r.y - x * r.z + y * r.w + z * r.x,
            w * r.z + x * r.y - y * r.x + z * r.w,
            w * r.w - x * r.x - y * r.y - z * r.z
        };
    }
};

inline float dot(Vec3 a, Vec3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline Vec3 cross(Vec3 a, Vec3 b) {
    return { a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x };
}

inline float smoothstep(float e0, float e1, float x) {
    float t = std::clamp((x - e0) / (e1 - e0), 0.0f, 1.0f);
    return t * t * (3.0f - 2.0f * t);
}

inline float smoothFalloff(float dist, float radius) {
    if (dist >= radius) return 0.0f;
    float t = 1.0f - (dist / radius);
    return t * t * (3.0f - 2.0f * t);
}

inline float smin(float a, float b, float k) {
    if (k <= 1e-6f) return std::min(a, b);
    float h = std::max(k - std::abs(a - b), 0.0f) / k;
    return std::min(a, b) - h * h * h * k * (1.0f / 6.0f);
}

inline float sdCapsule(Vec3 p, Vec3 a, Vec3 b, float r) {
    Vec3 pa = p - a, ba = b - a;
    float denom = dot(ba, ba);
    float h = (denom > 1e-7f) ? std::clamp(dot(pa, ba) / denom, 0.0f, 1.0f) : 0.0f;
    return (pa - ba * h).length() - r;
}

inline Color3 lerpColor(Color3 a, Color3 b, float t) {
    t = std::clamp(t, 0.0f, 1.0f);
    return { a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t };
}

inline Color3 mulColor(Color3 a, Color3 b) {
    return { a.r * b.r, a.g * b.g, a.b * b.b };
}

inline uint8_t linearToSRGB8(float lin) {
    lin = std::clamp(lin, 0.0f, 1.0f);
    float s = (lin <= 0.0031308f) ? (12.92f * lin) : (1.055f * std::pow(lin, 1.0f / 2.4f) - 0.055f);
    return static_cast<uint8_t>(std::clamp(s * 255.0f + 0.5f, 0.0f, 255.0f));
}

inline uint8_t linearToUNorm8(float val) {
    return static_cast<uint8_t>(std::clamp(val * 255.0f + 0.5f, 0.0f, 255.0f));
}

using SDFFunc = float(*)(Vec3 p, void* userData);

inline Vec3 computeSDFGradient(Vec3 p, SDFFunc sdf, void* userData, float eps = 0.0015f) {
    float dx = sdf({p.x + eps, p.y, p.z}, userData) - sdf({p.x - eps, p.y, p.z}, userData);
    float dy = sdf({p.x, p.y + eps, p.z}, userData) - sdf({p.x, p.y - eps, p.z}, userData);
    float dz = sdf({p.x, p.y, p.z + eps}, userData) - sdf({p.x, p.y, p.z - eps}, userData);
    return Vec3{dx, dy, dz}.normalize();
}

inline Vec3 snapToSDFSurface(Vec3 approxPos, Vec3 center, SDFFunc sdf, void* userData) {
    Vec3 dir = (approxPos - center).normalize();
    Vec3 p = approxPos;
    for (int iter = 0; iter < 6; ++iter) {
        float d = sdf(p, userData);
        if (std::abs(d) < 1e-4f) break;
        p = p - dir * d;
    }
    return p;
}

// =============================================================================
// 2. DIRECT-TARGET FACE SOLVER (NO ADDITIVE PATCHING / NO CHIPMUNK CHEEKS)
// =============================================================================
struct DirectNoseTarget {
    float bridgeProjection = 0.0015f; // Offset above straight dorsum (keep <= 0.003f to prevent hooks)
    float tipProjection    = 0.0170f; // Forward Z projection at nasal tip
    float bridgeWidth      = 0.9400f; // Dorsal width scale
    float alarWidth        = 0.0175f; // Nostril wing half-width in meters
    float dorsalBump       = 0.0000f; // 0.0f = straight dorsum; > 0 = aquiline hump (Tamotsu)
    float bumpPosition     = 0.4000f;
    float radixDepth       = -0.0018f;
    float tipTiltY         = 0.0015f;
};

struct FaceContourParams {
    float templeSupport    = 0.015f;  // Fills inward step above cheekbones
    float cheekScaleX      = 1.010f;  // Zygomatic arch width multiplier
    float lowerCheekScaleX = 0.920f;  // Smooth mid-lower cheek taper (< 1.0 prevents chipmunk cheeks)
    float jawScaleX        = 0.950f;  // Smooth mandibular width
    float chinScaleX       = 1.000f;  // Rounded chin tip width
    float chinDropY        = 0.0030f; // Front chin vertical extension
    float subMentalLiftY   = 0.0035f; // Taut underside lift behind chin tip (eliminates double-chin pouch)
    float foreheadLiftY    = 0.0140f; // Lifts frontal hairline & cranial vault
    float mouthWidthScale  = 1.150f;  // Aligns mouth corners beneath inner irises
    bool  useVOvalFemale   = false;   // Enables sleek V-oval taper for female heroines
};

struct FaceSolverLandmarks {
    Vec3  headCenter;
    Vec3  browRidgePos;
    Vec3  nasionPos;
    Vec3  noseTipPos;
    Vec3  subnasalePos;
    Vec3  eyeOuterCorner;
    Vec3  earBottomPos;
    Vec3  mouthCenterPos;
    Vec3  chinTipPos;
    float earCenterZ;
    float baseMouthHalfW;
};

// Evaluates rounded nasal tip + smooth columella return under the nose (eliminates 90-deg shelf)
inline float evaluateRoundedNasalTipAndColumella(float tNoseY, float absX, float alarWidth, float tipProjection) {
    float sigma = (tNoseY <= 0.96f) ? 0.14f : 0.11f;
    float vertProfile = std::exp(-std::pow((tNoseY - 0.96f) / sigma, 2.0f));
    float latProfile  = std::exp(-std::pow(absX / (alarWidth * 1.15f), 2.0f));

    float columellaVert = std::exp(-std::pow((tNoseY - 1.06f) / 0.10f, 2.0f));
    float columellaLat  = std::exp(-std::pow(absX / 0.0055f, 2.0f));

    return (vertProfile * latProfile * 0.0028f) + (columellaVert * columellaLat * tipProjection * 0.22f);
}

// Rebuilds nose, cheeks, jawline, and forehead directly from a neutral baseline (idempotent)
inline void applyDirectTargetFaceShape(std::vector<Vec3>& vertices,
                                       const FaceSolverLandmarks& lm,
                                       const DirectNoseTarget& nose,
                                       const FaceContourParams& face) {
    float bridgeSpanY  = std::max(1e-4f, lm.nasionPos.y - lm.noseTipPos.y);
    float midFaceSpanY = std::max(1e-4f, lm.eyeOuterCorner.y - lm.chinTipPos.y);
    float baseMidlineZ = (lm.nasionPos.z + lm.subnasalePos.z) * 0.5f;

    for (auto& v : vertices) {
        float absX  = std::abs(v.x - lm.headCenter.x);
        float signX = (v.x >= lm.headCenter.x) ? 1.0f : -1.0f;

        // 1. Lift Forehead & Cranial Vault Smoothly
        if (v.y > lm.browRidgePos.y + 0.010f) {
            float upT = smoothstep(lm.browRidgePos.y + 0.010f, lm.browRidgePos.y + 0.075f, v.y);
            v.y += face.foreheadLiftY * upT;
        }

        // Extend Z mask behind ear plane so side of jaw never creases
        float zMask = smoothstep(lm.earCenterZ - 0.040f, lm.earCenterZ + 0.010f, v.z);
        if (zMask <= 0.001f) continue;

        // 2. NEUTRAL-BASELINE RESET & DIRECT NOSE SOLVER
        float tNoseY = (lm.nasionPos.y - v.y) / bridgeSpanY;
        if (tNoseY >= -0.20f && tNoseY <= 1.25f && absX < 0.032f && v.z > baseMidlineZ - 0.01f) {
            float latMask  = smoothFalloff(absX, 0.030f);
            float vertMask = smoothFalloff(std::abs(std::clamp(tNoseY, 0.0f, 1.0f) - tNoseY), 0.22f);
            float wNose    = latMask * vertMask;

            if (wNose > 0.001f) {
                float clampedTY = std::clamp(tNoseY, 0.0f, 1.0f);
                float targetTipZ = lm.subnasalePos.z + nose.tipProjection;
                float straightDorsumZ = lm.nasionPos.z * (1.0f - clampedTY) + targetTipZ * clampedTY;

                float ridgeHalfW = 0.0085f * nose.bridgeWidth;
                float crossWall  = std::exp(-std::pow(absX / std::max(0.003f, ridgeHalfW * 1.65f), 2.0f));
                float cheekBaseZ = baseMidlineZ + 0.004f;
                float neutralSurfaceZ = cheekBaseZ + (straightDorsumZ - cheekBaseZ) * crossWall;

                float radixOffset  = nose.radixDepth * std::exp(-std::pow(tNoseY / 0.20f, 2.0f));
                float bridgeOffset = nose.bridgeProjection * std::sin(clampedTY * PI);
                float bumpOffset   = nose.dorsalBump * std::exp(-std::pow((tNoseY - nose.bumpPosition) / 0.16f, 2.0f));
                float tipAndCol    = evaluateRoundedNasalTipAndColumella(tNoseY, absX, nose.alarWidth, nose.tipProjection);

                float desiredNoseZ = neutralSurfaceZ + (radixOffset + bridgeOffset + bumpOffset + tipAndCol) * crossWall;
                v.z = v.z * (1.0f - wNose) + desiredNoseZ * wNose;

                float tipMask = std::exp(-std::pow((tNoseY - 1.0f) / 0.18f, 2.0f)) * wNose;
                v.y += nose.tipTiltY * tipMask;


float alarMask = std::exp(-std::pow((tNoseY - 0.92f) / 0.16f, 2.0f)) * smoothFalloff(absX, 0.028f);
if (alarMask > 0.01f && absX > 0.004f) {
float alarScale = nose.alarWidth / 0.0175f;
v.x = lm.headCenter.x + signX * absX * (1.0f + (alarScale - 1.0f) * alarMask);
}
}
}
// 3. PROPORTIONAL TEMPLE -> CHEEK -> JAW -> CHIN CONTOUR
float centerProtect = smoothstep(0.015f, 0.036f, absX);
float tY = (lm.eyeOuterCorner.y - v.y) / midFaceSpanY;
if (centerProtect > 0.001f && tY >= -0.28f && tY <= 1.25f) {
float vertEnv = smoothstep(-0.28f, 0.08f, tY) * (1.0f - smoothstep(0.98f, 1.25f, tY));
float templeLift = std::exp(-std::pow((tY + 0.10f) / 0.16f, 2.0f)) * face.templeSupport;
float scaleDelta = 0.0f;
if (face.useVOvalFemale) {
// Monotonic V-oval taper for female heroines (zero lower-cheek bulge or chin pinch)
float cheekLift   = std::exp(-std::pow((tY - 0.14f) / 0.18f, 2.0f)) * (face.cheekScaleX - 1.0f);
float lowerTaper  = smoothstep(0.18f, 0.72f, tY) * (face.lowerCheekScaleX - 1.0f);
float chinRelease = smoothstep(0.72f, 1.02f, tY) * ((face.chinScaleX - 1.0f) - (face.lowerCheekScaleX - 1.0f));
scaleDelta = templeLift + cheekLift + lowerTaper + chinRelease;
// Subtle buccal Z slimming beside mouth
float buccalSlimZ = std::exp(-std::pow((tY - 0.55f) / 0.22f, 2.0f)) * smoothstep(0.025f, 0.055f, absX) * zMask;
v.z -= 0.0030f * buccalSlimZ;
} else {
// Broad overlapping Gaussians for male characters
float wZygoma     = std::exp(-std::pow((tY - 0.16f) / 0.24f, 2.0f));
float wLowerCheek = std::exp(-std::pow((tY - 0.48f) / 0.28f, 2.0f));
float wJaw        = std::exp(-std::pow((tY - 0.74f) / 0.26f, 2.0f));
float wChin       = std::exp(-std::pow((tY - 0.96f) / 0.22f, 2.0f));
scaleDelta = templeLift
+ (face.cheekScaleX      - 1.0f) * wZygoma
+ (face.lowerCheekScaleX - 1.0f) * wLowerCheek
+ (face.jawScaleX        - 1.0f) * wJaw
+ (face.chinScaleX       - 1.0f) * wChin;
}
v.x = lm.headCenter.x + signX * (absX * (1.0f + scaleDelta * zMask * centerProtect * vertEnv));
// Front chin extension + taut sub-mental underside lift
if (tY > 0.50f) {
float frontChinMask = smoothstep(lm.chinTipPos.z - 0.016f, lm.chinTipPos.z - 0.002f, v.z);
float chinExtend = smoothstep(0.50f, 1.00f, tY) * (1.0f - smoothstep(1.00f, 1.25f, tY)) * frontChinMask;
v.y -= face.chinDropY * chinExtend;
float underChinZ = smoothstep(lm.earCenterZ - 0.015f, lm.chinTipPos.z - 0.024f, v.z) *
(1.0f - smoothstep(lm.chinTipPos.z - 0.018f, lm.chinTipPos.z - 0.006f, v.z));
float underChinY = smoothstep(0.78f, 1.02f, tY) * (1.0f - smoothstep(1.08f, 1.28f, tY));
v.y += face.subMentalLiftY * underChinZ * underChinY;
}
}
// 4. Mouth Corner Width Adjustment
float dyMouth = std::abs(v.y - lm.mouthCenterPos.y);
if (dyMouth < 0.024f && v.z > lm.mouthCenterPos.z - 0.020f && absX > lm.baseMouthHalfW * 0.50f) {
float mMask = smoothFalloff(dyMouth, 0.024f) * smoothFalloff(std::max(0.0f, absX - lm.baseMouthHalfW * 1.4f), 0.022f);
v.x += signX * (absX * (face.mouthWidthScale - 1.0f) * mMask * 0.45f);
}
}
}
// =============================================================================
// 3. ANATOMICAL NECK SDF & FEMALE TANGENTIAL SMOOTHING (ZERO FLIPPED TRIANGLES)
// =============================================================================
struct NeckSDFParams {
Vec3  earBottomPos;
float neckBaseY;
float neckScaleXZ     = 1.0f; // Plain & uniform across builds (1.12f-1.15f for heavy builds)
float sexMorph        = 0.0f; // 0.0 = male, 1.0 = female
float headForwardBias = 0.0f;
};
// Straight ~9-deg cervical column + sub-occipital nuchal pillar (prevents goose-neck S-curve)
inline float evaluateAnatomicalNeckSDF(Vec3 p, float dHeadSkull, const NeckSDFParams& params) {
float femaleW = std::clamp(params.sexMorph, 0.0f, 1.0f);
float baseRadius = (0.059f - femaleW * 0.008f) * params.neckScaleXZ;
float topY = params.earBottomPos.y + 0.015f;
float topZ = params.earBottomPos.z - 0.014f + params.headForwardBias;
float botY = params.neckBaseY - 0.035f;
float spanY = std::max(0.04f, topY - botY);
float botZ = topZ - spanY * 0.16f;
Vec3 scaledP = { p.x, p.y, topZ + (p.z - topZ) * 0.94f };
float dPrimary = sdCapsule(scaledP, {0.0f, topY, topZ}, {0.0f, botY, botZ}, baseRadius);
// Sub-occipital nuchal support eliminates concave C-scoop under back hairline
Vec3 occiputTop   = { 0.0f, params.earBottomPos.y + 0.025f, params.earBottomPos.z - 0.046f };
Vec3 trapeziusBot = { 0.0f, botY, botZ - 0.018f };
float dNuchal = sdCapsule(p, occiputTop, trapeziusBot, baseRadius * 0.86f);
float dNeck = smin(dPrimary, dNuchal, 0.038f);
float filletRadius = 0.042f + femaleW * 0.008f; // Wider fillet on narrower female necks
return smin(dHeadSkull, dNeck, filletRadius);
}
// Pure tangential Laplacian smoothing for narrow female necks (no SDF pull-back at tight shoulder bend)
inline void smoothNeckTangentialOnly(std::vector<Vec3>& positions,
const std::vector<uint32_t>& indices,
const std::vector<float>& regionMask,
int iterations = 4,
float strength = 0.45f) {
const size_t vertCount = positions.size();
if (vertCount == 0 || indices.size() < 3) return;
if(indices.size()%3 || *std::max_element(indices.begin(),indices.end())>=vertCount)
    throw std::invalid_argument("Neck mesh index out of range");
std::vector<std::vector<uint32_t>> adj(vertCount);
const size_t triCount = indices.size() / 3;
for (size_t t = 0; t < triCount; ++t) {
uint32_t i0 = indices[t * 3], i1 = indices[t * 3 + 1], i2 = indices[t * 3 + 2];
auto addEdge = [&](uint32_t a, uint32_t b) {
if (std::find(adj[a].begin(), adj[a].end(), b) == adj[a].end()) adj[a].push_back(b);
};
addEdge(i0, i1); addEdge(i0, i2);
addEdge(i1, i0); addEdge(i1, i2);
addEdge(i2, i0); addEdge(i2, i1);
}
std::vector<Vec3> normals(vertCount);
std::vector<Vec3> nextPos(vertCount);
for (int iter = 0; iter < iterations; ++iter) {
std::fill(normals.begin(), normals.end(), Vec3{0.0f, 0.0f, 0.0f});
for (size_t t = 0; t < triCount; ++t) {
uint32_t i0 = indices[t * 3], i1 = indices[t * 3 + 1], i2 = indices[t * 3 + 2];
Vec3 fn = cross(positions[i1] - positions[i0], positions[i2] - positions[i0]);
normals[i0] += fn; normals[i1] += fn; normals[i2] += fn;
}
for (size_t v = 0; v < vertCount; ++v) normals[v] = normals[v].normalize();
nextPos = positions;
for (size_t v = 0; v < vertCount; ++v) {
float m = (v < regionMask.size()) ? regionMask[v] : 0.0f;
if (m <= 1e-4f || adj[v].size() < 3) continue; // Keep open collar boundary ring pinned
Vec3 avg{0.0f, 0.0f, 0.0f};
for (uint32_t nb : adj[v]) avg += positions[nb];
avg = avg * (1.0f / static_cast<float>(adj[v].size()));
Vec3 lap = avg - positions[v];
Vec3 tanSlide = lap - normals[v] * dot(lap, normals[v]);
nextPos[v] = positions[v] + tanSlide * (strength * m);
}
positions = std::move(nextPos);
}
}
// =============================================================================
// 4. 4096 PHOTOREALISTIC SKIN, SCAR, TATTOO, BEAUTY MARK & EYE-SOCKET AO
// =============================================================================
inline uint32_t hash3D(int x, int y, int z, uint32_t seed) {
uint32_t h = seed ^ (static_cast<uint32_t>(x) * 374761393u)
^ (static_cast<uint32_t>(y) * 668265263u)
^ (static_cast<uint32_t>(z) * 2147483647u);
h = (h ^ (h >> 13)) * 1274126177u;
return h ^ (h >> 16);
}
inline float valueNoise3D(Vec3 p, uint32_t seed) {
int xi = static_cast<int>(std::floor(p.x));
int yi = static_cast<int>(std::floor(p.y));
int zi = static_cast<int>(std::floor(p.z));
float xf = p.x - xi, yf = p.y - yi, zf = p.z - zi;
float u = xf * xf * (3.0f - 2.0f * xf);
float v = yf * yf * (3.0f - 2.0f * yf);
float w = zf * zf * (3.0f - 2.0f * zf);
auto h = [&](int dx, int dy, int dz) {
return static_cast<float>(hash3D(xi + dx, yi + dy, zi + dz, seed) & 0xFFFF) / 65535.0f;
};
float x00 = h(0,0,0) + (h(1,0,0) - h(0,0,0)) * u;
float x10 = h(0,1,0) + (h(1,1,0) - h(0,1,0)) * u;
float x01 = h(0,0,1) + (h(1,0,1) - h(0,0,1)) * u;
float x11 = h(0,1,1) + (h(1,1,1) - h(0,1,1)) * u;
return (x00 + (x10 - x00) * v) + ((x01 + (x11 - x01) * v) - (x00 + (x10 - x00) * v)) * w;
}
inline float worleyF1_3D(Vec3 p, uint32_t seed) {
int xi = static_cast<int>(std::floor(p.x));
int yi = static_cast<int>(std::floor(p.y));
int zi = static_cast<int>(std::floor(p.z));
float minDistSq = 100.0f;
for (int dz = -1; dz <= 1; ++dz) {
for (int dy = -1; dy <= 1; ++dy) {
for (int dx = -1; dx <= 1; ++dx) {
int cx = xi + dx, cy = yi + dy, cz = zi + dz;
uint32_t h = hash3D(cx, cy, cz, seed);
float fx = (cx + (h & 0x3FF) / 1023.0f) - p.x;
float fy = (cy + ((h >> 10) & 0x3FF) / 1023.0f) - p.y;
float fz = (cz + ((h >> 20) & 0x3FF) / 1023.0f) - p.z;
minDistSq = std::min(minDistSq, fx * fx + fy * fy + fz * fz);
}
}
}
return std::sqrt(minDistSq);
}
struct PhotorealSkinStyle {
Color3 baseSkinLinear      = { 0.58f, 0.40f, 0.29f };
Color3 cheekBlushTint      = { 0.86f, 0.54f, 0.48f };
Color3 noseTipRedTint      = { 0.86f, 0.50f, 0.44f };
Color3 lipVascularTint     = { 0.68f, 0.29f, 0.28f };
Color3 melaninFreckle      = { 0.35f, 0.17f, 0.09f };
Color3 hairColorLinear     = { 0.03f, 0.025f, 0.02f };
Color3 irisColorLinear     = { 0.20f, 0.11f, 0.04f };
float  cheekBlushAmount    = 0.16f;
float  noseTipRedness      = 0.12f;
float  freckleIntensity    = 0.15f;
float  poreDepthScale      = 0.88f;
float  tZoneOiliness       = 0.80f;
float  cropScalpDensity    = 0.00f; // > 0 darkens cropped/shaved scalp with follicle shadow tint
// Transverse Nose-Bridge Scar
bool   hasNoseBridgeScar   = false;
float  scarCenterYOffset   = 0.0085f;
float  scarHalfSpanX       = 0.058f;
float  scarAge             = 0.74f;
// Beauty Mark & Outer-Eye Eyeliner Wing
bool   hasBeautyMark       = false;
Vec3   beautyMarkOffset    = { 0.032f, -0.015f, 0.0f };
float  beautyMarkRadius    = 0.0011f;
float  redEyelinerWing     = 0.00f;
// Sub-Epidermal Tattoo
bool   hasTattoo           = false;
Color3 tattooInkLinear     = { 0.03f, 0.14f, 0.42f };
};
struct PhotorealHeadLandmarks {
Vec3  headCenter;
Vec3  glabellaPos;
Vec3  noseTipPos;
Vec3  subnasalePos;
Vec3  cheekLeftPos;
Vec3  eyeLeftPos;
float eyePalpebralHalfW = 0.0155f;
float upperLidDropY     = 0.0042f;
float lowerLidDropY     = -0.0052f;
float canthalTiltRad    = 0.10f;
Vec3  mouthCenterPos;
float mouthHalfWidth    = 0.025f;
float chinTipY;
float foreheadHairlineY;
};
struct SkinSampleOut {
Color3 albedoLinear;
float  heightMeters;
float  roughness;
float  thickness;
float  ao;
};
inline SkinSampleOut evaluatePhotorealSkinAt3D(Vec3 p, Vec3 n,
const PhotorealHeadLandmarks& lm,
const PhotorealSkinStyle& style,
float tattooMask,
uint32_t seed) {
SkinSampleOut out{};
float absX = std::abs(p.x - lm.headCenter.x);
// 1. Anatomical Color Zones
float cheekDist   = (Vec3{absX, p.y, p.z} - lm.cheekLeftPos).length();
float noseTipDist = (p - lm.noseTipPos).length();
float cheekBlush = std::exp(-std::pow(cheekDist / 0.034f, 2.0f)) * style.cheekBlushAmount;
float noseBlush  = std::exp(-std::pow(noseTipDist / 0.022f, 2.0f)) * style.noseTipRedness;
float mottle     = valueNoise3D(p * 38.0f, seed + 11) * 0.05f - 0.025f;
Color3 skinCol = style.baseSkinLinear;
skinCol.r += mottle; skinCol.g += mottle * 0.8f;
skinCol = lerpColor(skinCol, mulColor(skinCol, style.cheekBlushTint * 1.35f), std::clamp(cheekBlush, 0.0f, 0.50f));
skinCol = lerpColor(skinCol, mulColor(skinCol, style.noseTipRedTint * 1.35f), std::clamp(noseBlush, 0.0f, 0.55f));
// Cropped / Shaved Scalp Follicle Shadow Tint (Prevents pale buzz-cut heads)
if (style.cropScalpDensity > 0.01f && p.y > lm.foreheadHairlineY) {
float scalpFade = smoothstep(lm.foreheadHairlineY, lm.foreheadHairlineY + 0.008f, p.y);
float microDots = 1.0f - smoothstep(0.10f, 0.35f, worleyF1_3D(p * 650.0f, seed + 91));
Color3 follicleTint = lerpColor({0.55f, 0.58f, 0.62f}, style.hairColorLinear * 1.8f, 0.45f);
skinCol = lerpColor(skinCol, mulColor(skinCol, follicleTint), scalpFade * style.cropScalpDensity * (0.55f + 0.25f * microDots));
}
// 2. Multi-Scale Pores & Micro-Tension Lines
float noseBridgeX = 1.0f - smoothstep(0.008f, 0.038f, absX);
float noseVertY   = smoothstep(lm.noseTipPos.y - 0.015f, lm.noseTipPos.y + 0.005f, p.y) *
(1.0f - smoothstep(lm.glabellaPos.y, lm.glabellaPos.y + 0.035f, p.y));
float frontFaceZ  = smoothstep(lm.headCenter.z + 0.02f, lm.headCenter.z + 0.07f, p.z);
float tZoneMask   = std::clamp(noseBridgeX * noseVertY * frontFaceZ, 0.0f, 1.0f);
float cell1 = worleyF1_3D(p * 2200.0f, seed + 101);
float pore1 = 1.0f - smoothstep(0.05f, 0.38f, cell1);
float cell2 = worleyF1_3D(p * 4500.0f, seed + 202);
float pore2 = 1.0f - smoothstep(0.04f, 0.34f, cell2);
float warp  = valueNoise3D(p * 900.0f, seed + 303) * 0.0015f;
float lines = std::pow(std::abs(std::sin((p.x + p.y + warp) * 3800.0f)) *
std::abs(std::sin((p.x - p.y - warp) * 3800.0f)), 0.4f);
float poreDepth = (0.000042f + tZoneMask * 0.000080f) * style.poreDepthScale;
float height = (lines * 0.000022f) - (pore1 * poreDepth) - (pore2 * poreDepth * 0.45f);
// 3. Soft Philtrum & Lips
float philtrumVert = smoothstep(lm.mouthCenterPos.y + 0.005f, lm.mouthCenterPos.y + 0.009f, p.y) *
(1.0f - smoothstep(lm.subnasalePos.y - 0.003f, lm.subnasalePos.y + 0.002f, p.y));
if (philtrumVert > 0.001f && absX < 0.018f) {
float dimple = std::exp(-std::pow(absX / 0.0042f, 2.0f));
float ridge  = std::exp(-std::pow((absX - 0.0065f) / 0.0035f, 2.0f));
height += (-dimple * 0.000050f + ridge * 0.000025f) * philtrumVert;
}
float lipRadial = std::hypot(absX / (lm.mouthHalfWidth * 1.05f), (p.y - lm.mouthCenterPos.y) / 0.0085f);
float lipMask   = (1.0f - smoothstep(0.72f, 1.05f, lipRadial)) * frontFaceZ;
if (lipMask > 0.001f) {
float sulci = std::pow(std::abs(std::sin((p.x + valueNoise3D(p * 420.0f, seed + 404) * 0.002f) * 1450.0f)), 0.55f);
height  = height * (1.0f - lipMask) + ((sulci - 0.5f) * 0.00014f) * lipMask;
skinCol = lerpColor(skinCol, mulColor(skinCol, style.lipVascularTint * 1.48f), lipMask * 0.85f);
}
// 4. Organic Transverse Nose-Bridge Scar (Noise-modulated, zero double-rail artifacts)
float scarMask = 0.0f;
if (style.hasNoseBridgeScar && p.z > lm.headCenter.z + 0.025f && absX <= style.scarHalfSpanX * 1.15f) {
float spanMask = 1.0f - smoothstep(style.scarHalfSpanX * 0.65f, style.scarHalfSpanX, absX);
float meander  = (valueNoise3D(p * 160.0f, seed + 505) - 0.5f) * 0.0016f;
float archY    = (lm.noseTipPos.y + style.scarCenterYOffset)
+ std::cos(std::clamp(absX / 0.024f, 0.0f, 1.0f) * (PI * 0.5f)) * 0.0032f + meander;
float distScar = std::abs(p.y - archY);
float breakUp  = 0.45f + 0.55f * valueNoise3D(p * 240.0f, seed + 521);
float trench     = (1.0f - smoothstep(0.00015f, 0.00095f, distScar)) * spanMask * (0.75f + 0.25f * breakUp);
float pinchedRim = std::exp(-std::pow((distScar - 0.0011f) / 0.00055f, 2.0f)) * spanMask * breakUp;
scarMask = trench;
height   = height * (1.0f - trench * 0.88f) - trench * 0.00015f + pinchedRim * 0.000035f;
Color3 paleCollagen = lerpColor(skinCol, {0.80f, 0.72f, 0.68f}, 0.55f * style.scarAge);
skinCol = lerpColor(skinCol, paleCollagen, trench * 0.75f);
skinCol = lerpColor(skinCol, {0.70f, 0.36f, 0.34f}, pinchedRim * 0.22f + trench * (1.0f - style.scarAge) * 0.35f);
}
// 5. Clustered Melanin Freckles
if (style.freckleIntensity > 0.005f && frontFaceZ > 0.1f) {
float zoneX = 1.0f - smoothstep(0.025f, 0.068f, absX);
float zoneY = smoothstep(lm.mouthCenterPos.y + 0.012f, lm.noseTipPos.y - 0.005f, p.y) *
(1.0f - smoothstep(lm.eyeLeftPos.y - 0.008f, lm.glabellaPos.y + 0.015f, p.y));
float eyeProtect = smoothstep(0.014f, 0.022f, (Vec3{absX, p.y, p.z} - lm.eyeLeftPos).length());
float zoneW = zoneX * zoneY * eyeProtect * (1.0f - lipMask) * (1.0f - scarMask);
if (zoneW > 0.01f) {
float dot1 = (1.0f - smoothstep(0.08f, 0.24f, worleyF1_3D(p * 820.0f, seed + 606))) *
(0.4f + 0.6f * valueNoise3D(p * 300.0f, seed + 808));
float dot2 = (1.0f - smoothstep(0.06f, 0.20f, worleyF1_3D(p * 1350.0f, seed + 707))) * 0.65f;
float fAlpha = std::clamp((dot1 + dot2) * zoneW * style.freckleIntensity, 0.0f, 0.85f);
skinCol = lerpColor(skinCol, mulColor(skinCol, style.melaninFreckle), fAlpha);
}
}
// 6. Roughness, Thickness & AO
float rough = 0.54f - (tZoneMask * 0.16f * style.tZoneOiliness) + (pore1 * 0.06f);
rough = rough * (1.0f - lipMask) + 0.23f * lipMask;
rough = rough * (1.0f - scarMask) + 0.27f * scarMask;
out.roughness = std::clamp(rough, 0.18f, 0.68f);
out.thickness = std::clamp(0.55f + std::exp(-std::pow(noseTipDist / 0.026f, 2.0f)) * 0.25f + lipMask * 0.35f - scarMask * 0.35f, 0.15f, 1.0f);
out.ao = std::clamp(1.0f - pore1 * 0.12f - scarMask * 0.22f, 0.55f, 1.0f);
// 7. Eye-Socket Lash Tightline Shadow, Crease AO & Lower Wet Tear Line
{
float dx = absX - std::abs(lm.eyeLeftPos.x);
float dy = p.y - lm.eyeLeftPos.y;
float cosT = std::cos(-lm.canthalTiltRad), sinT = std::sin(-lm.canthalTiltRad);
float rx = dx * cosT - dy * sinT;
float ry = dx * sinT + dy * cosT;
float hMask = 1.0f - smoothstep(lm.eyePalpebralHalfW * 0.85f, lm.eyePalpebralHalfW * 1.35f, std::abs(rx));
if (hMask > 0.001f) {
float normX = std::clamp(rx / lm.eyePalpebralHalfW, -1.0f, 1.0f);
float arch = std::max(0.0f, 1.0f - normX * normX);
float upperRimY = lm.upperLidDropY * (0.35f + 0.65f * arch);
float lowerRimY = lm.lowerLidDropY * (0.35f + 0.65f * arch);
float distUpper = ry - upperRimY;
if (distUpper >= -0.0015f && distUpper <= 0.0035f) {
float lashBand = std::exp(-std::pow(distUpper / 0.0011f, 2.0f)) * hMask;
skinCol = lerpColor(skinCol, {0.06f, 0.045f, 0.04f}, lashBand * 0.68f);
out.ao *= (1.0f - lashBand * 0.45f);
}
float creaseBand = std::exp(-std::pow((ry - (upperRimY + 0.0052f)) / 0.0016f, 2.0f)) * hMask;
out.ao *= (1.0f - creaseBand * 0.35f);
skinCol = lerpColor(skinCol, {skinCol.r * 0.78f, skinCol.g * 0.72f, skinCol.b * 0.70f}, creaseBand * 0.45f);
float distLower = lowerRimY - ry;
if (distLower >= -0.0012f && distLower <= 0.0025f) {
float waterBand = std::exp(-std::pow(distLower / 0.0007f, 2.0f)) * hMask;
skinCol = lerpColor(skinCol, {0.74f, 0.42f, 0.40f}, waterBand * 0.55f);
out.roughness = out.roughness * (1.0f - waterBand * 0.75f) + 0.08f * (waterBand * 0.75f);
}
}
}
// 8. Beauty Mark & Outer-Eye Red Eyeliner Wing
if (style.hasBeautyMark && p.z > lm.headCenter.z + 0.03f) {
float dist = std::hypot(p.x - (lm.eyeLeftPos.x + style.beautyMarkOffset.x),
p.y - (lm.eyeLeftPos.y + style.beautyMarkOffset.y));
if (dist < style.beautyMarkRadius * 1.8f) {
float mMask = 1.0f - smoothstep(style.beautyMarkRadius * 0.45f, style.beautyMarkRadius * 1.15f, dist);
skinCol = lerpColor(skinCol, {0.045f, 0.025f, 0.018f}, mMask * 0.88f);
}
}
if (style.redEyelinerWing > 0.01f && p.z > lm.headCenter.z + 0.03f) {
float dx = absX - std::abs(lm.eyeLeftPos.x);
float dy = p.y - lm.eyeLeftPos.y;
float cosT = std::cos(-lm.canthalTiltRad), sinT = std::sin(-lm.canthalTiltRad);
float rx = dx * cosT - dy * sinT;
float ry = dx * sinT + dy * cosT;
float wingProg = smoothstep(lm.eyePalpebralHalfW * 0.55f, lm.eyePalpebralHalfW * 1.05f, rx) *
(1.0f - smoothstep(lm.eyePalpebralHalfW * 1.15f, lm.eyePalpebralHalfW * 1.42f, rx));
if (wingProg > 0.001f) {
float wingY = 0.0008f + std::max(0.0f, rx - lm.eyePalpebralHalfW) * 0.28f;
float wingThick = 0.0014f * (1.0f - smoothstep(lm.eyePalpebralHalfW, lm.eyePalpebralHalfW * 1.40f, rx) * 0.65f);
float wingMask = std::exp(-std::pow(std::abs(ry - wingY) / std::max(0.0003f, wingThick), 2.0f)) * wingProg;
skinCol = lerpColor(skinCol, {0.38f, 0.08f, 0.07f}, wingMask * style.redEyelinerWing * 0.72f);
}
}
// 9. Sub-Epidermal Tattoo Ink (Preserves all skin pores, micro-relief & roughness)
if (style.hasTattoo && tattooMask > 0.001f) {
float tm = std::clamp(tattooMask, 0.0f, 1.0f);
Color3 tinted = {
skinCol.r * (0.18f + style.tattooInkLinear.r * 1.45f),
skinCol.g * (0.28f + style.tattooInkLinear.g * 1.55f),
skinCol.b * (0.42f + style.tattooInkLinear.b * 1.65f)
};
skinCol = lerpColor(skinCol, tinted, tm * 0.88f);
out.thickness *= (1.0f - tm * 0.25f);
}
out.albedoLinear = skinCol;
out.heightMeters = height;
return out;
}
// =============================================================================
// 5. GUIDE-LOCK STRAND HAIR, SIDE-BUNS, TOPKNOTS & MUSTACHE BUILDER (<= 65,534 VERTS)
// =============================================================================
struct HairLockGuide {
Vec3  rootPos;
Vec3  rootNormal;
Vec3  flowDir;
float length;
float rootSpread;
float tipConvergence;
float waveAmp;
float waveFreq;
int   childCount;
float childBaseRadius;
float rootVolumeLift = 0.005f; // Keep <= 0.006f on center-parted crowns to avoid stray loops
bool  isFrontFringe  = false;  // Disable shadow-casting on front fringe so eyes stay lit
bool  isRibbonTie    = false;  // Constant-radius cord torus
};
struct StrandSpine {
std::vector<Vec3> points;
float baseRadius;
bool  castShadows = true;
bool  isRibbonTie = false;
};
struct StrandMeshOutput {
std::vector<Vec3>     positions;
std::vector<Vec3>     normals;
std::vector<Vec2>     uvs;
std::vector<uint16_t> indices; // Strictly <= 65,534 vertices
bool                  castShadows = true;
};
// Length-preserving SDF drape collision (hair slides over cheeks, ears & collars without stretching)
inline void resolveHairStrandCollisions(std::vector<Vec3>& spine,
float baseRadius,
float skinMargin,
SDFFunc collisionSDF,
void* userData) {
const int steps = static_cast<int>(spine.size()) - 1;
if (steps < 1 || !collisionSDF) return;
std::vector<float> segLengths(steps);
for (int i = 0; i < steps; ++i) segLengths[i] = (spine[i + 1] - spine[i]).length();
for (int i = 1; i <= steps; ++i) {
float t = static_cast<float>(i) / steps;
float reqClearance = baseRadius * (1.0f - std::pow(t, 1.45f)) + skinMargin;
for (int iter = 0; iter < 2; ++iter) {
float d = collisionSDF(spine[i], userData);
if (d < reqClearance) {
spine[i] += computeSDFGradient(spine[i], collisionSDF, userData, 0.0012f) * (reqClearance - d);
}
Vec3 seg = spine[i] - spine[i - 1];
float len = seg.length();
if (len > 1e-6f && segLengths[i - 1] > 1e-6f) {
spine[i] = spine[i - 1] + seg * (segLengths[i - 1] / len);
}
}
float finalD = collisionSDF(spine[i], userData);
if (finalD < reqClearance) {
spine[i] += computeSDFGradient(spine[i], collisionSDF, userData, 0.0012f) * (reqClearance - finalD);
}
}
}
// Extrudes closed, outward-facing tapered 3D prisms (safe for front-face-only culling)
inline void buildTaperedStrandTube(const StrandSpine& spine,
Vec3 headCenter,
int radialSides,
uint32_t strandID,
StrandMeshOutput& outMesh) {
const int steps = static_cast<int>(spine.points.size()) - 1;
if (steps < 1) return;
const size_t maxVerts = 65534;
const size_t neededVerts = static_cast<size_t>(steps + 1) * radialSides + (spine.isRibbonTie ? 0 : 1);
if (outMesh.positions.size() + neededVerts >= maxVerts) return;
uint32_t startVert = static_cast<uint32_t>(outMesh.positions.size());
float uCoord = static_cast<float>(strandID % 64) / 64.0f;
for (int s = 0; s <= steps; ++s) {
float t = static_cast<float>(s) / steps;
Vec3 tangent = (s < steps) ? (spine.points[s + 1] - spine.points[s]).normalize()
: (spine.points[s] - spine.points[s - 1]).normalize();
Vec3 outN = (spine.points[s] - headCenter).normalize();
Vec3 side = cross(tangent, outN).normalize();
if (side.length() < 1e-4f) side = Vec3{1.0f, 0.0f, 0.0f};
Vec3 binorm = cross(side, tangent).normalize();
float radius = spine.isRibbonTie ? spine.baseRadius : spine.baseRadius * (1.0f - std::pow(t, 1.45f));
for (int r = 0; r < radialSides; ++r) {
float theta = (TWO_PI * r) / radialSides;
Vec3 radialOut = (side * std::cos(theta) + binorm * std::sin(theta)).normalize();
outMesh.positions.push_back(spine.points[s] + radialOut * radius);
outMesh.normals.push_back((radialOut * 0.85f + tangent * 0.15f).normalize());
outMesh.uvs.push_back({uCoord, t});
}
}
for (int s = 0; s < steps; ++s) {
uint32_t ring0 = startVert + s * radialSides;
uint32_t ring1 = startVert + (s + 1) * radialSides;
for (int r = 0; r < radialSides; ++r) {
uint32_t rNext = (r + 1) % radialSides;
outMesh.indices.push_back(static_cast<uint16_t>(ring0 + r));
outMesh.indices.push_back(static_cast<uint16_t>(ring0 + rNext));
outMesh.indices.push_back(static_cast<uint16_t>(ring1 + r));
outMesh.indices.push_back(static_cast<uint16_t>(ring0 + rNext));
outMesh.indices.push_back(static_cast<uint16_t>(ring1 + rNext));
outMesh.indices.push_back(static_cast<uint16_t>(ring1 + r));
}
}
if (!spine.isRibbonTie) {
uint32_t tipIdx = static_cast<uint32_t>(outMesh.positions.size());
outMesh.positions.push_back(spine.points[steps]);
outMesh.normals.push_back((spine.points[steps] - spine.points[steps - 1]).normalize());
outMesh.uvs.push_back({uCoord, 1.0f});
uint32_t lastRing = startVert + steps * radialSides;
for (int r = 0; r < radialSides; ++r) {
uint32_t rNext = (r + 1) % radialSides;
outMesh.indices.push_back(static_cast<uint16_t>(lastRing + r));
outMesh.indices.push_back(static_cast<uint16_t>(lastRing + rNext));
outMesh.indices.push_back(static_cast<uint16_t>(tipIdx));
}
}
}
// =============================================================================
// 6. CLOTHING, VEST, HAT, HEADBAND & MASK REFITTERS (BACKFACE-SAFE)
// =============================================================================
struct GarmentMesh {
std::vector<Vec3> positions;
std::vector<Vec3> normals;
std::vector<Vec2> uvs;
std::vector<uint32_t> indices;
};
// Two-way vertical seat-down for cone hats & helmets (uses crown-top contacts only, avoids tassel hits)
inline float seatHatOrHelmetTwoWayY(std::vector<Vec3>& hatVerts,
Vec3 headCenter,
float minBrimEyeY,
float targetClearance,
float maxDropY,
SDFFunc headSDF,
SDFFunc flatHairSDF,
void* userData) {
if (hatVerts.empty() || !headSDF) return 0.0f;
auto combinedSDF = [&](Vec3 p) -> float {
return std::min(headSDF(p, userData), flatHairSDF ? flatHairSDF(p, userData) : 1e6f);
};
float minSignedDist = 1e30f;
float lowestFrontBrimY = 1e30f;
for (const auto& v : hatVerts) {
float radialXZ = std::hypot(v.x - headCenter.x, v.z - headCenter.z);
if (v.z > headCenter.z + 0.05f) lowestFrontBrimY = std::min(lowestFrontBrimY, v.y);
// Restrict contact ray/distance to crown dome (radialXZ < 0.088f) so tassels & brims don't trigger early
if (radialXZ < 0.088f && v.y > headCenter.y + 0.025f) {
minSignedDist = std::min(minSignedDist, combinedSDF(v));
}
}
if (minSignedDist > 1e20f) return 0.0f;
float deltaY = targetClearance - minSignedDist;
if (deltaY < 0.0f) {
deltaY = std::max(deltaY, -maxDropY);
if (lowestFrontBrimY + deltaY < minBrimEyeY) {
deltaY = std::min(0.0f, minBrimEyeY - lowestFrontBrimY);
}
}
for (auto& v : hatVerts) v.y += deltaY;
return deltaY;
}
// =============================================================================
// 7. RUNTIME TWIST BONES, HEAVY BELLY SPRING (150-180 KG) & MOTION VALIDATOR
// =============================================================================
struct HeavyBellySpringState {
Vec3  offset   = {0.0f, 0.0f, 0.0f};
Vec3  velocity = {0.0f, 0.0f, 0.0f};
float massKg          = 21.0f;
float stiffness       = 520.0f; // ~0.95 Hz heavy bounce
float damping         = 98.0f;  // zeta ~ 0.50 (settles in 1.5-2 heavy oscillations)
float maxDisplacement = 0.055f; // 5.5 cm travel limit
};
inline void updateHeavyBellySpring(HeavyBellySpringState& state,
Vec3 pelvisWorldAccel,
float hipForwardPitchRad,
float dt) {
dt = std::clamp(dt, 0.0f, 0.033f);
Vec3 restTarget = { 0.0f, -std::sin(std::max(0.0f, hipForwardPitchRad)) * 0.018f,
std::sin(std::max(0.0f, hipForwardPitchRad)) * 0.024f };
Vec3 springForce  = (restTarget - state.offset) * state.stiffness;
Vec3 dampingForce = state.velocity * (-state.damping);
Vec3 inertial     = pelvisWorldAccel * (-state.massKg * 0.45f);
Vec3 accel = (springForce + dampingForce + inertial) * (1.0f / state.massKg);
state.velocity += accel * dt;
state.offset   += state.velocity * dt;
float dist = state.offset.length();
if (dist > state.maxDisplacement) {
state.offset = state.offset * (state.maxDisplacement / dist);
float outVel = dot(state.velocity, state.offset.normalize());
if (outVel > 0.0f) state.velocity = state.velocity - state.offset.normalize() * outVel;
}
}
// =============================================================================
// 8. CALIBRATED HERO PRESETS (4 HEROINES + 5 MEN)
// =============================================================================
enum class TopknotStyle {
None,
HighRedCordPlume,   // 01-Rensei: 4-turn crimson cord + flaring silver brush plume
GoldCuffFoldedLoop  // 04-Tamotsu: wide gold metal band + thick 180-deg folded hair loop
};
struct CharacterPreset {
std::string        id;
float              neckScaleXZ      = 1.0f;
float              sexMorph         = 0.0f; // 0.0 = male, 1.0 = female
DirectNoseTarget   nose;
FaceContourParams  contour;
PhotorealSkinStyle skin;
// Hair & Facial Hair
bool         hasFrontBangs        = false;
float        partingX             = 0.0f;
float        partStrength         = 0.50f;
float        partVolumeLift       = 0.0055f;
float        bangLength           = 0.085f;
float        sideLength           = 0.160f;
float        backLength           = 0.220f;
float        eyeCoverSide         = 0.0f;
float        eyeCoverLength       = 0.115f;
float        waveAmp              = 0.0020f;
bool         gatherToPonytail     = false;
bool         keepLowerNapeLoose   = true;
Vec3         ponytailTiePos       = {0.0f, 0.08f, -0.09f};
TopknotStyle topknot              = TopknotStyle::None;
bool         hasRedHeadband       = false;
bool         hasSingleStrayLock   = false;
bool         hasBeard             = false;
bool         hasHandlebarMustache = false;
float        beardLength          = 0.0f;
float        mustacheLength       = 0.0f;
float        grayHairRatio        = 0.0f;
};
// --- HEROINES ---
inline CharacterPreset getHeroine01_ScarredWarrior() {
CharacterPreset p{};
p.id = "Heroine_01_ScarredWarrior"; p.sexMorph = 1.0f;
p.nose = { 0.0018f, 0.0175f, 1.04f, 0.0185f, 0.0f, 0.42f, -0.0015f, +0.0012f };
p.contour = { 0.015f, 1.01f, 0.90f, 0.94f, 0.97f, 0.0025f, 0.0035f, 0.012f, 1.15f, true };
p.skin.baseSkinLinear = {0.54f, 0.35f, 0.25f}; p.skin.hairColorLinear = {0.055f, 0.038f, 0.028f};
p.skin.irisColorLinear = {0.16f, 0.09f, 0.03f}; p.skin.cheekBlushAmount = 0.16f;
p.skin.freckleIntensity = 0.68f; p.skin.hasNoseBridgeScar = true;
p.hasFrontBangs = true; p.partingX = -0.034f; p.eyeCoverSide = +1.0f; p.eyeCoverLength = 0.115f;
p.gatherToPonytail = true; p.ponytailTiePos = {0.0f, 0.075f, -0.090f}; p.hasRedHeadband = true;
return p;
}
inline CharacterPreset getHeroine02_AmberBob() {
CharacterPreset p{};
p.id = "Heroine_02_AmberBob"; p.sexMorph = 1.0f;
p.nose = { 0.0010f, 0.0160f, 0.94f, 0.0170f, 0.0f, 0.45f, -0.0020f, +0.0018f };
p.contour = { 0.016f, 1.02f, 0.89f, 0.93f, 0.96f, 0.0025f, 0.0038f, 0.013f, 1.15f, true };
p.skin.baseSkinLinear = {0.64f, 0.44f, 0.34f}; p.skin.hairColorLinear = {0.085f, 0.055f, 0.036f};
p.skin.irisColorLinear = {0.56f, 0.28f, 0.03f}; p.skin.cheekBlushAmount = 0.28f; p.skin.freckleIntensity = 0.0f;
p.hasFrontBangs = false; p.partingX = 0.0f; p.partStrength = 0.78f; p.partVolumeLift = 0.0055f;
p.bangLength = 0.165f; p.sideLength = 0.185f; p.backLength = 0.195f; p.waveAmp = 0.0014f;
p.hasRedHeadband = false; // Clean center-parted bob (no headband)
return p;
}
inline CharacterPreset getHeroine03_FreckledHalfUp() {
CharacterPreset p{};
p.id = "Heroine_03_FreckledHalfUp"; p.sexMorph = 1.0f;
p.nose = { 0.0012f, 0.0162f, 0.92f, 0.0168f, 0.0f, 0.45f, -0.0018f, +0.0015f };
p.contour = { 0.016f, 1.01f, 0.89f, 0.93f, 0.96f, 0.0025f, 0.0038f, 0.013f, 1.15f, true };
p.skin.baseSkinLinear = {0.61f, 0.41f, 0.31f}; p.skin.hairColorLinear = {0.075f, 0.045f, 0.030f};
p.skin.irisColorLinear = {0.22f, 0.12f, 0.04f}; p.skin.cheekBlushAmount = 0.20f; p.skin.freckleIntensity = 0.78f;
p.hasFrontBangs = false; p.partStrength = 0.45f; p.partVolumeLift = 0.005f;
p.bangLength = 0.220f; p.sideLength = 0.340f; p.backLength = 0.380f;
p.gatherToPonytail = true; p.ponytailTiePos = {0.0f, 0.080f, -0.088f};
return p;
}
inline CharacterPreset getHeroine04_CrimsonSlickHair() {
CharacterPreset p{};
p.id = "Heroine_04_CrimsonSlickHair"; p.sexMorph = 1.0f;
p.nose = { 0.0006f, 0.0168f, 0.86f, 0.0160f, 0.0f, 0.40f, -0.0010f, +0.0010f }; // Dead-straight slender bridge
p.contour = { 0.018f, 1.02f, 0.885f, 0.92f, 0.95f, 0.0030f, 0.0038f, 0.014f, 1.16f, true };
p.skin.baseSkinLinear = {0.72f, 0.56f, 0.48f}; p.skin.hairColorLinear = {0.018f, 0.018f, 0.020f};
p.skin.irisColorLinear = {0.46f, 0.05f, 0.04f}; p.skin.cheekBlushAmount = 0.09f; p.skin.freckleIntensity = 0.05f;
p.skin.hasBeautyMark = true; p.skin.beautyMarkOffset = {0.032f, -0.014f, 0.0f}; p.skin.redEyelinerWing = 0.85f;
p.hasFrontBangs = false; p.partStrength = 0.30f; p.partVolumeLift = 0.002f; p.waveAmp = 0.0005f;
p.bangLength = 0.240f; p.sideLength = 0.340f; p.backLength = 0.380f;
p.gatherToPonytail = true; p.ponytailTiePos = {0.0f, 0.045f, -0.095f};
return p;
}
// --- MEN ---
inline CharacterPreset getHero01_Rensei() {
CharacterPreset p{};
p.id = "Hero_01_Rensei"; p.neckScaleXZ = 1.00f;
p.nose = { 0.0022f, 0.0185f, 0.88f, 0.0168f, 0.0f, 0.40f, -0.0015f, +0.0018f };
p.contour = { 0.015f, 0.97f, 0.85f, 0.87f, 0.90f, 0.0050f, 0.0035f, 0.018f, 1.10f, false };
p.skin.baseSkinLinear = {0.66f, 0.49f, 0.39f}; p.skin.hairColorLinear = {0.68f, 0.69f, 0.72f};
p.skin.irisColorLinear = {0.16f, 0.28f, 0.46f}; p.skin.freckleIntensity = 0.18f;
p.skin.hasBeautyMark = true; p.skin.beautyMarkOffset = {0.032f, -0.015f, 0.0f}; // Left cheekbone mole
p.hasFrontBangs = false; p.partStrength = 0.12f; p.partVolumeLift = 0.0055f;
p.bangLength = 0.175f; p.sideLength = 0.155f; p.backLength = 0.145f; p.waveAmp = 0.0012f;
p.gatherToPonytail = true; p.keepLowerNapeLoose = true; p.ponytailTiePos = {0.0f, 0.115f, -0.015f};
p.topknot = TopknotStyle::HighRedCordPlume; p.grayHairRatio = 1.0f;
return p;
}
inline CharacterPreset getHero02_Gendo() {
CharacterPreset p{};
p.id = "Hero_02_Gendo"; p.neckScaleXZ = 1.02f;
p.nose = { 0.0026f, 0.0190f, 0.94f, 0.0175f, 0.0f, 0.42f, -0.0035f, +0.0005f };
p.contour = { 0.015f, 0.99f, 0.87f, 0.92f, 0.94f, 0.0050f, 0.0035f, 0.018f, 1.10f, false };
p.skin.baseSkinLinear = {0.58f, 0.42f, 0.30f}; p.skin.hairColorLinear = {0.022f, 0.022f, 0.024f};
p.skin.irisColorLinear = {0.24f, 0.28f, 0.11f}; p.skin.freckleIntensity = 0.14f;
p.hasFrontBangs = false; p.partingX = -0.012f; p.partStrength = 0.24f; p.partVolumeLift = 0.0120f;
p.bangLength = 0.145f; p.sideLength = 0.145f; p.backLength = 0.155f; p.waveAmp = 0.0026f;
p.gatherToPonytail = false; p.topknot = TopknotStyle::None;
return p;
}
inline CharacterPreset getHero03_Haruki() {
CharacterPreset p{};
p.id = "Hero_03_Haruki"; p.neckScaleXZ = 0.98f;
p.nose = { 0.0014f, 0.0168f, 0.96f, 0.0178f, 0.0f, 0.45f, -0.0020f, +0.0022f };
p.contour = { 0.015f, 0.98f, 0.88f, 0.89f, 0.92f, 0.0040f, 0.0035f, 0.018f, 1.12f, false };
p.skin.baseSkinLinear = {0.62f, 0.45f, 0.33f}; p.skin.hairColorLinear = {0.110f, 0.065f, 0.038f};
p.skin.irisColorLinear = {0.24f, 0.12f, 0.04f}; p.skin.freckleIntensity = 0.22f;
p.hasFrontBangs = false; p.partingX = +0.018f; p.partStrength = 0.48f; p.partVolumeLift = 0.0135f;
p.bangLength = 0.125f; p.sideLength = 0.125f; p.backLength = 0.115f; p.waveAmp = 0.0034f;
p.gatherToPonytail = false; p.topknot = TopknotStyle::None;
return p;
}
inline CharacterPreset getHero04_Tamotsu() {
CharacterPreset p{};
p.id = "Hero_04_Tamotsu"; p.neckScaleXZ = 1.14f;
p.nose = { 0.0032f, 0.0215f, 1.22f, 0.0225f, 0.0055f, 0.36f, -0.0060f, -0.0010f };
p.contour = { 0.015f, 1.00f, 0.93f, 0.96f, 1.06f, 0.0030f, 0.0030f, 0.015f, 1.16f, false };
p.skin.baseSkinLinear = {0.56f, 0.37f, 0.25f}; p.skin.noseTipRedTint = {0.88f, 0.34f, 0.28f};
p.skin.noseTipRedness = 0.58f; p.skin.hairColorLinear = {0.065f, 0.042f, 0.028f};
p.skin.irisColorLinear = {0.18f, 0.10f, 0.04f}; p.skin.freckleIntensity = 0.42f; p.skin.poreDepthScale = 1.25f;
p.hasFrontBangs = false; p.partingX = +0.016f; p.partStrength = 0.15f; p.partVolumeLift = 0.0085f;
p.bangLength = 0.180f; p.sideLength = 0.165f; p.backLength = 0.160f; p.waveAmp = 0.0022f;
p.gatherToPonytail = true; p.keepLowerNapeLoose = false; p.ponytailTiePos = {0.0f, 0.112f, -0.025f};
p.topknot = TopknotStyle::GoldCuffFoldedLoop; p.hasSingleStrayLock = true;
p.hasBeard = true; p.hasHandlebarMustache = true; p.beardLength = 0.022f; p.mustacheLength = 0.032f;
p.grayHairRatio = 0.30f;
return p;
}
inline CharacterPreset getHero05_TattooedMonk() {
CharacterPreset p{};
p.id = "Hero_05_TattooedMonk"; p.neckScaleXZ = 1.10f;
p.nose = { 0.0028f, 0.0195f, 1.04f, 0.0188f, 0.0f, 0.40f, -0.0035f, +0.0005f };
p.contour = { 0.015f, 1.02f, 0.91f, 0.95f, 1.04f, 0.0030f, 0.0035f, 0.016f, 1.14f, false };
p.skin.baseSkinLinear = {0.57f, 0.39f, 0.27f}; p.skin.hairColorLinear = {0.025f, 0.022f, 0.020f};
p.skin.irisColorLinear = {0.14f, 0.08f, 0.03f}; p.skin.freckleIntensity = 0.24f;
p.skin.cropScalpDensity = 0.35f; p.skin.hasTattoo = true; p.skin.tattooInkLinear = {0.03f, 0.14f, 0.42f};
p.topknot = TopknotStyle::None; // Clean-shaven bare scalp (brows only)
return p;
}
} // namespace RokuganKit::Unified


