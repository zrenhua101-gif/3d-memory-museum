// =============================================================================
//  3D Memory Museum of Everyday Objects
//  OpenGL 1.x fixed-function renderer, Win32/WGL window, no external libraries.
//
//  Features
//    - 3D exhibition hall (floor / walls / ceiling / cove lighting / wall frames)
//    - 8 exhibits: clock, lamp, camera, phone, kettle, computer, desk, chair
//    - model pipeline : built-in "modeler" -> OBJ export -> OBJ import -> place
//    - texture pipeline : procedural textures (terrazzo floor / plaster / wood)
//    - lighting : 1 fill light + 7 spot lights (spot light per exhibit)
//    - camera : free walk (WASD + mouse), 6 preset views
//    - interaction : object rotation (auto / key), lighting on/off, screenshot
//    - exhibit info : click an exhibit -> name + short description card
//    - focus mode : selected exhibit gets a camera dolly-in, a rebalanced
//                   spot light and a pulsing floor ring, so it stands out
//
//  Build (MSVC):  cl /O2 /EHsc museum.cpp /Fe:museum.exe
//  Build (MinGW): g++ -O2 -o museum.exe museum.cpp -lopengl32 -lgdi32 -luser32 -mwindows
//  Run  (demo):   museum.exe --shots     -> screenshots/*.bmp
//  Run  (play):   museum.exe             -> interactive window
// =============================================================================
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <GL/gl.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>
#include <vector>

#pragma comment(lib, "opengl32.lib")
#pragma comment(lib, "gdi32.lib")
#pragma comment(lib, "user32.lib")
#pragma comment(linker, "/SUBSYSTEM:WINDOWS")

// ------------------------------------------------------------------ constants
static const float PI_F     = 3.14159265358979f;
static const int   SCR_W    = 1600;
static const int   SCR_H    = 900;
static const float ROOM_X   = 7.0f;     // half width  (x in [-7, 7])
static const float ROOM_Z   = 11.0f;    // half depth  (z in [-11, 11])
static const float ROOM_H   = 5.2f;     // height
static const float PED_TOP  = 0.93f;    // pedestal top height

// ------------------------------------------------------ window / GL runtime state
static HWND  gHwnd = NULL;
static HDC   gHdc  = NULL;
static HGLRC gGl   = NULL;
static int   gW = SCR_W, gH = SCR_H;
static bool  gRunning = true;
static bool  gKeys[256];
static bool  gMouseDown = false;
static POINT gMouseLast;
static int   gMouseX = SCR_W / 2, gMouseY = SCR_H / 2;
static int   gMouseDragDist = 0;
static bool  gMouseDragged = false;
static bool  gMouseLook = false;      // game-style pointer lock, enabled for the interactive window
static bool  gCursorHidden = false;
static POINT gLastCursor = {0, 0};
static bool  gWantShot = false;

// ------------------------------------------------------------------ small math
struct V3 {
    float x, y, z;
    V3() : x(0.0f), y(0.0f), z(0.0f) {}
    V3(float a, float b, float c) : x(a), y(b), z(c) {}
};

static float deg2rad(float d) { return d * PI_F / 180.0f; }
static V3 vadd(V3 a, V3 b) { return V3(a.x + b.x, a.y + b.y, a.z + b.z); }
static V3 vsub(V3 a, V3 b) { return V3(a.x - b.x, a.y - b.y, a.z - b.z); }
static V3 vmul(V3 a, float s) { return V3(a.x * s, a.y * s, a.z * s); }
static float vdot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V3 vcross(V3 a, V3 b) {
    return V3(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x);
}
static V3 vnorm(V3 a) {
    float l = sqrtf(vdot(a, a));
    if (l < 1e-6f) return V3(0.0f, 1.0f, 0.0f);
    return vmul(a, 1.0f / l);
}
static float clampf(float v, float lo, float hi) {
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
}

// ------------------------------------------------------- selection / focus
static int   gSelected   = -1;      // index into gExhibits, -1 = nothing focused
static int   gHover      = -1;
static float gFocusBlend = 0.0f;    // 0 = hall lighting, 1 = focused lighting
static float gInfoAlpha  = 0.0f;    // fade in/out of the info card
static float gEmitBoost  = 0.0f;    // small emissive lift for the focused exhibit
static float gTimeSec    = 0.0f;

// ------------------------------------------------------------- mesh & geometry
struct Vert { float px, py, pz, nx, ny, nz, u, v; };
struct Mesh { std::vector<Vert> v; void clear() { v.clear(); } };

static void pushVert(Mesh& m, V3 p, V3 n, float u, float v) {
    Vert t;
    t.px = p.x; t.py = p.y; t.pz = p.z;
    t.nx = n.x; t.ny = n.y; t.nz = n.z;
    t.u = u; t.v = v;
    m.v.push_back(t);
}

// a -> b -> c -> d  (counter clockwise when seen from outside)
static void addQuad(Mesh& m, V3 a, V3 b, V3 c, V3 d, V3 n, float uvScale) {
    float ub = sqrtf(vdot(vsub(b, a), vsub(b, a))) * uvScale;
    float vb = sqrtf(vdot(vsub(d, a), vsub(d, a))) * uvScale;
    pushVert(m, a, n, 0.0f, 0.0f);
    pushVert(m, b, n, ub, 0.0f);
    pushVert(m, c, n, ub, vb);
    pushVert(m, a, n, 0.0f, 0.0f);
    pushVert(m, c, n, ub, vb);
    pushVert(m, d, n, 0.0f, vb);
}

static void addBox(Mesh& m, V3 c, V3 s, float uvScale) {
    float x0 = c.x - s.x * 0.5f, x1 = c.x + s.x * 0.5f;
    float y0 = c.y - s.y * 0.5f, y1 = c.y + s.y * 0.5f;
    float z0 = c.z - s.z * 0.5f, z1 = c.z + s.z * 0.5f;
    addQuad(m, V3(x0, y1, z1), V3(x1, y1, z1), V3(x1, y1, z0), V3(x0, y1, z0), V3(0, 1, 0), uvScale);
    addQuad(m, V3(x0, y0, z0), V3(x1, y0, z0), V3(x1, y0, z1), V3(x0, y0, z1), V3(0, -1, 0), uvScale);
    addQuad(m, V3(x0, y0, z1), V3(x1, y0, z1), V3(x1, y1, z1), V3(x0, y1, z1), V3(0, 0, 1), uvScale);
    addQuad(m, V3(x1, y0, z0), V3(x0, y0, z0), V3(x0, y1, z0), V3(x1, y1, z0), V3(0, 0, -1), uvScale);
    addQuad(m, V3(x1, y0, z1), V3(x1, y0, z0), V3(x1, y1, z0), V3(x1, y1, z1), V3(1, 0, 0), uvScale);
    addQuad(m, V3(x0, y0, z0), V3(x0, y0, z1), V3(x0, y1, z1), V3(x0, y1, z0), V3(-1, 0, 0), uvScale);
}

// cylinder / cone along +Y, base centre = b
static void addCyl(Mesh& m, V3 b, float rBot, float rTop, float h, int seg, bool caps) {
    if (seg < 3) seg = 3;
    for (int i = 0; i < seg; i++) {
        float a0 = 2.0f * PI_F * (float)i / (float)seg;
        float a1 = 2.0f * PI_F * (float)(i + 1) / (float)seg;
        float c0 = cosf(a0), s0 = sinf(a0), c1 = cosf(a1), s1 = sinf(a1);
        V3 p00(b.x + rBot * c0, b.y, b.z + rBot * s0);
        V3 p01(b.x + rBot * c1, b.y, b.z + rBot * s1);
        V3 p10(b.x + rTop * c0, b.y + h, b.z + rTop * s0);
        V3 p11(b.x + rTop * c1, b.y + h, b.z + rTop * s1);
        float am = (a0 + a1) * 0.5f;
        V3 n = vnorm(V3(cosf(am) * h, rBot - rTop, sinf(am) * h));
        addQuad(m, p00, p10, p11, p01, n, 1.0f);
        if (caps) {
            pushVert(m, b, V3(0, -1, 0), (c0 + c1) * 0.5f + 0.5f, (s0 + s1) * 0.5f + 0.5f);
            pushVert(m, p00, V3(0, -1, 0), c0 * 0.5f + 0.5f, s0 * 0.5f + 0.5f);
            pushVert(m, p01, V3(0, -1, 0), c1 * 0.5f + 0.5f, s1 * 0.5f + 0.5f);
            V3 top(b.x, b.y + h, b.z);
            pushVert(m, top, V3(0, 1, 0), 0.5f, 0.5f);
            pushVert(m, p11, V3(0, 1, 0), c1 * 0.5f + 0.5f, s1 * 0.5f + 0.5f);
            pushVert(m, p10, V3(0, 1, 0), c0 * 0.5f + 0.5f, s0 * 0.5f + 0.5f);
        }
    }
}

static void appendMesh(Mesh& dst, const Mesh& src) {
    for (size_t i = 0; i < src.v.size(); i++) dst.v.push_back(src.v[i]);
}

static void meshTranslate(Mesh& m, float dx, float dy, float dz) {
    for (size_t i = 0; i < m.v.size(); i++) {
        m.v[i].px += dx; m.v[i].py += dy; m.v[i].pz += dz;
    }
}

static void meshRotX(Mesh& m, float deg) {
    float c = cosf(deg2rad(deg)), s = sinf(deg2rad(deg));
    for (size_t i = 0; i < m.v.size(); i++) {
        float y = m.v[i].py, z = m.v[i].pz;
        m.v[i].py = y * c - z * s;
        m.v[i].pz = y * s + z * c;
        float ny = m.v[i].ny, nz = m.v[i].nz;
        m.v[i].ny = ny * c - nz * s;
        m.v[i].nz = ny * s + nz * c;
    }
}

static void meshRotY(Mesh& m, float deg) {
    float c = cosf(deg2rad(deg)), s = sinf(deg2rad(deg));
    for (size_t i = 0; i < m.v.size(); i++) {
        float x = m.v[i].px, z = m.v[i].pz;
        m.v[i].px = x * c + z * s;
        m.v[i].pz = -x * s + z * c;
        float nx = m.v[i].nx, nz = m.v[i].nz;
        m.v[i].nx = nx * c + nz * s;
        m.v[i].nz = -nx * s + nz * c;
    }
}

static void meshRotZ(Mesh& m, float deg) {
    float c = cosf(deg2rad(deg)), s = sinf(deg2rad(deg));
    for (size_t i = 0; i < m.v.size(); i++) {
        float x = m.v[i].px, y = m.v[i].py;
        m.v[i].px = x * c - y * s;
        m.v[i].py = x * s + y * c;
        float nx = m.v[i].nx, ny = m.v[i].ny;
        m.v[i].nx = nx * c - ny * s;
        m.v[i].ny = nx * s + ny * c;
    }
}

// ------------------------------------------------------------------ OBJ files
// one triangle per 3 lines of "f a/b/c" - vertices are written unshared so the
// loader is a very small, very predictable piece of code.
static bool saveOBJ(const Mesh& m, const char* path) {
    FILE* f = fopen(path, "wb");
    if (!f) return false;
    fprintf(f, "# 3D Memory Museum generated model\n");
    fprintf(f, "# triangles: %d\n", (int)(m.v.size() / 3));
    for (size_t i = 0; i < m.v.size(); i++)
        fprintf(f, "v %.5f %.5f %.5f\n", m.v[i].px, m.v[i].py, m.v[i].pz);
    for (size_t i = 0; i < m.v.size(); i++)
        fprintf(f, "vt %.5f %.5f\n", m.v[i].u, m.v[i].v);
    for (size_t i = 0; i < m.v.size(); i++)
        fprintf(f, "vn %.5f %.5f %.5f\n", m.v[i].nx, m.v[i].ny, m.v[i].nz);
    for (size_t i = 0; i + 2 < m.v.size(); i += 3) {
        fprintf(f, "f %d/%d/%d %d/%d/%d %d/%d/%d\n",
                (int)i + 1, (int)i + 1, (int)i + 1,
                (int)i + 2, (int)i + 2, (int)i + 2,
                (int)i + 3, (int)i + 3, (int)i + 3);
    }
    fclose(f);
    return true;
}

static bool loadOBJ(const char* path, Mesh& out) {
    FILE* f = fopen(path, "rb");
    if (!f) return false;
    std::vector<float> P, T, N;   // flat: P 3/vertex, T 2/vertex, N 3/vertex
    Mesh m;
    char line[512];
    bool ok = true;
    while (fgets(line, (int)sizeof(line), f)) {
        if (line[0] == 'v' && line[1] == ' ') {
            float a = 0, b = 0, c = 0;
            if (sscanf(line, "v %f %f %f", &a, &b, &c) == 3) {
                P.push_back(a); P.push_back(b); P.push_back(c);
            }
        } else if (line[0] == 'v' && line[1] == 't') {
            float a = 0, b = 0;
            if (sscanf(line, "vt %f %f", &a, &b) == 2) { T.push_back(a); T.push_back(b); }
        } else if (line[0] == 'v' && line[1] == 'n') {
            float a = 0, b = 0, c = 0;
            if (sscanf(line, "vn %f %f %f", &a, &b, &c) == 3) {
                N.push_back(a); N.push_back(b); N.push_back(c);
            }
        } else if (line[0] == 'f' && line[1] == ' ') {
            int vi[3], ti[3], ni[3];
            int cnt = sscanf(line, "f %d/%d/%d %d/%d/%d %d/%d/%d",
                             &vi[0], &ti[0], &ni[0],
                             &vi[1], &ti[1], &ni[1],
                             &vi[2], &ti[2], &ni[2]);
            if (cnt != 9) { continue; }
            for (int k = 0; k < 3; k++) {
                int a = vi[k] - 1, b = ti[k] - 1, c = ni[k] - 1;
                if (a < 0 || (a + 1) * 3 > (int)P.size()) { ok = false; break; }
                if (b < 0 || (b + 1) * 2 > (int)T.size()) { ok = false; break; }
                if (c < 0 || (c + 1) * 3 > (int)N.size()) { ok = false; break; }
                Vert v;
                v.px = P[a * 3 + 0]; v.py = P[a * 3 + 1]; v.pz = P[a * 3 + 2];
                v.nx = N[c * 3 + 0]; v.ny = N[c * 3 + 1]; v.nz = N[c * 3 + 2];
                v.u  = T[b * 2 + 0]; v.v  = T[b * 2 + 1];
                m.v.push_back(v);
            }
            if (!ok) break;
        }
    }
    fclose(f);
    if (!ok || m.v.empty()) return false;
    out = m;
    return true;
}

// -------------------------------------------------------------- model builders
// local space: origin = centre of the object base, +Y up, front = +Z
static void buildPedestal(Mesh& m) {
    addBox(m, V3(0, 0.015f, 0), V3(0.68f, 0.03f, 0.68f), 1.0f);
    addBox(m, V3(0, 0.465f, 0), V3(0.56f, 0.87f, 0.56f), 1.0f);
    addBox(m, V3(0, 0.915f, 0), V3(0.64f, 0.03f, 0.64f), 1.0f);
}

static void buildClockDark(Mesh& m) {
    addCyl(m, V3(0, 0.001f, 0), 0.085f, 0.10f, 0.018f, 20, true);   // base
    addBox(m, V3(0, 0.058f, 0), V3(0.035f, 0.10f, 0.035f), 1.0f);   // neck
    Mesh disc;
    addCyl(disc, V3(0, 0, 0), 0.158f, 0.158f, 0.048f, 28, true);
    meshRotX(disc, 90.0f);                 // +Y axis -> +Z axis
    meshTranslate(disc, 0.0f, 0.235f, 0.0f);
    appendMesh(m, disc);
    Mesh h1;                               // minute hand
    addBox(h1, V3(0, 0.042f, 0), V3(0.016f, 0.084f, 0.008f), 1.0f);
    meshRotZ(h1, 18.0f);
    meshTranslate(h1, 0.0f, 0.235f, 0.062f);
    appendMesh(m, h1);
    Mesh h2;                               // hour hand
    addBox(h2, V3(0, 0.028f, 0), V3(0.014f, 0.056f, 0.008f), 1.0f);
    meshRotZ(h2, 108.0f);
    meshTranslate(h2, 0.0f, 0.235f, 0.064f);
    appendMesh(m, h2);
}

static void buildClockFace(Mesh& m) {
    Mesh d;
    addCyl(d, V3(0, 0, 0), 0.136f, 0.136f, 0.016f, 28, true);
    meshRotX(d, 90.0f);
    meshTranslate(d, 0.0f, 0.235f, 0.048f);
    appendMesh(m, d);
}

static void buildLampDark(Mesh& m) {
    addCyl(m, V3(0, 0, 0), 0.105f, 0.115f, 0.022f, 24, true);
    addCyl(m, V3(0, 0.022f, 0), 0.014f, 0.012f, 0.40f, 12, true);
    addCyl(m, V3(0, 0.418f, 0), 0.030f, 0.030f, 0.03f, 12, true);
}

static void buildLampShade(Mesh& m) {
    Mesh s;
    addCyl(s, V3(0, 0, 0), 0.205f, 0.115f, 0.185f, 26, false);
    meshTranslate(s, 0.0f, 0.432f, 0.0f);
    appendMesh(m, s);
}

static void buildCameraBody(Mesh& m) {
    addBox(m, V3(0, 0.018f, 0), V3(0.20f, 0.036f, 0.10f), 1.0f);
    addBox(m, V3(0, 0.115f, 0), V3(0.24f, 0.16f, 0.105f), 1.0f);
}

static void buildCameraLens(Mesh& m) {
    Mesh l;
    addCyl(l, V3(0, 0, 0), 0.055f, 0.050f, 0.10f, 20, true);
    meshRotX(l, 90.0f);
    meshTranslate(l, 0.0f, 0.115f, 0.05f);
    appendMesh(m, l);
}

static void buildCameraTop(Mesh& m) {
    addBox(m, V3(0.0f, 0.216f, -0.012f), V3(0.075f, 0.045f, 0.07f), 1.0f);
    addCyl(m, V3(0.075f, 0.236f, 0.0f), 0.022f, 0.022f, 0.018f, 12, true);
    addCyl(m, V3(-0.078f, 0.236f, 0.0f), 0.014f, 0.014f, 0.024f, 12, true);
}

static void buildPhoneBody(Mesh& m) {
    addBox(m, V3(0, 0.008f, 0.004f), V3(0.062f, 0.016f, 0.05f), 1.0f);
    Mesh b;
    addBox(b, V3(0, 0, 0), V3(0.078f, 0.155f, 0.014f), 1.0f);
    meshRotX(b, -8.0f);
    meshTranslate(b, 0.0f, 0.096f, 0.012f);
    appendMesh(m, b);
}

static void buildPhoneScreen(Mesh& m) {
    Mesh s;
    addBox(s, V3(0, 0, 0.0085f), V3(0.062f, 0.132f, 0.003f), 1.0f);
    meshRotX(s, -8.0f);
    meshTranslate(s, 0.0f, 0.096f, 0.012f);
    appendMesh(m, s);
}

static void buildKettleBody(Mesh& m) {
    addCyl(m, V3(0, 0, 0), 0.095f, 0.088f, 0.020f, 24, true);
    addCyl(m, V3(0, 0.020f, 0), 0.088f, 0.068f, 0.150f, 24, true);
}

static void buildKettleDark(Mesh& m) {
    addCyl(m, V3(0, 0.170f, 0), 0.052f, 0.045f, 0.018f, 20, true);
    addCyl(m, V3(0, 0.188f, 0), 0.012f, 0.010f, 0.016f, 10, true);
    Mesh s;                                // spout
    addCyl(s, V3(0, 0, 0), 0.016f, 0.011f, 0.09f, 10, true);
    meshRotZ(s, -38.0f);
    meshTranslate(s, 0.086f, 0.098f, 0.0f);
    appendMesh(m, s);
    addBox(m, V3(-0.100f, 0.100f, 0), V3(0.022f, 0.100f, 0.030f), 1.0f);
    addBox(m, V3(-0.076f, 0.150f, 0), V3(0.055f, 0.022f, 0.030f), 1.0f);
    addBox(m, V3(-0.076f, 0.050f, 0), V3(0.055f, 0.022f, 0.030f), 1.0f);
}

static void buildDeskTop(Mesh& m) {
    addBox(m, V3(0, 0.745f, 0), V3(1.15f, 0.05f, 0.58f), 1.4f);
}

static void buildDeskLeg(Mesh& m) {
    const float xs[2] = { -0.52f, 0.52f };
    const float zs[2] = { -0.24f, 0.24f };
    for (int i = 0; i < 2; i++)
        for (int j = 0; j < 2; j++)
            addBox(m, V3(xs[i], 0.36f, zs[j]), V3(0.05f, 0.72f, 0.05f), 2.0f);
}

static void buildChairSeat(Mesh& m) {
    addBox(m, V3(0, 0.440f, 0), V3(0.42f, 0.055f, 0.42f), 2.0f);
    addBox(m, V3(0, 0.630f, -0.185f), V3(0.40f, 0.32f, 0.05f), 2.0f);
}

static void buildChairFrame(Mesh& m) {
    const float xs[2] = { -0.17f, 0.17f };
    const float zs[2] = { -0.17f, 0.17f };
    for (int i = 0; i < 2; i++)
        for (int j = 0; j < 2; j++)
            addBox(m, V3(xs[i], 0.210f, zs[j]), V3(0.04f, 0.42f, 0.04f), 2.0f);
    addBox(m, V3(-0.185f, 0.560f, -0.200f), V3(0.04f, 0.48f, 0.04f), 2.0f);
    addBox(m, V3(0.185f, 0.560f, -0.200f), V3(0.04f, 0.48f, 0.04f), 2.0f);
}

static void buildPcTower(Mesh& m) {
    addBox(m, V3(-0.170f, 0.190f, -0.130f), V3(0.17f, 0.38f, 0.32f), 1.5f);
}

static void buildPcMonitor(Mesh& m) {
    addBox(m, V3(0.030f, 0.008f, 0.040f), V3(0.22f, 0.016f, 0.14f), 1.5f);
    addBox(m, V3(0.030f, 0.100f, 0.020f), V3(0.04f, 0.20f, 0.035f), 1.5f);
    addBox(m, V3(0.030f, 0.310f, 0.020f), V3(0.42f, 0.26f, 0.032f), 1.5f);
}

static void buildPcScreen(Mesh& m) {
    addBox(m, V3(0.030f, 0.310f, 0.040f), V3(0.375f, 0.225f, 0.004f), 1.0f);
}

static void buildPcKeyboard(Mesh& m) {
    addBox(m, V3(0.030f, 0.008f, 0.220f), V3(0.35f, 0.014f, 0.115f), 1.5f);
}

static void buildFrameWood(Mesh& m) {
    addBox(m, V3(0, 0.530f, 0), V3(1.64f, 0.06f, 0.07f), 1.5f);
    addBox(m, V3(0, -0.530f, 0), V3(1.64f, 0.06f, 0.07f), 1.5f);
    addBox(m, V3(-0.790f, 0, 0), V3(0.06f, 1.12f, 0.07f), 1.5f);
    addBox(m, V3(0.790f, 0, 0), V3(0.06f, 1.12f, 0.07f), 1.5f);
}

static void buildPanelArt(Mesh& m) {
    addBox(m, V3(0, 0, -0.015f), V3(1.52f, 1.00f, 0.02f), 1.0f);
}

static void buildSpotFixture(Mesh& m) {
    addCyl(m, V3(0, -0.050f, 0), 0.070f, 0.085f, 0.10f, 16, true);
}

static void buildCeilingGlow(Mesh& m) {
    addCyl(m, V3(0, -0.060f, 0), 0.055f, 0.055f, 0.010f, 16, true);
}

// ---------------------------------------------------------------- model catalog
enum {
    OBJ_PEDESTAL = 0,
    OBJ_CLOCK_DARK, OBJ_CLOCK_FACE,
    OBJ_LAMP_DARK, OBJ_LAMP_SHADE,
    OBJ_CAMERA_BODY, OBJ_CAMERA_LENS, OBJ_CAMERA_TOP,
    OBJ_PHONE_BODY, OBJ_PHONE_SCREEN,
    OBJ_KETTLE_BODY, OBJ_KETTLE_DARK,
    OBJ_DESK_TOP, OBJ_DESK_LEG,
    OBJ_CHAIR_SEAT, OBJ_CHAIR_FRAME,
    OBJ_PC_TOWER, OBJ_PC_MONITOR, OBJ_PC_SCREEN, OBJ_PC_KEYBOARD,
    OBJ_FRAME_WOOD, OBJ_PANEL_ART,
    OBJ_SPOT_FIXTURE, OBJ_CEILING_GLOW,
    OBJ_COUNT
};

struct ObjDef {
    const char* file;
    float r, g, b;
    float shin;
    float em;
    int   woodTex;
    void (*build)(Mesh&);
};

static ObjDef gObjDefs[OBJ_COUNT] = {
    { "pedestal",      0.93f, 0.93f, 0.91f,  24.0f, 0.0f, 0, buildPedestal },
    { "clock_dark",    0.20f, 0.21f, 0.23f,  70.0f, 0.0f, 0, buildClockDark },
    { "clock_face",    0.95f, 0.94f, 0.89f,  90.0f, 0.0f, 0, buildClockFace },
    { "lamp_dark",     0.24f, 0.22f, 0.20f,  50.0f, 0.0f, 0, buildLampDark },
    { "lamp_shade",    0.96f, 0.90f, 0.76f,  12.0f, 0.10f, 0, buildLampShade },
    { "camera_body",   0.22f, 0.23f, 0.25f,  60.0f, 0.0f, 0, buildCameraBody },
    { "camera_lens",   0.08f, 0.10f, 0.13f,  95.0f, 0.0f, 0, buildCameraLens },
    { "camera_top",    0.62f, 0.64f, 0.66f,  80.0f, 0.0f, 0, buildCameraTop },
    { "phone_body",    0.15f, 0.16f, 0.18f,  75.0f, 0.0f, 0, buildPhoneBody },
    { "phone_screen",  0.55f, 0.68f, 0.85f,  95.0f, 0.30f, 0, buildPhoneScreen },
    { "kettle_body",   0.72f, 0.74f, 0.76f,  95.0f, 0.0f, 0, buildKettleBody },
    { "kettle_dark",   0.16f, 0.16f, 0.17f,  40.0f, 0.0f, 0, buildKettleDark },
    { "desk_top",      0.66f, 0.47f, 0.28f,  28.0f, 0.0f, 1, buildDeskTop },
    { "desk_leg",      0.36f, 0.27f, 0.19f,  16.0f, 0.0f, 1, buildDeskLeg },
    { "chair_seat",    0.52f, 0.50f, 0.47f,   8.0f, 0.0f, 0, buildChairSeat },
    { "chair_frame",   0.42f, 0.31f, 0.21f,  16.0f, 0.0f, 1, buildChairFrame },
    { "pc_tower",      0.19f, 0.20f, 0.22f,  45.0f, 0.0f, 0, buildPcTower },
    { "pc_monitor",    0.14f, 0.15f, 0.17f,  55.0f, 0.0f, 0, buildPcMonitor },
    { "pc_screen",     0.38f, 0.58f, 0.92f,  95.0f, 0.55f, 0, buildPcScreen },
    { "pc_keyboard",   0.55f, 0.56f, 0.58f,  30.0f, 0.0f, 0, buildPcKeyboard },
    { "frame_wood",    0.28f, 0.21f, 0.16f,  12.0f, 0.0f, 1, buildFrameWood },
    { "panel_art",     0.10f, 0.11f, 0.13f,  35.0f, 0.0f, 0, buildPanelArt },
    { "spot_fixture",  0.18f, 0.18f, 0.19f,  35.0f, 0.0f, 0, buildSpotFixture },
    { "ceiling_glow",  1.00f, 0.95f, 0.85f,   4.0f, 0.90f, 0, buildCeilingGlow }
};

static Mesh gMeshes[OBJ_COUNT];

// model pipeline: modeler -> OBJ file -> importer -> scene
static void ensureModels() {
    CreateDirectoryA("models", NULL);
    for (int i = 0; i < OBJ_COUNT; i++) {
        char path[256];
        sprintf(path, "models/%s.obj", gObjDefs[i].file);
        Mesh m;
        bool loaded = loadOBJ(path, m);
        if (!loaded) {
            // first run: export from the built-in modeler, then import it back
            Mesh built;
            gObjDefs[i].build(built);
            saveOBJ(built, path);
            Mesh reimport;
            if (loadOBJ(path, reimport)) m = reimport;
            else                          m = built;
        }
        gMeshes[i] = m;
    }
}

// --------------------------------------------------------------- GL textures
static GLuint gTexFloor = 0, gTexWall = 0, gTexWood = 0;

static unsigned char toByte(float v) {
    v = clampf(v, 0.0f, 1.0f);
    return (unsigned char)(v * 255.0f + 0.5f);
}

static void genFloorTex(std::vector<unsigned char>& px) {
    const int N = 256;
    px.resize((size_t)N * N * 3);
    unsigned int seed = 20241104u;
    for (int y = 0; y < N; y++) {
        for (int x = 0; x < N; x++) {
            seed = seed * 1103515245u + 12345u;
            float n = (float)((seed >> 16) & 255) / 255.0f;
            float base = 0.72f + 0.055f * n;
            int gx = x % 64, gy = y % 64;
            if (gx == 0 || gy == 0) base -= 0.17f;
            else if (gx == 1 || gy == 1) base += 0.035f;
            seed = seed * 1103515245u + 12345u;
            if (((seed >> 19) & 255) > 246) base += 0.13f;
            int i = (y * N + x) * 3;
            px[i + 0] = toByte(base * 1.00f);
            px[i + 1] = toByte(base * 0.985f);
            px[i + 2] = toByte(base * 0.945f);
        }
    }
}

static void genWallTex(std::vector<unsigned char>& px) {
    const int N = 256;
    px.resize((size_t)N * N * 3);
    unsigned int seed = 777u;
    for (int y = 0; y < N; y++) {
        for (int x = 0; x < N; x++) {
            seed = seed * 1103515245u + 12345u;
            float n = (float)((seed >> 16) & 255) / 255.0f;
            float vert = (float)y / (float)N;
            float base = 0.82f + 0.05f * n + 0.05f * vert;
            int gx = x % 32;
            if (gx == 0) base -= 0.022f;
            int i = (y * N + x) * 3;
            px[i + 0] = toByte(base * 1.00f);
            px[i + 1] = toByte(base * 0.975f);
            px[i + 2] = toByte(base * 0.925f);
        }
    }
}

static void genWoodTex(std::vector<unsigned char>& px) {
    const int N = 256;
    px.resize((size_t)N * N * 3);
    unsigned int seed = 4242u;
    for (int y = 0; y < N; y++) {
        for (int x = 0; x < N; x++) {
            seed = seed * 1103515245u + 12345u;
            float n = (float)((seed >> 16) & 255) / 255.0f;
            float grain = sinf((float)x * 0.28f + sinf((float)y * 0.05f) * 3.1f) * 0.5f + 0.5f;
            float base = 0.30f + 0.055f * grain + 0.03f * n;
            int i = (y * N + x) * 3;
            px[i + 0] = toByte(base * 1.85f);
            px[i + 1] = toByte(base * 1.30f);
            px[i + 2] = toByte(base * 0.80f);
        }
    }
}

static GLuint uploadTex(const std::vector<unsigned char>& px, int n) {
    GLuint id = 0;
    glGenTextures(1, &id);
    glBindTexture(GL_TEXTURE_2D, id);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
    glTexImage2D(GL_TEXTURE_2D, 0, 3, n, n, 0, GL_RGB, GL_UNSIGNED_BYTE, &px[0]);
    return id;
}

static void makeTextures() {
    std::vector<unsigned char> f, w, d;
    genFloorTex(f); genWallTex(w); genWoodTex(d);
    gTexFloor = uploadTex(f, 256);
    gTexWall  = uploadTex(w, 256);
    gTexWood  = uploadTex(d, 256);
}

// ------------------------------------------------------------------- GL draw
static void drawMesh(const Mesh& m) {
    glBegin(GL_TRIANGLES);
    for (size_t i = 0; i < m.v.size(); i++) {
        glNormal3f(m.v[i].nx, m.v[i].ny, m.v[i].nz);
        glTexCoord2f(m.v[i].u, m.v[i].v);
        glVertex3f(m.v[i].px, m.v[i].py, m.v[i].pz);
    }
    glEnd();
}

static void drawObj(int id, float x, float y, float z, float rotY) {
    const ObjDef& d = gObjDefs[id];
    glPushMatrix();
    glTranslatef(x, y, z);
    if (rotY != 0.0f) glRotatef(rotY, 0.0f, 1.0f, 0.0f);
    glColor3f(d.r, d.g, d.b);
    glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, d.shin);
    float em = clampf(d.em, 0.0f, 1.0f);
    // the focus boost is added on top instead of scaled by the base colour,
    // otherwise the dark exhibits (clock frame, camera body) stay black
    float e[4] = {
        clampf(d.r * em + 0.95f * gEmitBoost, 0.0f, 1.0f),
        clampf(d.g * em + 0.86f * gEmitBoost, 0.0f, 1.0f),
        clampf(d.b * em + 0.70f * gEmitBoost, 0.0f, 1.0f),
        1.0f
    };
    glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, e);
    if (d.woodTex) {
        glEnable(GL_TEXTURE_2D);
        glBindTexture(GL_TEXTURE_2D, gTexWood);
    } else {
        glDisable(GL_TEXTURE_2D);
    }
    drawMesh(gMeshes[id]);
    if (d.woodTex) glDisable(GL_TEXTURE_2D);
    glPopMatrix();
}

static void drawTexQuad(V3 a, V3 b, V3 c, V3 d, V3 n, float us, float vs) {
    glBegin(GL_QUADS);
    glNormal3f(n.x, n.y, n.z);
    glTexCoord2f(0.0f, 0.0f);  glVertex3f(a.x, a.y, a.z);
    glTexCoord2f(us, 0.0f);    glVertex3f(b.x, b.y, b.z);
    glTexCoord2f(us, vs);      glVertex3f(c.x, c.y, c.z);
    glTexCoord2f(0.0f, vs);    glVertex3f(d.x, d.y, d.z);
    glEnd();
}

// textured quad split into nu x nv cells - fixed function lighting is per vertex,
// so the floor and the walls need vertices to get smooth light pools
static void texQuadGrid(V3 o, V3 du, V3 dv, V3 n, float us, float vs, int nu, int nv) {
    if (nu < 1) nu = 1;
    if (nv < 1) nv = 1;
    glBegin(GL_QUADS);
    for (int j = 0; j < nv; j++) {
        float t0 = (float)j / (float)nv, t1 = (float)(j + 1) / (float)nv;
        for (int i = 0; i < nu; i++) {
            float s0 = (float)i / (float)nu, s1 = (float)(i + 1) / (float)nu;
            V3 a = vadd(o, vadd(vmul(du, s0), vmul(dv, t0)));
            V3 b = vadd(o, vadd(vmul(du, s1), vmul(dv, t0)));
            V3 c = vadd(o, vadd(vmul(du, s1), vmul(dv, t1)));
            V3 d = vadd(o, vadd(vmul(du, s0), vmul(dv, t1)));
            glNormal3f(n.x, n.y, n.z);
            glTexCoord2f(us * s0, vs * t0); glVertex3f(a.x, a.y, a.z);
            glTexCoord2f(us * s1, vs * t0); glVertex3f(b.x, b.y, b.z);
            glTexCoord2f(us * s1, vs * t1); glVertex3f(c.x, c.y, c.z);
            glTexCoord2f(us * s0, vs * t1); glVertex3f(d.x, d.y, d.z);
        }
    }
    glEnd();
}

static void flatQuad(V3 a, V3 b, V3 c, V3 d, V3 n) {
    glBegin(GL_QUADS);
    glNormal3f(n.x, n.y, n.z);
    glVertex3f(a.x, a.y, a.z);
    glVertex3f(b.x, b.y, b.z);
    glVertex3f(c.x, c.y, c.z);
    glVertex3f(d.x, d.y, d.z);
    glEnd();
}

static void flatBox(V3 c, V3 s) {
    float x0 = c.x - s.x * 0.5f, x1 = c.x + s.x * 0.5f;
    float y0 = c.y - s.y * 0.5f, y1 = c.y + s.y * 0.5f;
    float z0 = c.z - s.z * 0.5f, z1 = c.z + s.z * 0.5f;
    flatQuad(V3(x0, y1, z1), V3(x1, y1, z1), V3(x1, y1, z0), V3(x0, y1, z0), V3(0, 1, 0));
    flatQuad(V3(x0, y0, z0), V3(x1, y0, z0), V3(x1, y0, z1), V3(x0, y0, z1), V3(0, -1, 0));
    flatQuad(V3(x0, y0, z1), V3(x1, y0, z1), V3(x1, y1, z1), V3(x0, y1, z1), V3(0, 0, 1));
    flatQuad(V3(x1, y0, z0), V3(x0, y0, z0), V3(x0, y1, z0), V3(x1, y1, z0), V3(0, 0, -1));
    flatQuad(V3(x1, y0, z1), V3(x1, y0, z0), V3(x1, y1, z0), V3(x1, y1, z1), V3(1, 0, 0));
    flatQuad(V3(x0, y0, z0), V3(x0, y0, z1), V3(x0, y1, z1), V3(x0, y1, z0), V3(-1, 0, 0));
}

static void unlitBox(V3 c, V3 s, float r, float g, float b) {
    glDisable(GL_LIGHTING);
    glDisable(GL_TEXTURE_2D);
    glColor3f(r, g, b);
    flatBox(c, s);
    glEnable(GL_LIGHTING);
}

// soft round contact shadow (alpha blended disc)
static void shadowDisc(float x, float y, float z, float rx, float rz, float alpha) {
    glDisable(GL_LIGHTING);
    glDisable(GL_TEXTURE_2D);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    glDepthMask(GL_FALSE);
    glColor4f(0.0f, 0.0f, 0.0f, alpha);
    glBegin(GL_TRIANGLE_FAN);
    glVertex3f(x, y, z);
    for (int i = 0; i <= 28; i++) {
        float a = 2.0f * PI_F * (float)i / 28.0f;
        float f = 0.75f + 0.25f * cosf(a * 2.0f);   // slightly irregular edge
        glVertex3f(x + cosf(a) * rx * f, y, z + sinf(a) * rz * f);
    }
    glEnd();
    glDepthMask(GL_TRUE);
    glDisable(GL_BLEND);
    glEnable(GL_LIGHTING);
}

// ------------------------------------------------------------------ scene data
enum { EX_CLOCK = 0, EX_LAMP, EX_CAMERA, EX_PHONE, EX_KETTLE, EX_PC };

struct ExhibitDef { int kind; float x, z; };
static const ExhibitDef gExhibits[6] = {
    { EX_CLOCK,  -3.4f, -2.0f },
    { EX_LAMP,    3.4f, -2.0f },
    { EX_CAMERA, -3.4f, -6.2f },
    { EX_PHONE,   3.4f, -6.2f },
    { EX_KETTLE, -3.4f, -9.9f },
    { EX_PC,      3.4f, -9.9f }
};

// Short wall-label style copy for the six pedestal exhibits.  The strings are
// UTF-8 in this file (/utf-8 is set in the project and build script).
struct ExhibitInfo {
    const wchar_t* name;
    const wchar_t* english;
    const wchar_t* era;
    const wchar_t* desc;
};

static const ExhibitInfo gExhibitInfo[6] = {
    { L"기계식 좌종", L"MECHANICAL CLOCK", L"1970년대 · 거실",
      L"황동 톱니바퀴가 나무 몸체 안에서 째깍째깍 돌아가고, 정각마다 종이 울립니다. 한때 거실의 중심이던 이 시계는 가족의 아침과 밤을 같은 박자로 새겨 두었습니다." },
    { L"따뜻한 스탠드", L"DESK LAMP", L"1980년대 · 책상",
      L"베이지색 갓이 부드러운 노란 빛을 걸러 냅니다. 수많은 밤, 이 조명은 책장과 바느질감, 그리고 문을 기다리던 사람의 손끝을 비추었습니다." },
    { L"필름 카메라", L"FILM CAMERA", L"1980년대 · 여행",
      L"은색 몸체에 수동으로 필름을 감습니다. 셔터를 누를 때마다 초점을 진지하게 맞춰야 했죠. 그때는 한 장의 사진이 기다릴 가치가 있었습니다." },
    { L"버튼 휴대폰", L"KEYPAD PHONE", L"2000년대 · 주머니",
      L"작은 화면과 3×3 키패드. 문자를 한 글자씩 눌러 써야 했고, 받은편지함이 가득 차도 좀처럼 지우지 못했습니다." },
    { L"에나멜 주전자", L"ENAMEL KETTLE", L"1970년대 · 부엌",
      L"몸체 군데군데 작은 흠집이 나 있고, 주둥이로 수증기가 피어오릅니다. 아침의 첫 끓인 물은 늘 가족의 컵에 먼저 따라졌습니다." },
    { L"데스크톱 컴퓨터", L"DESKTOP COMPUTER", L"1990년대 · 서재",
      L"미색 본체가 낮게 웅웅거립니다. 전화선으로 인터넷에 접속하던 밤, 컴퓨터 한 대가 작은 서재로 세상을 끌어들였습니다." }
};

static const float DIORAMA_Z = -10.35f;
static const float CHAIR_Z   = -9.55f;

// --------------------------------------------------------------------- lights
static bool gLighting = true;

static void setupLights() {
    float focus = clampf(gFocusBlend, 0.0f, 1.0f);
    float ambV = 0.150f - 0.075f * focus;
    float amb[4] = { ambV, ambV * 1.04f, ambV * 1.26f, 1.0f };
    glLightModelfv(GL_LIGHT_MODEL_AMBIENT, amb);

    // fill light from the front/top - pulled back in focus mode so the
    // selected exhibit's own spot becomes the dominant source
    float fillScale = 1.0f - 0.68f * focus;
    float fillPos[4] = { 2.5f, 9.0f, 7.0f, 1.0f };
    float fillDif[4] = { 0.78f * fillScale, 0.79f * fillScale, 0.88f * fillScale, 1.0f };
    float fillSpec[4] = { 0.10f * fillScale, 0.10f * fillScale, 0.12f * fillScale, 1.0f };
    glEnable(GL_LIGHT0);
    glLightfv(GL_LIGHT0, GL_POSITION, fillPos);
    glLightfv(GL_LIGHT0, GL_DIFFUSE, fillDif);
    glLightfv(GL_LIGHT0, GL_SPECULAR, fillSpec);
    float noAmb[4] = { 0.0f, 0.0f, 0.0f, 1.0f };
    glLightfv(GL_LIGHT0, GL_AMBIENT, noAmb);

    // spot lights, one per exhibit + one for the diorama = 7
    for (int i = 0; i < 7; i++) {
        GLenum id = (GLenum)(GL_LIGHT1 + i);
        if (!gLighting) { glDisable(id); continue; }

        bool selected = (i < 6 && i == gSelected);
        float gain = 1.0f;
        if (gSelected >= 0)
            gain = selected ? 1.0f : (1.0f - 0.86f * focus);

        float px, pz;
        if (i < 6) { px = gExhibits[i].x; pz = gExhibits[i].z; }
        else       { px = 0.0f;            pz = DIORAMA_Z; }

        // the selected spot comes in from the front-right instead of straight
        // down, so the object catches a bright edge and the pedestal top keeps
        // a gradient instead of turning into a flat white slab
        float lx = px, ly = 5.05f, lz = pz;
        if (selected) { lx += 0.85f * focus; lz += 1.15f * focus; }
        float pos[4] = { lx, ly, lz, 1.0f };
        float difGain = selected ? 1.30f : gain;
        float dif[4] = { 1.00f * difGain, 0.93f * difGain, 0.82f * difGain, 1.0f };
        float specBase = selected ? (0.55f + 0.30f * focus) : 0.55f * gain;
        float spec[4] = { specBase, specBase * 0.95f, specBase * 0.86f, 1.0f };

        float dir[3] = { 0.0f, -1.0f, 0.0f };
        if (selected) {
            float tx = px, ty = PED_TOP + 0.22f, tz = pz;
            float dx = tx - lx, dy = ty - ly, dz = tz - lz;
            float len = sqrtf(dx * dx + dy * dy + dz * dz);
            if (len > 0.0001f) { dir[0] = dx / len; dir[1] = dy / len; dir[2] = dz / len; }
        }

        // the focused lamp gets a tighter cone and a hotter hot-spot
        float cutoff   = selected ? (27.0f - 8.0f * focus) : 27.0f;
        float exponent = selected ? (12.0f + 14.0f * focus) : 12.0f;
        float att[3] = { 1.0f,
                         0.055f - (selected ? 0.030f * focus : 0.0f),
                         0.006f - (selected ? 0.0035f * focus : 0.0f) };

        glEnable(id);
        glLightfv(id, GL_POSITION, pos);
        glLightfv(id, GL_DIFFUSE, dif);
        glLightfv(id, GL_SPECULAR, spec);
        glLightfv(id, GL_AMBIENT, noAmb);
        glLightfv(id, GL_SPOT_DIRECTION, dir);
        glLightf(id, GL_SPOT_CUTOFF, cutoff);
        glLightf(id, GL_SPOT_EXPONENT, exponent);
        glLightf(id, GL_CONSTANT_ATTENUATION, att[0]);
        glLightf(id, GL_LINEAR_ATTENUATION, att[1]);
        glLightf(id, GL_QUADRATIC_ATTENUATION, att[2]);
    }
}

// --------------------------------------------------------------------- camera
struct ViewDef { V3 pos; V3 target; float fov; };
static ViewDef gViews[6] = {
    { V3(-0.90f, 1.70f,  7.20f), V3( 0.30f, 1.15f,  -9.50f), 56.0f },  // 1 entrance wide
    { V3(-5.30f, 1.70f,  3.40f), V3( 1.60f, 1.05f,  -7.50f), 52.0f },  // 2 along the aisle
    { V3(-2.75f, 1.28f, -1.10f), V3(-3.40f, 1.15f,  -2.00f), 40.0f },  // 3 clock close up
    { V3( 0.30f, 1.70f, -7.10f), V3( 0.00f, 0.78f, -10.10f), 52.0f },  // 4 study corner (desk + chair)
    { V3(-2.55f, 1.30f, -4.60f), V3(-3.40f, 1.15f,  -6.20f), 40.0f },  // 5 camera close up (rotation)
    { V3(-0.70f, 1.32f,  3.60f), V3( 0.30f, 1.45f,  -9.20f), 58.0f }   // 6 low wide (hall overview)
};

static V3    gCamPos(0.0f, 1.78f, 9.6f);
static float gYaw   = 0.0f;                       // 0 = looking to -Z
static float gPitch = 0.0f;
static float gFov   = 52.0f;
static float gSpinAngle = 0.0f;
static bool  gSpin = true;

// ------------------------------------------------------- selection / focus
struct CamState {
    V3    pos;
    float yaw, pitch, fov;
};

static CamState gSavedCam;          // view to return to when focus is closed
static CamState gCamFrom, gCamTo;
static bool     gCamAnim  = false;
static float    gCamT     = 0.0f;
static float    gCamDur   = 0.85f;

static V3 camForward() {
    float cp = cosf(gPitch), sp = sinf(gPitch);
    return V3(sinf(gYaw) * cp, sp, -cosf(gYaw) * cp);
}

static void setView(int i) {
    if (i < 0 || i > 5) return;
    gCamPos = gViews[i].pos;
    V3 d = vnorm(vsub(gViews[i].target, gViews[i].pos));
    gPitch = asinf(clampf(d.y, -1.0f, 1.0f));
    gYaw = atan2f(d.x, -d.z);
    gFov = gViews[i].fov;
}

static CamState currentCamState() {
    CamState s;
    s.pos = gCamPos;
    s.yaw = gYaw;
    s.pitch = gPitch;
    s.fov = gFov;
    return s;
}

static void startCamAnimTo(const CamState& to, float dur) {
    gCamFrom = currentCamState();
    gCamTo = to;
    // yaw is stored in radians: take the short arc, not a whole number of turns
    float dy = gCamTo.yaw - gCamFrom.yaw;
    while (dy >  PI_F) dy -= 2.0f * PI_F;
    while (dy < -PI_F) dy += 2.0f * PI_F;
    gCamTo.yaw = gCamFrom.yaw + dy;
    gCamT = 0.0f;
    gCamDur = (dur > 0.05f) ? dur : 0.05f;
    gCamAnim = true;
}

static void cancelCamAnim() {
    gCamAnim = false;
}

// A three-quarter view from the aisle, close enough to read the object's
// surface but still showing the pedestal and its pool of light.
static void focusCamFor(int idx, CamState& out) {
    float x = gExhibits[idx].x;
    float z = gExhibits[idx].z;
    float side = (x < 0.0f) ? 1.0f : -1.0f;
    V3 dir = vnorm(V3(side * 0.55f, 0.0f, 1.0f));
    V3 target(x, PED_TOP + 0.23f, z);
    V3 pos = vadd(target, vmul(dir, 2.05f));
    pos.x = clampf(pos.x, -ROOM_X + 0.6f, ROOM_X - 0.6f);
    pos.z = clampf(pos.z, -ROOM_Z + 0.6f, ROOM_Z - 0.6f);
    pos.y = 1.46f;

    V3 d = vnorm(vsub(target, pos));
    out.pos = pos;
    out.pitch = asinf(clampf(d.y, -1.0f, 1.0f));
    out.yaw = atan2f(d.x, -d.z);
    out.fov = 35.0f;
}

static void buildInfoTexture(int idx);   // GDI -> GL texture, defined below

static void selectExhibit(int idx) {
    if (idx < 0 || idx >= 6) return;
    if (gSelected < 0 && !gCamAnim) gSavedCam = currentCamState();
    gSelected = idx;
    gHover = idx;
    gLighting = true;          // focus mode always shows the exhibit lit
    buildInfoTexture(idx);

    CamState to;
    focusCamFor(idx, to);
    startCamAnimTo(to, 0.85f);
}

static void deselectExhibit() {
    if (gSelected < 0) return;
    gSelected = -1;
    startCamAnimTo(gSavedCam, 0.75f);
}

// leave focus without moving the camera (used by the 1-6 preset keys)
static void abandonSelection() {
    gSelected = -1;
    gHover = -1;
    cancelCamAnim();
}

static void makePerspective(float* m, float fovyDeg, float aspect, float znear, float zfar) {
    float f = 1.0f / tanf(deg2rad(fovyDeg) * 0.5f);
    for (int i = 0; i < 16; i++) m[i] = 0.0f;
    m[0]  = f / aspect;
    m[5]  = f;
    m[10] = (zfar + znear) / (znear - zfar);
    m[11] = -1.0f;
    m[14] = (2.0f * zfar * znear) / (znear - zfar);
}

static void makeLookAt(float* m, V3 eye, V3 center, V3 up) {
    V3 f = vnorm(vsub(center, eye));
    V3 s = vnorm(vcross(f, up));
    V3 u = vcross(s, f);
    m[0] = s.x;  m[1] = u.x;  m[2] = -f.x;  m[3] = 0.0f;
    m[4] = s.y;  m[5] = u.y;  m[6] = -f.y;  m[7] = 0.0f;
    m[8] = s.z;  m[9] = u.z;  m[10] = -f.z; m[11] = 0.0f;
    m[12] = -vdot(s, eye);
    m[13] = -vdot(u, eye);
    m[14] = vdot(f, eye);
    m[15] = 1.0f;
}

// ------------------------------------------------------------- UI textures
// The info card and the hint strip are painted with GDI into a 32-bit DIB and
// uploaded once as textures, so Chinese text renders without an extra library.
struct UITexture { GLuint id; int w, h; };
static UITexture gInfoTex = { 0, 0, 0 };
static UITexture gHintTex = { 0, 0, 0 };

static const int UI_CARD_W = 620;
static const int UI_CARD_H = 252;
static const int UI_HINT_W = 700;
static const int UI_HINT_H = 38;

struct UiCanvas {
    HDC            dc;
    HBITMAP        bmp;
    HGDIOBJ        oldBmp;
    unsigned int*  px;
    int            w, h;
};

static HFONT makeUIFont(int px, int weight) {
    return CreateFontW(-px, 0, 0, 0, weight, FALSE, FALSE, FALSE,
                       DEFAULT_CHARSET, OUT_TT_PRECIS, CLIP_DEFAULT_PRECIS,
                       ANTIALIASED_QUALITY, DEFAULT_PITCH | FF_DONTCARE,
                       L"Malgun Gothic");
}

static void uiText(HDC dc, int x, int y, int px, int weight, COLORREF col, const wchar_t* s) {
    HFONT f = makeUIFont(px, weight);
    HGDIOBJ old = SelectObject(dc, f);
    SetTextColor(dc, col);
    SetBkMode(dc, TRANSPARENT);
    SetTextAlign(dc, TA_LEFT | TA_TOP);
    TextOutW(dc, x, y, s, (int)wcslen(s));
    SelectObject(dc, old);
    DeleteObject(f);
}

static void uiTextRight(HDC dc, int right, int y, int px, int weight, COLORREF col, const wchar_t* s) {
    HFONT f = makeUIFont(px, weight);
    HGDIOBJ old = SelectObject(dc, f);
    SIZE sz;
    GetTextExtentPoint32W(dc, s, (int)wcslen(s), &sz);
    SetTextColor(dc, col);
    SetBkMode(dc, TRANSPARENT);
    SetTextAlign(dc, TA_LEFT | TA_TOP);
    TextOutW(dc, right - sz.cx, y, s, (int)wcslen(s));
    SelectObject(dc, old);
    DeleteObject(f);
}

static void uiTextWrap(HDC dc, int x, int y, int w, int h, int px, int weight,
                       COLORREF col, const wchar_t* s) {
    HFONT f = makeUIFont(px, weight);
    HGDIOBJ old = SelectObject(dc, f);
    SetTextColor(dc, col);
    SetBkMode(dc, TRANSPARENT);
    RECT r;
    r.left = x; r.top = y; r.right = x + w; r.bottom = y + h;
    DrawTextW(dc, s, -1, &r, DT_LEFT | DT_TOP | DT_WORDBREAK | DT_NOPREFIX);
    SelectObject(dc, old);
    DeleteObject(f);
}

static void uiFill(UiCanvas& c, int x, int y, int w, int h, COLORREF col) {
    HBRUSH b = CreateSolidBrush(col);
    RECT r;
    r.left = x; r.top = y; r.right = x + w; r.bottom = y + h;
    FillRect(c.dc, &r, b);
    DeleteObject(b);
}

static bool uiCanvasBegin(UiCanvas& c, int w, int h) {
    c.w = w; c.h = h; c.px = NULL;
    HDC screen = GetDC(gHwnd ? gHwnd : NULL);
    c.dc = CreateCompatibleDC(screen);
    ReleaseDC(gHwnd ? gHwnd : NULL, screen);
    if (!c.dc) return false;

    BITMAPINFO bi;
    ZeroMemory(&bi, sizeof(bi));
    bi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
    bi.bmiHeader.biWidth = w;
    bi.bmiHeader.biHeight = h;          // bottom-up, matches GL texture rows
    bi.bmiHeader.biPlanes = 1;
    bi.bmiHeader.biBitCount = 32;
    bi.bmiHeader.biCompression = BI_RGB;

    void* bits = NULL;
    c.bmp = CreateDIBSection(c.dc, &bi, DIB_RGB_COLORS, &bits, NULL, 0);
    if (!c.bmp || !bits) {
        if (c.bmp) DeleteObject(c.bmp);
        DeleteDC(c.dc);
        return false;
    }
    c.px = (unsigned int*)bits;
    c.oldBmp = SelectObject(c.dc, c.bmp);
    SetBkMode(c.dc, TRANSPARENT);
    return true;
}

static void uiCanvasEnd(UiCanvas& c) {
    if (c.oldBmp) SelectObject(c.dc, c.oldBmp);
    if (c.bmp) DeleteObject(c.bmp);
    if (c.dc) DeleteDC(c.dc);
    c.bmp = NULL;
    c.dc = NULL;
    c.px = NULL;
}

static void uiUpload(UiCanvas& c, UITexture& t) {
    if (t.id) {
        glDeleteTextures(1, &t.id);
        t.id = 0;
    }
    if (!c.px) return;

    std::vector<unsigned char> rgb((size_t)c.w * (size_t)c.h * 3);
    for (int i = 0; i < c.w * c.h; i++) {
        unsigned int v = c.px[i];
        rgb[(size_t)i * 3 + 0] = (unsigned char)((v >> 16) & 0xFFu);  // R
        rgb[(size_t)i * 3 + 1] = (unsigned char)((v >> 8) & 0xFFu);   // G
        rgb[(size_t)i * 3 + 2] = (unsigned char)(v & 0xFFu);          // B
    }

    glGenTextures(1, &t.id);
    glBindTexture(GL_TEXTURE_2D, t.id);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, c.w, c.h, 0, GL_RGB, GL_UNSIGNED_BYTE, &rgb[0]);
    t.w = c.w;
    t.h = c.h;
}

static void buildInfoTexture(int idx) {
    if (idx < 0 || idx >= 6) return;
    const ExhibitInfo& in = gExhibitInfo[idx];

    UiCanvas c;
    if (!uiCanvasBegin(c, UI_CARD_W, UI_CARD_H)) return;

    uiFill(c, 0, 0, UI_CARD_W, UI_CARD_H, RGB(16, 18, 24));
    for (int i = 0; i < 14; i++) {         // very soft vertical gradient
        int y = i * (UI_CARD_H / 14);
        int h = UI_CARD_H / 14 + 1;
        uiFill(c, 0, y, UI_CARD_W, h, RGB(16 + i / 2, 18 + i / 2, 24 + i / 2));
    }
    uiFill(c, 0, 0, 4, UI_CARD_H, RGB(211, 176, 103));
    uiFill(c, 28, 110, UI_CARD_W - 56, 1, RGB(53, 56, 66));

    wchar_t no[64];
    swprintf(no, 64, L"전시품 %02d / 06", idx + 1);
    uiText(c.dc, 28, 20, 12, FW_SEMIBOLD, RGB(211, 176, 103), no);

    uiText(c.dc, 28, 40, 31, FW_SEMIBOLD, RGB(243, 239, 231), in.name);
    uiText(c.dc, 28, 83, 13, FW_NORMAL, RGB(154, 161, 174), in.english);
    uiTextRight(c.dc, UI_CARD_W - 28, 85, 12, FW_NORMAL, RGB(124, 131, 145), in.era);

    uiTextWrap(c.dc, 28, 124, UI_CARD_W - 56, 82, 17, FW_NORMAL,
               RGB(203, 206, 214), in.desc);

    uiText(c.dc, 28, 220, 12, FW_NORMAL, RGB(124, 131, 145),
           L"빈 곳 또는 같은 전시품을 클릭하면 포커스가 해제됩니다");

    uiUpload(c, gInfoTex);
    uiCanvasEnd(c);
}

static void buildHintTexture() {
    UiCanvas c;
    if (!uiCanvasBegin(c, UI_HINT_W, UI_HINT_H)) return;

    uiFill(c, 0, 0, UI_HINT_W, UI_HINT_H, RGB(14, 16, 21));
    uiFill(c, 0, 0, 3, UI_HINT_H, RGB(178, 148, 86));
    uiText(c.dc, 18, 9, 13, FW_NORMAL, RGB(186, 191, 202),
           L"마우스로 둘러보기   ·   클릭해 선택   ·   M 자유 커서   ·   WASD 이동   ·   F12 스크린샷");

    uiUpload(c, gHintTex);
    uiCanvasEnd(c);
}

// ------------------------------------------------------------- UI drawing
static float uiScale() {
    float s = (float)gH / 900.0f;
    return clampf(s, 0.62f, 1.35f);
}

static void infoCardRect(float& x, float& y, float& w, float& h) {
    float s = uiScale();
    x = 32.0f * s;
    y = 30.0f * s;
    w = (float)UI_CARD_W * s;
    h = (float)UI_CARD_H * s;
}

static bool pointInInfoCard(int px, int py) {
    if (gSelected < 0) return false;
    float x, y, w, h;
    infoCardRect(x, y, w, h);
    return (px >= x && px <= x + w && py >= y && py <= y + h);
}

static void drawUiTexture(const UITexture& t, float x, float y, float w, float h, float alpha) {
    if (!t.id || alpha <= 0.002f) return;
    glBindTexture(GL_TEXTURE_2D, t.id);
    glColor4f(1.0f, 1.0f, 1.0f, alpha);
    glBegin(GL_QUADS);
    glTexCoord2f(0.0f, 0.0f); glVertex2f(x,     y + h);
    glTexCoord2f(1.0f, 0.0f); glVertex2f(x + w, y + h);
    glTexCoord2f(1.0f, 1.0f); glVertex2f(x + w, y);
    glTexCoord2f(0.0f, 1.0f); glVertex2f(x,     y);
    glEnd();
}

static void drawCrosshair() {
    if (!gMouseLook) return;
    float cx = (float)gW * 0.5f;
    float cy = (float)gH * 0.5f;
    bool hot = (gHover >= 0);

    glDisable(GL_TEXTURE_2D);
    if (hot) glColor4f(1.00f, 0.84f, 0.46f, 0.95f);
    else     glColor4f(0.93f, 0.95f, 1.00f, 0.80f);

    // a single dot instead of a four-tick crosshair
    glPointSize(6.0f);
    glBegin(GL_POINTS);
    glVertex2f(cx, cy);
    glEnd();
    glPointSize(1.0f);
    glEnable(GL_TEXTURE_2D);
}

static void drawOverlay() {
    float s = uiScale();

    glMatrixMode(GL_PROJECTION);
    glPushMatrix();
    glLoadIdentity();
    glOrtho(0.0, (double)gW, (double)gH, 0.0, -1.0, 1.0);
    glMatrixMode(GL_MODELVIEW);
    glPushMatrix();
    glLoadIdentity();

    glDisable(GL_DEPTH_TEST);
    glDisable(GL_LIGHTING);
    glDisable(GL_FOG);
    glDisable(GL_CULL_FACE);
    glEnable(GL_TEXTURE_2D);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);

    drawUiTexture(gHintTex, 24.0f * s, (float)gH - (24.0f + UI_HINT_H) * s,
                  (float)UI_HINT_W * s, (float)UI_HINT_H * s, 0.58f);

    if (gInfoTex.id && gInfoAlpha > 0.01f) {
        float x, y, w, h;
        infoCardRect(x, y, w, h);
        drawUiTexture(gInfoTex, x, y, w, h, 0.97f * gInfoAlpha);
    }

    drawCrosshair();

    glColor4f(1.0f, 1.0f, 1.0f, 1.0f);
    glDisable(GL_BLEND);
    glDisable(GL_TEXTURE_2D);
    glEnable(GL_DEPTH_TEST);
    glEnable(GL_LIGHTING);
    glEnable(GL_FOG);

    glMatrixMode(GL_PROJECTION);
    glPopMatrix();
    glMatrixMode(GL_MODELVIEW);
    glPopMatrix();
}

// ------------------------------------------------------------------ scene draw
static void drawRoom() {
    glEnable(GL_TEXTURE_2D);
    glColor3f(1.0f, 1.0f, 1.0f);

    glBindTexture(GL_TEXTURE_2D, gTexFloor);
    texQuadGrid(V3(-ROOM_X, 0.0f, ROOM_Z), V3(ROOM_X * 2.0f, 0, 0), V3(0, 0, -ROOM_Z * 2.0f),
                V3(0, 1, 0), 7.0f, 11.0f, 14, 22);

    glBindTexture(GL_TEXTURE_2D, gTexWall);
    // back wall (+Z normal)
    texQuadGrid(V3(-ROOM_X, 0.0f, -ROOM_Z), V3(ROOM_X * 2.0f, 0, 0), V3(0, ROOM_H, 0),
                V3(0, 0, 1), 7.0f, 2.6f, 14, 6);
    // left wall (+X normal)
    texQuadGrid(V3(-ROOM_X, 0.0f, ROOM_Z), V3(0, 0, -ROOM_Z * 2.0f), V3(0, ROOM_H, 0),
                V3(1, 0, 0), 11.0f, 2.6f, 22, 6);
    // right wall (-X normal)
    texQuadGrid(V3(ROOM_X, 0.0f, -ROOM_Z), V3(0, 0, ROOM_Z * 2.0f), V3(0, ROOM_H, 0),
                V3(-1, 0, 0), 11.0f, 2.6f, 22, 6);
    // front wall (-Z normal)
    texQuadGrid(V3(ROOM_X, 0.0f, ROOM_Z), V3(-ROOM_X * 2.0f, 0, 0), V3(0, ROOM_H, 0),
                V3(0, 0, -1), 7.0f, 2.6f, 14, 6);
    glDisable(GL_TEXTURE_2D);

    // ceiling: nothing shines up there, so draw it unlit (a lit quad is just black)
    glDisable(GL_LIGHTING);
    glColor3f(0.150f, 0.150f, 0.165f);
    flatQuad(V3(-ROOM_X, ROOM_H, ROOM_Z), V3(-ROOM_X, ROOM_H, -ROOM_Z),
             V3(ROOM_X, ROOM_H, -ROOM_Z), V3(ROOM_X, ROOM_H, ROOM_Z), V3(0, -1, 0));
    glEnable(GL_LIGHTING);

    // dark stone baseboard along each wall
    glColor3f(0.155f, 0.145f, 0.135f);
    flatBox(V3(0.0f, 0.065f, -ROOM_Z + 0.03f), V3(ROOM_X * 2.0f - 0.06f, 0.13f, 0.06f));
    flatBox(V3(-ROOM_X + 0.03f, 0.065f, 0.0f), V3(0.06f, 0.13f, ROOM_Z * 2.0f - 0.06f));
    flatBox(V3(ROOM_X - 0.03f, 0.065f, 0.0f), V3(0.06f, 0.13f, ROOM_Z * 2.0f - 0.06f));

    // cove lighting strips near the ceiling (emissive)
    unlitBox(V3(-ROOM_X + 0.09f, ROOM_H - 0.18f, 0.0f), V3(0.05f, 0.055f, ROOM_Z * 2.0f - 0.2f), 1.0f, 0.94f, 0.83f);
    unlitBox(V3(ROOM_X - 0.09f, ROOM_H - 0.18f, 0.0f), V3(0.05f, 0.055f, ROOM_Z * 2.0f - 0.2f), 1.0f, 0.94f, 0.83f);
    unlitBox(V3(0.0f, ROOM_H - 0.18f, -ROOM_Z + 0.09f), V3(ROOM_X * 2.0f - 0.2f, 0.055f, 0.05f), 1.0f, 0.94f, 0.83f);
}

static void drawWallDecor() {
    // framed art panels on the side walls and the back wall
    drawObj(OBJ_PANEL_ART, -ROOM_X + 0.055f, 2.45f, -4.2f,  90.0f);
    drawObj(OBJ_FRAME_WOOD, -ROOM_X + 0.075f, 2.45f, -4.2f,  90.0f);
    drawObj(OBJ_PANEL_ART, -ROOM_X + 0.055f, 2.45f, -8.4f,  90.0f);
    drawObj(OBJ_FRAME_WOOD, -ROOM_X + 0.075f, 2.45f, -8.4f,  90.0f);
    drawObj(OBJ_PANEL_ART,  ROOM_X - 0.055f, 2.45f, -4.2f, -90.0f);
    drawObj(OBJ_FRAME_WOOD,  ROOM_X - 0.075f, 2.45f, -4.2f, -90.0f);
    drawObj(OBJ_PANEL_ART,  ROOM_X - 0.055f, 2.45f, -8.4f, -90.0f);
    drawObj(OBJ_FRAME_WOOD,  ROOM_X - 0.075f, 2.45f, -8.4f, -90.0f);
    drawObj(OBJ_PANEL_ART, -4.3f, 2.55f, -ROOM_Z + 0.055f, 0.0f);
    drawObj(OBJ_FRAME_WOOD, -4.3f, 2.55f, -ROOM_Z + 0.075f, 0.0f);
    drawObj(OBJ_PANEL_ART,  4.3f, 2.55f, -ROOM_Z + 0.055f, 0.0f);
    drawObj(OBJ_FRAME_WOOD,  4.3f, 2.55f, -ROOM_Z + 0.075f, 0.0f);
}

// ---------------------------------------------------------------- wall art
// The frames used to read as black rectangles because the panel material is
// almost black and the walls only receive ambient/fill light.  These small
// unlit compositions sit just in front of the panel, behind the wooden frame,
// so the walls read as a curated gallery instead of empty black holes.
static float gArtZ = 0.0f;   // tiny per-layer offset: avoids coplanar z-fighting

static void artRect(float x0, float y0, float x1, float y1, float r, float g, float b) {
    float k = 1.0f - 0.55f * gFocusBlend;
    float z = gArtZ;
    gArtZ += 0.0012f;
    glColor3f(r * k, g * k, b * k);
    glBegin(GL_QUADS);
    glVertex3f(x0, y0, z);
    glVertex3f(x1, y0, z);
    glVertex3f(x1, y1, z);
    glVertex3f(x0, y1, z);
    glEnd();
}

static void artCircle(float cx, float cy, float rad, float r, float g, float b) {
    float k = 1.0f - 0.55f * gFocusBlend;
    float z = gArtZ + 0.0006f;
    gArtZ += 0.0012f;
    glColor3f(r * k, g * k, b * k);
    glBegin(GL_TRIANGLE_FAN);
    glVertex3f(cx, cy, z);
    for (int i = 0; i <= 32; i++) {
        float a = 2.0f * PI_F * (float)i / 32.0f;
        glVertex3f(cx + cosf(a) * rad, cy + sinf(a) * rad, z);
    }
    glEnd();
}

static void drawArtPanel(float x, float y, float z, float rotY, int variant) {
    glDisable(GL_TEXTURE_2D);
    glDisable(GL_LIGHTING);
    glPushMatrix();
    glTranslatef(x, y, z);
    glRotatef(rotY, 0.0f, 1.0f, 0.0f);
    gArtZ = 0.0f;

    // warm paper mount around a slightly smaller print
    artRect(-0.72f, -0.46f, 0.72f, 0.46f, 0.44f, 0.40f, 0.33f);
    glPushMatrix();
    glScalef(0.86f, 0.86f, 1.0f);

    switch (variant % 6) {
        case 0: // low sun over a dark horizon
            artRect(-0.72f, 0.10f, 0.72f, 0.46f, 0.22f, 0.25f, 0.30f);
            artRect(-0.72f, -0.46f, 0.72f, 0.10f, 0.35f, 0.17f, 0.12f);
            artRect(-0.72f, -0.08f, 0.72f, 0.02f, 0.55f, 0.35f, 0.20f);
            artCircle(0.22f, 0.04f, 0.16f, 0.82f, 0.62f, 0.32f);
            break;
        case 1: // window / grid
            artRect(-0.72f, -0.46f, 0.72f, 0.46f, 0.16f, 0.20f, 0.25f);
            for (int i = 0; i < 3; i++) {
                float cx = -0.42f + (float)i * 0.38f;
                artRect(cx, -0.34f, cx + 0.15f, 0.34f, 0.47f, 0.42f, 0.32f);
            }
            artRect(-0.62f, -0.03f, 0.62f, 0.02f, 0.55f, 0.46f, 0.32f);
            break;
        case 2: // arch
            artRect(-0.72f, -0.46f, 0.72f, 0.46f, 0.48f, 0.42f, 0.33f);
            artRect(-0.56f, -0.38f, 0.10f, 0.10f, 0.33f, 0.15f, 0.11f);
            artCircle(-0.23f, 0.10f, 0.26f, 0.33f, 0.15f, 0.11f);
            artRect(-0.08f, -0.38f, 0.58f, -0.30f, 0.20f, 0.18f, 0.15f);
            break;
        case 3: // horizontal landscape bands
            artRect(-0.72f, -0.46f, 0.72f, 0.46f, 0.46f, 0.42f, 0.36f);
            artRect(-0.72f, 0.14f, 0.72f, 0.46f, 0.26f, 0.29f, 0.31f);
            artRect(-0.72f, -0.02f, 0.72f, 0.14f, 0.54f, 0.40f, 0.24f);
            artRect(-0.72f, -0.46f, 0.72f, -0.02f, 0.21f, 0.17f, 0.13f);
            break;
        case 4: // memory grid
            artRect(-0.72f, -0.46f, 0.72f, 0.46f, 0.42f, 0.39f, 0.34f);
            for (int gy = 0; gy < 2; gy++) {
                for (int gx = 0; gx < 3; gx++) {
                    float x0 = -0.56f + (float)gx * 0.38f;
                    float y0 = -0.30f + (float)gy * 0.38f;
                    float br = 0.18f + 0.04f * (float)((gx + gy * 2) % 3);
                    artRect(x0, y0, x0 + 0.26f, y0 + 0.24f, br, br * 0.95f, br * 0.82f);
                }
            }
            break;
        default: // quiet circle
            artRect(-0.72f, -0.46f, 0.72f, 0.46f, 0.17f, 0.20f, 0.22f);
            artCircle(-0.04f, 0.00f, 0.28f, 0.55f, 0.47f, 0.33f);
            artCircle(0.10f, 0.10f, 0.10f, 0.72f, 0.60f, 0.36f);
            break;
    }

    glPopMatrix();   // print scale
    glPopMatrix();   // wall placement
    glEnable(GL_LIGHTING);
    glColor3f(1.0f, 1.0f, 1.0f);
}

static void drawWallArt() {
    drawArtPanel(-ROOM_X + 0.060f, 2.45f, -4.2f,  90.0f, 0);
    drawArtPanel(-ROOM_X + 0.060f, 2.45f, -8.4f,  90.0f, 1);
    drawArtPanel( ROOM_X - 0.060f, 2.45f, -4.2f, -90.0f, 2);
    drawArtPanel( ROOM_X - 0.060f, 2.45f, -8.4f, -90.0f, 3);
    drawArtPanel(-4.3f, 2.55f, -ROOM_Z + 0.060f, 0.0f, 4);
    drawArtPanel( 4.3f, 2.55f, -ROOM_Z + 0.060f, 0.0f, 5);
}

// A low runner down the central aisle.  Unlit strips keep it reading as fabric
// instead of another glossy surface; the thin gold piping ties it to the focus
// rings and the pedestal plaques.
static void drawRunner() {
    glDisable(GL_TEXTURE_2D);
    glDisable(GL_LIGHTING);
    float k = 1.0f - 0.55f * gFocusBlend;
    glColor3f(0.10f * k, 0.075f * k, 0.070f * k);
    flatBox(V3(0.0f, 0.002f, -4.9f), V3(2.30f, 0.004f, 7.20f));
    glColor3f(0.30f * k, 0.13f * k, 0.13f * k);
    flatBox(V3(0.0f, 0.004f, -4.9f), V3(2.14f, 0.004f, 7.00f));
    glColor3f(0.37f * k, 0.17f * k, 0.16f * k);
    flatBox(V3(0.0f, 0.005f, -4.9f), V3(1.86f, 0.003f, 6.72f));
    glColor3f(0.62f * k, 0.48f * k, 0.26f * k);
    flatBox(V3(-0.99f, 0.006f, -4.9f), V3(0.018f, 0.003f, 6.74f));
    flatBox(V3( 0.99f, 0.006f, -4.9f), V3(0.018f, 0.003f, 6.74f));
    flatBox(V3(0.0f, 0.006f, -1.44f), V3(1.86f, 0.003f, 0.018f));
    flatBox(V3(0.0f, 0.006f, -8.36f), V3(1.86f, 0.003f, 0.018f));
    glEnable(GL_LIGHTING);
    glColor3f(1.0f, 1.0f, 1.0f);
}

static void drawPedestalPlaque(float x, float z, float k) {
    glDisable(GL_LIGHTING);
    glDisable(GL_TEXTURE_2D);
    glColor3f(0.58f * k, 0.45f * k, 0.24f * k);
    flatBox(V3(x, 0.840f, z + 0.284f), V3(0.36f, 0.100f, 0.009f));
    glColor3f(0.16f * k, 0.155f * k, 0.150f * k);
    flatBox(V3(x, 0.840f, z + 0.290f), V3(0.32f, 0.070f, 0.007f));
    glColor3f(0.76f * k, 0.62f * k, 0.36f * k);
    flatBox(V3(x, 0.610f, z + 0.295f), V3(0.19f, 0.006f, 0.004f));
    glEnable(GL_LIGHTING);
    glColor3f(1.0f, 1.0f, 1.0f);
}

static void drawLightFixtures() {
    // slim ceiling tracks make the seven spotlights read as one lighting rig
    glDisable(GL_LIGHTING);
    glDisable(GL_TEXTURE_2D);
    glColor3f(0.115f, 0.115f, 0.122f);
    flatBox(V3(-3.4f, ROOM_H - 0.022f, -6.0f), V3(0.035f, 0.025f, 10.6f));
    flatBox(V3( 3.4f, ROOM_H - 0.022f, -6.0f), V3(0.035f, 0.025f, 10.6f));
    flatBox(V3( 0.0f, ROOM_H - 0.022f, DIORAMA_Z), V3(0.035f, 0.025f, 0.85f));
    glEnable(GL_LIGHTING);
    glColor3f(1.0f, 1.0f, 1.0f);

    for (int i = 0; i < 6; i++) {
        drawObj(OBJ_SPOT_FIXTURE, gExhibits[i].x, ROOM_H - 0.05f, gExhibits[i].z, 0.0f);
        drawObj(OBJ_CEILING_GLOW, gExhibits[i].x, ROOM_H - 0.11f, gExhibits[i].z, 0.0f);
    }
    drawObj(OBJ_SPOT_FIXTURE, 0.0f, ROOM_H - 0.05f, DIORAMA_Z, 0.0f);
    drawObj(OBJ_CEILING_GLOW, 0.0f, ROOM_H - 0.11f, DIORAMA_Z, 0.0f);
}

// Thin additive ring on the floor.  It does not write depth, so it reads as a
// glow sitting on top of the terrazzo rather than a solid disc.
static void selectionRing(float x, float y, float z, float r0, float r1,
                          float cr, float cg, float cb, float alpha) {
    if (alpha <= 0.002f) return;
    glDisable(GL_LIGHTING);
    glDisable(GL_TEXTURE_2D);
    glDisable(GL_FOG);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    glDepthMask(GL_FALSE);
    glColor4f(cr, cg, cb, alpha);
    glBegin(GL_TRIANGLE_STRIP);
    for (int i = 0; i <= 72; i++) {
        float a = 2.0f * PI_F * (float)i / 72.0f;
        float c = cosf(a), s = sinf(a);
        glVertex3f(x + c * r0, y, z + s * r0);
        glVertex3f(x + c * r1, y, z + s * r1);
    }
    glEnd();
    glDepthMask(GL_TRUE);
    glDisable(GL_BLEND);
    glEnable(GL_FOG);
    glEnable(GL_LIGHTING);
    glColor3f(1.0f, 1.0f, 1.0f);
}

static void drawSelectionFx() {
    if (gHover >= 0 && gHover != gSelected) {
        float pulse = 0.16f + 0.03f * sinf(gTimeSec * 2.2f);
        selectionRing(gExhibits[gHover].x, 0.012f, gExhibits[gHover].z,
                      0.47f, 0.50f, 0.78f, 0.84f, 1.00f, pulse);
    }
    if (gSelected >= 0 && gFocusBlend > 0.01f) {
        float pulse = 0.46f + 0.14f * sinf(gTimeSec * 2.6f);
        float a = pulse * gFocusBlend;
        float x = gExhibits[gSelected].x;
        float z = gExhibits[gSelected].z;
        selectionRing(x, 0.012f, z, 0.49f, 0.55f, 1.00f, 0.80f, 0.42f, a);
        selectionRing(x, 0.012f, z, 0.62f, 0.635f, 1.00f, 0.86f, 0.55f, a * 0.55f);
        // a second ring right around the object, on the pedestal top
        selectionRing(x, PED_TOP + 0.008f, z, 0.265f, 0.285f,
                      1.00f, 0.86f, 0.52f, a * 0.95f);
        selectionRing(x, PED_TOP + 0.008f, z, 0.330f, 0.345f,
                      1.00f, 0.80f, 0.46f, a * 0.50f);
    }
}

static void drawExhibit(int idx, float x, float z, float spin) {
    drawObj(OBJ_PEDESTAL, x, 0.0f, z, 0.0f);
    drawPedestalPlaque(x, z, (idx == gSelected) ? 0.90f : 1.0f - 0.55f * gFocusBlend);
    gEmitBoost = (idx == gSelected) ? 0.26f * gFocusBlend : 0.0f;
    glPushMatrix();
    glTranslatef(x, PED_TOP, z);
    glRotatef(spin, 0.0f, 1.0f, 0.0f);
    switch (gExhibits[idx].kind) {
        case EX_CLOCK:
            drawObj(OBJ_CLOCK_DARK, 0, 0, 0, 0);
            drawObj(OBJ_CLOCK_FACE, 0, 0, 0, 0);
            break;
        case EX_LAMP:
            drawObj(OBJ_LAMP_DARK, 0, 0, 0, 0);
            drawObj(OBJ_LAMP_SHADE, 0, 0, 0, 0);
            break;
        case EX_CAMERA:
            drawObj(OBJ_CAMERA_BODY, 0, 0, 0, 0);
            drawObj(OBJ_CAMERA_LENS, 0, 0, 0, 0);
            drawObj(OBJ_CAMERA_TOP, 0, 0, 0, 0);
            break;
        case EX_PHONE:
            drawObj(OBJ_PHONE_BODY, 0, 0, 0, 0);
            drawObj(OBJ_PHONE_SCREEN, 0, 0, 0, 0);
            break;
        case EX_KETTLE:
            drawObj(OBJ_KETTLE_BODY, 0, 0, 0, 0);
            drawObj(OBJ_KETTLE_DARK, 0, 0, 0, 0);
            break;
        case EX_PC:
            drawObj(OBJ_PC_TOWER, 0, 0, 0, 0);
            drawObj(OBJ_PC_MONITOR, 0, 0, 0, 0);
            drawObj(OBJ_PC_SCREEN, 0, 0, 0, 0);
            drawObj(OBJ_PC_KEYBOARD, 0, 0, 0, 0);
            break;
    }
    glPopMatrix();
    gEmitBoost = 0.0f;
}

// a small "study corner": desk + chair + desk lamp, against the back wall
static void drawDiorama() {
    drawObj(OBJ_DESK_TOP, 0.0f, 0.0f, DIORAMA_Z, 0.0f);
    drawObj(OBJ_DESK_LEG, 0.0f, 0.0f, DIORAMA_Z, 0.0f);
    drawObj(OBJ_CHAIR_SEAT, 0.0f, 0.0f, CHAIR_Z, 180.0f);
    drawObj(OBJ_CHAIR_FRAME, 0.0f, 0.0f, CHAIR_Z, 180.0f);
    drawObj(OBJ_LAMP_DARK, -0.40f, 0.77f, DIORAMA_Z - 0.05f, 20.0f);
    drawObj(OBJ_LAMP_SHADE, -0.40f, 0.77f, DIORAMA_Z - 0.05f, 20.0f);
}

static void renderScene() {
    int vw = (gW > 0) ? gW : SCR_W;
    int vh = (gH > 0) ? gH : SCR_H;
    glViewport(0, 0, vw, vh);
    glClearColor(0.035f, 0.036f, 0.042f, 1.0f);
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);

    float proj[16];
    makePerspective(proj, gFov, (float)vw / (float)vh, 0.05f, 60.0f);
    glMatrixMode(GL_PROJECTION);
    glLoadMatrixf(proj);
    glMatrixMode(GL_MODELVIEW);

    float view[16];
    makeLookAt(view, gCamPos, vadd(gCamPos, camForward()), V3(0.0f, 1.0f, 0.0f));
    glLoadMatrixf(view);

    setupLights();
    drawRoom();
    drawRunner();
    drawWallDecor();
    drawWallArt();
    drawLightFixtures();

    // contact shadows on the floor
    for (int i = 0; i < 6; i++)
        shadowDisc(gExhibits[i].x, 0.006f, gExhibits[i].z, 0.52f, 0.52f, 0.34f);
    shadowDisc(0.0f, 0.006f, DIORAMA_Z, 0.78f, 0.45f, 0.30f);
    shadowDisc(0.0f, 0.006f, CHAIR_Z, 0.36f, 0.36f, 0.26f);

    // contact shadows on the pedestal tops
    for (int i = 0; i < 6; i++)
        shadowDisc(gExhibits[i].x, PED_TOP + 0.004f, gExhibits[i].z, 0.24f, 0.24f, 0.34f);

    for (int i = 0; i < 6; i++)
        drawExhibit(i, gExhibits[i].x, gExhibits[i].z, gSpinAngle);
    drawDiorama();
    drawSelectionFx();

    drawOverlay();
}

// ------------------------------------------------------------ image file output
#pragma pack(push, 1)
struct BMPFILEHEADER { unsigned short bfType; unsigned int bfSize; unsigned short r1; unsigned short r2; unsigned int bfOffBits; };
struct BMPINFOHEADER { unsigned int biSize; int biWidth; int biHeight; unsigned short biPlanes; unsigned short biBitCount; unsigned int biCompression; unsigned int biSizeImage; int biXPelsPerMeter; int biYPelsPerMeter; unsigned int biClrUsed; unsigned int biClrImportant; };
#pragma pack(pop)

static int gShotIndex = 0;

static bool fileExists(const char* path) {
    FILE* f = fopen(path, "rb");
    if (!f) return false;
    fclose(f);
    return true;
}

// Continue the photo_NN numbering instead of overwriting older screenshots.
static void initShotIndex() {
    for (int i = 1; i < 1000; i++) {
        char png[256], bmp[256];
        sprintf(png, "screenshots/photo_%02d.png", i);
        sprintf(bmp, "screenshots/photo_%02d.bmp", i);
        if (!fileExists(png) && !fileExists(bmp)) { gShotIndex = i - 1; return; }
    }
    gShotIndex = 999;
}

// read the back buffer, rows come back bottom-up, RGB order
static void grabRGB(std::vector<unsigned char>& px, int w, int h) {
    px.resize((size_t)w * (size_t)h * 3);
    glPixelStorei(GL_PACK_ALIGNMENT, 1);
    glReadBuffer(GL_BACK);
    glReadPixels(0, 0, w, h, GL_RGB, GL_UNSIGNED_BYTE, &px[0]);
}

static bool saveBMPFrom(const char* path, int w, int h, const unsigned char* rgb) {
    if (w <= 0 || h <= 0) return false;
    std::vector<unsigned char> bgr(rgb, rgb + (size_t)w * (size_t)h * 3);
    for (size_t i = 0; i + 2 < bgr.size(); i += 3) {   // RGB -> BGR for BMP
        unsigned char t = bgr[i];
        bgr[i] = bgr[i + 2];
        bgr[i + 2] = t;
    }

    int rowRaw = w * 3;
    int rowPad = (rowRaw + 3) & ~3;
    unsigned int imgSize = (unsigned int)rowPad * (unsigned int)h;

    BMPFILEHEADER fh;
    fh.bfType = 0x4D42;             // 'BM'
    fh.bfSize = 54u + imgSize;
    fh.r1 = 0; fh.r2 = 0;
    fh.bfOffBits = 54;
    BMPINFOHEADER ih;
    ih.biSize = 40;
    ih.biWidth = w;
    ih.biHeight = h;
    ih.biPlanes = 1;
    ih.biBitCount = 24;
    ih.biCompression = 0;
    ih.biSizeImage = imgSize;
    ih.biXPelsPerMeter = 2835;
    ih.biYPelsPerMeter = 2835;
    ih.biClrUsed = 0;
    ih.biClrImportant = 0;

    FILE* f = fopen(path, "wb");
    if (!f) return false;
    fwrite(&fh, sizeof(fh), 1, f);
    fwrite(&ih, sizeof(ih), 1, f);
    std::vector<unsigned char> pad((size_t)(rowPad - rowRaw), 0);
    for (int y = 0; y < h; y++) {
        fwrite(&bgr[(size_t)y * rowRaw], 1, (size_t)rowRaw, f);
        if (rowPad > rowRaw) fwrite(&pad[0], 1, pad.size(), f);
    }
    fclose(f);
    return true;
}

// ---- small self contained PNG writer (stored deflate blocks, no zlib needed)
static unsigned int gCrcTab[256];
static bool gCrcReady = false;

static void crcInit() {
    for (int n = 0; n < 256; n++) {
        unsigned int c = (unsigned int)n;
        for (int k = 0; k < 8; k++) c = (c & 1u) ? (0xEDB88320u ^ (c >> 1)) : (c >> 1);
        gCrcTab[n] = c;
    }
    gCrcReady = true;
}

static unsigned int crcUpd(unsigned int crc, const unsigned char* p, size_t len) {
    if (!gCrcReady) crcInit();
    for (size_t i = 0; i < len; i++)
        crc = gCrcTab[(crc ^ p[i]) & 0xFFu] ^ (crc >> 8);
    return crc;
}

static void putU32BE(unsigned char* p, unsigned int v) {
    p[0] = (unsigned char)(v >> 24);
    p[1] = (unsigned char)(v >> 16);
    p[2] = (unsigned char)(v >> 8);
    p[3] = (unsigned char)v;
}

static void pngChunk(FILE* f, const char* type, const unsigned char* data, int len) {
    unsigned char hdr[8];
    putU32BE(hdr, (unsigned int)len);
    for (int i = 0; i < 4; i++) hdr[4 + i] = (unsigned char)type[i];
    fwrite(hdr, 1, 8, f);
    if (len > 0 && data) fwrite(data, 1, (size_t)len, f);
    unsigned int c = crcUpd(0xFFFFFFFFu, hdr + 4, 4);
    if (len > 0 && data) c = crcUpd(c, data, (size_t)len);
    unsigned char cb[4];
    putU32BE(cb, c ^ 0xFFFFFFFFu);
    fwrite(cb, 1, 4, f);
}

static bool savePNGFrom(const char* path, int w, int h, const unsigned char* rgb) {
    if (w <= 0 || h <= 0 || !rgb) return false;
    static const unsigned char sig[8] = { 0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A };
    FILE* f = fopen(path, "wb");
    if (!f) return false;
    fwrite(sig, 1, 8, f);

    unsigned char ihdr[13];
    putU32BE(ihdr, (unsigned int)w);
    putU32BE(ihdr + 4, (unsigned int)h);
    ihdr[8] = 8;      // bit depth
    ihdr[9] = 2;      // colour type : truecolour RGB
    ihdr[10] = 0; ihdr[11] = 0; ihdr[12] = 0;
    pngChunk(f, "IHDR", ihdr, 13);

    // raw scanlines, top-down, filter 0 for every row
    int stride = w * 3 + 1;
    std::vector<unsigned char> raw((size_t)stride * (size_t)h);
    for (int y = 0; y < h; y++) {
        unsigned char* row = &raw[(size_t)y * (size_t)stride];
        row[0] = 0;
        const unsigned char* src = rgb + (size_t)(h - 1 - y) * (size_t)w * 3;
        memcpy(row + 1, src, (size_t)w * 3);
    }

    // adler32 of the uncompressed data
    unsigned int a = 1, b = 0;
    for (size_t i = 0; i < raw.size(); i++) {
        a = (a + raw[i]) % 65521u;
        b = (b + a) % 65521u;
    }
    unsigned int adler = (b << 16) | a;

    // zlib stream made of uncompressed ("stored") deflate blocks
    std::vector<unsigned char> z;
    z.reserve(raw.size() + (raw.size() / 65535u + 2u) * 5u + 8u);
    z.push_back(0x78); z.push_back(0x01);
    size_t off = 0;
    while (off < raw.size()) {
        size_t n = raw.size() - off;
        if (n > 65535u) n = 65535u;
        bool last = (off + n >= raw.size());
        z.push_back(last ? 1 : 0);
        z.push_back((unsigned char)(n & 0xFFu));
        z.push_back((unsigned char)((n >> 8) & 0xFFu));
        unsigned int inv = ((unsigned int)n ^ 0xFFFFu) & 0xFFFFu;
        z.push_back((unsigned char)(inv & 0xFFu));
        z.push_back((unsigned char)((inv >> 8) & 0xFFu));
        z.insert(z.end(), raw.data() + off, raw.data() + off + n);
        off += n;
    }
    z.push_back((unsigned char)((adler >> 24) & 0xFFu));
    z.push_back((unsigned char)((adler >> 16) & 0xFFu));
    z.push_back((unsigned char)((adler >> 8) & 0xFFu));
    z.push_back((unsigned char)(adler & 0xFFu));

    pngChunk(f, "IDAT", &z[0], (int)z.size());
    pngChunk(f, "IEND", NULL, 0);
    fclose(f);
    return true;
}

// capture the current back buffer as name.bmp and name.png
static bool captureFrame(const char* baseName, int w, int h) {
    std::vector<unsigned char> px;
    grabRGB(px, w, h);
    if (px.empty()) return false;
    char path[320];
    sprintf(path, "%s.bmp", baseName);
    bool okBmp = saveBMPFrom(path, w, h, &px[0]);
    sprintf(path, "%s.png", baseName);
    bool okPng = savePNGFrom(path, w, h, &px[0]);
    return okBmp || okPng;
}

// ------------------------------------------------------------ window & context
static void setCursorHidden(bool hidden) {
    if (hidden == gCursorHidden) return;
    ShowCursor(hidden ? FALSE : TRUE);
    gCursorHidden = hidden;
}

static void centerMouse() {
    if (!gHwnd) return;
    RECT rc;
    GetClientRect(gHwnd, &rc);
    gMouseX = (rc.right - rc.left) / 2;
    gMouseY = (rc.bottom - rc.top) / 2;
    POINT p;
    p.x = gMouseX;
    p.y = gMouseY;
    ClientToScreen(gHwnd, &p);
    if (SetCursorPos(p.x, p.y)) {
        gLastCursor.x = p.x;
        gLastCursor.y = p.y;
    } else {
        GetCursorPos(&gLastCursor);
    }
}

static void setMouseLook(bool on) {
    gMouseLook = on;
    setCursorHidden(on);
    if (on) {
        centerMouse();
    } else {
        SetCursor(LoadCursorA(NULL, (LPCSTR)IDC_ARROW));
    }
}

static void updateCamera(float dt) {
    gTimeSec += dt;

    // smooth the lighting rebalance and the info-card fade
    float targetFocus = (gSelected >= 0) ? 1.0f : 0.0f;
    gFocusBlend += (targetFocus - gFocusBlend) * clampf(dt * 6.0f, 0.0f, 1.0f);
    gInfoAlpha  += (targetFocus - gInfoAlpha)  * clampf(dt * 8.0f, 0.0f, 1.0f);

    // Game-style mouse look: the cursor is hidden and kept at the client
    // centre.  Only apply a delta when the cursor actually moved; if the
    // warp is refused (window not foreground) do not re-apply the same
    // offset every frame.
    if (gMouseLook && gHwnd && GetForegroundWindow() == gHwnd && !IsIconic(gHwnd)) {
        RECT rc;
        GetClientRect(gHwnd, &rc);
        POINT center;
        center.x = (rc.right - rc.left) / 2;
        center.y = (rc.bottom - rc.top) / 2;
        POINT screenCenter = center;
        ClientToScreen(gHwnd, &screenCenter);

        POINT mouse;
        GetCursorPos(&mouse);
        bool moved = (mouse.x != gLastCursor.x || mouse.y != gLastCursor.y);

        if (moved) {
            float dx = (float)(mouse.x - screenCenter.x);
            float dy = (float)(mouse.y - screenCenter.y);

            if (gCamAnim && (fabsf(dx) > 6.0f || fabsf(dy) > 6.0f))
                cancelCamAnim();

            if (!gCamAnim && (fabsf(dx) >= 1.0f || fabsf(dy) >= 1.0f)) {
                gYaw += dx * 0.005f;
                gPitch -= dy * 0.005f;
                gPitch = clampf(gPitch, -1.15f, 1.15f);
            }

            if (SetCursorPos(screenCenter.x, screenCenter.y)) {
                gLastCursor.x = screenCenter.x;
                gLastCursor.y = screenCenter.y;
            } else {
                gLastCursor = mouse;     // warp refused: wait for a new movement
            }
        }

        gMouseX = center.x;
        gMouseY = center.y;
    }

    // vertical movement: E or LeftShift = up, Q or LeftCtrl = down
    bool ctrlDown  = (GetAsyncKeyState(VK_LCONTROL) & 0x8000) != 0;
    bool shiftDown = (GetAsyncKeyState(VK_LSHIFT) & 0x8000) != 0;
    bool anyMove = gKeys['W'] || gKeys['S'] || gKeys['A'] || gKeys['D'] ||
                   gKeys[VK_UP] || gKeys[VK_DOWN] || gKeys[VK_LEFT] || gKeys[VK_RIGHT] ||
                   gKeys['E'] || gKeys['Q'] || shiftDown || ctrlDown;

    if (gCamAnim && anyMove) cancelCamAnim();

    if (gCamAnim) {
        // ease-in-out dolly towards the selected exhibit
        gCamT += dt;
        float u = clampf(gCamT / gCamDur, 0.0f, 1.0f);
        float e = u * u * (3.0f - 2.0f * u);
        gCamPos = vadd(gCamFrom.pos, vmul(vsub(gCamTo.pos, gCamFrom.pos), e));
        gYaw    = gCamFrom.yaw   + (gCamTo.yaw   - gCamFrom.yaw)   * e;
        gPitch  = gCamFrom.pitch + (gCamTo.pitch - gCamFrom.pitch) * e;
        gFov    = gCamFrom.fov   + (gCamTo.fov   - gCamFrom.fov)   * e;
        if (u >= 1.0f) gCamAnim = false;
    } else {
        V3 fwd(sinf(gYaw), 0.0f, -cosf(gYaw));
        V3 right(cosf(gYaw), 0.0f, sinf(gYaw));
        float speed = 3.2f;
        if (gKeys[VK_TAB]) speed = 6.4f;   // Tab = run faster (LeftShift = camera up)
        V3 move(0, 0, 0);
        if (gKeys['W'] || gKeys[VK_UP])    move = vadd(move, fwd);
        if (gKeys['S'] || gKeys[VK_DOWN])  move = vsub(move, fwd);
        if (gKeys['A'] || gKeys[VK_LEFT])  move = vsub(move, right);
        if (gKeys['D'] || gKeys[VK_RIGHT]) move = vadd(move, right);
        float len = sqrtf(vdot(move, move));
        if (len > 1e-5f) {
            move = vmul(move, 1.0f / len);
            gCamPos = vadd(gCamPos, vmul(move, speed * dt));
        }
        gCamPos.x = clampf(gCamPos.x, -ROOM_X + 0.5f, ROOM_X - 0.5f);
        gCamPos.z = clampf(gCamPos.z, -ROOM_Z + 0.5f, ROOM_Z - 0.5f);

        if (gKeys['E'] || shiftDown) gCamPos.y += speed * dt;
        if (gKeys['Q'] || ctrlDown)  gCamPos.y -= speed * dt;
        gCamPos.y = clampf(gCamPos.y, 0.6f, 4.6f);
    }

    if (gSpin) {
        gSpinAngle += dt * 42.0f;
        if (gSpinAngle > 360.0f) gSpinAngle -= 360.0f;
    }

    // LeftAlt = spot lights on / off.  Polled, because a lone Alt press does not
    // reliably arrive as WM_KEYDOWN; the edge check keeps it one toggle per press.
    static bool altPrev = false;
    bool altNow = (GetForegroundWindow() == gHwnd) && ((GetAsyncKeyState(VK_LMENU) & 0x8000) != 0);
    if (altNow && !altPrev) gLighting = !gLighting;
    altPrev = altNow;
}

// -------------------------------------------------------------- mouse picking
// World-space ray through a client pixel, using the same camera basis as the
// renderer (yaw/pitch/FOV), so picking never disagrees with what is on screen.
static V3 pixelRay(int mx, int my) {
    if (gW < 1) gW = 1;
    if (gH < 1) gH = 1;
    float aspect = (float)gW / (float)gH;
    float ty = tanf(deg2rad(gFov) * 0.5f);
    float nx = (2.0f * (float)mx / (float)gW - 1.0f) * ty * aspect;
    float ny = (1.0f - 2.0f * (float)my / (float)gH) * ty;

    V3 fwd = camForward();
    V3 right = vnorm(vcross(fwd, V3(0.0f, 1.0f, 0.0f)));
    V3 up = vcross(right, fwd);
    return vnorm(vadd(fwd, vadd(vmul(right, nx), vmul(up, ny))));
}

static bool raySphere(V3 ro, V3 rd, V3 c, float r, float& tHit) {
    V3 oc = vsub(ro, c);
    float b = vdot(oc, rd);
    float cc = vdot(oc, oc) - r * r;
    float disc = b * b - cc;
    if (disc < 0.0f) return false;
    float sq = sqrtf(disc);
    float t0 = -b - sq;
    float t1 = -b + sq;
    float t = (t0 > 0.01f) ? t0 : t1;
    if (t <= 0.01f) return false;
    tHit = t;
    return true;
}

static int pickExhibit(int mx, int my) {
    V3 ro = gCamPos;
    V3 rd = pixelRay(mx, my);
    int best = -1;
    float bestT = 1e9f;

    for (int i = 0; i < 6; i++) {
        float x = gExhibits[i].x;
        float z = gExhibits[i].z;
        // object body + the pedestal beneath it, both clickable
        V3 centers[2] = { V3(x, PED_TOP + 0.22f, z), V3(x, 0.47f, z) };
        float radii[2] = { 0.50f, 0.42f };
        for (int k = 0; k < 2; k++) {
            float t;
            if (raySphere(ro, rd, centers[k], radii[k], t) && t < bestT) {
                bestT = t;
                best = i;
            }
        }
    }
    return best;
}

static void updateHover() {
    int h = -1;
    if (!gMouseDown && !pointInInfoCard(gMouseX, gMouseY))
        h = pickExhibit(gMouseX, gMouseY);
    if (h != gHover) {
        gHover = h;
        SetCursor(LoadCursorA(NULL, (LPCSTR)(h >= 0 ? IDC_HAND : IDC_ARROW)));
    }
}

static void handleExhibitClick(int mx, int my) {
    if (pointInInfoCard(mx, my)) return;   // clicks on the card are ignored
    int hit = pickExhibit(mx, my);
    if (hit < 0) {
        deselectExhibit();
    } else if (hit == gSelected) {
        deselectExhibit();                 // click the same exhibit again = close
    } else {
        selectExhibit(hit);
    }
}

static LRESULT CALLBACK wndProc(HWND h, UINT msg, WPARAM wp, LPARAM lp) {
    switch (msg) {
        case WM_CLOSE:
            DestroyWindow(h);
            return 0;
        case WM_DESTROY:
            setCursorHidden(false);
            PostQuitMessage(0);
            gRunning = false;
            return 0;
        case WM_SIZE:
            gW = LOWORD(lp);
            gH = HIWORD(lp);
            if (gW < 1) gW = 1;
            if (gH < 1) gH = 1;
            return 0;
        case WM_ERASEBKGND:
            return 1;
        case WM_KEYDOWN: {
            int k = (int)(wp & 0xFF);
            gKeys[k] = true;
            // lParam bit 30 = "key was already down": filters keyboard auto-repeat
            bool repeated = (((lp >> 30) & 1) != 0);
            if (k == VK_ESCAPE) {
                if (gSelected >= 0) { deselectExhibit(); return 0; }   // first Esc = leave focus
                DestroyWindow(h);
                return 0;
            }
            if (!repeated && k == 'M') { setMouseLook(!gMouseLook); return 0; }
            if (k >= '1' && k <= '6') { abandonSelection(); setView(k - '1'); gSpinAngle = 0.0f; }
            if (!repeated && k == 'L') gLighting = !gLighting;
            if (!repeated && (k == 'R' || k == VK_SPACE)) gSpin = !gSpin;   // Space / R : pause - resume
            if (k == 'F' || k == VK_F12) gWantShot = true;
            return 0;
        }
        case WM_KEYUP:
            gKeys[(int)(wp & 0xFF)] = false;
            return 0;
        case WM_SYSKEYDOWN:
            // swallow a bare Alt press so the window menu does not take over
            if ((int)(wp & 0xFF) == VK_MENU) return 0;
            break;
        case WM_KILLFOCUS:
            setCursorHidden(false);
            return 0;
        case WM_SETFOCUS:
            if (gMouseLook) { setCursorHidden(true); centerMouse(); }
            return 0;
        case WM_SETCURSOR:
            if (LOWORD(lp) == HTCLIENT) {
                if (gMouseLook) { SetCursor(NULL); return TRUE; }
                SetCursor(LoadCursorA(NULL, (LPCSTR)(gHover >= 0 ? IDC_HAND : IDC_ARROW)));
                return TRUE;
            }
            break;
        case WM_LBUTTONDOWN:
            if (gMouseLook) return 0;          // click resolves on release at the crosshair
            gMouseDown = true;
            gMouseDragged = false;
            gMouseDragDist = 0;
            gMouseX = (int)(short)LOWORD(lp);
            gMouseY = (int)(short)HIWORD(lp);
            gMouseLast.x = gMouseX;
            gMouseLast.y = gMouseY;
            SetCapture(h);
            return 0;
        case WM_LBUTTONUP: {
            int mx = (int)(short)LOWORD(lp);
            int my = (int)(short)HIWORD(lp);
            gMouseDown = false;
            ReleaseCapture();
            if (gMouseLook) {
                handleExhibitClick(gW / 2, gH / 2);
            } else if (!gMouseDragged) {
                handleExhibitClick(mx, my);
            }
            gMouseDragged = false;
            return 0;
        }
        case WM_MOUSEMOVE: {
            if (gMouseLook) return 0;   // camera polls the cursor in updateCamera
            int mx = (int)(short)LOWORD(lp);
            int my = (int)(short)HIWORD(lp);
            gMouseX = mx;
            gMouseY = my;
            if (gMouseDown) {
                gMouseDragDist += abs(mx - (int)gMouseLast.x) + abs(my - (int)gMouseLast.y);
                if (!gMouseDragged && gMouseDragDist > 4) gMouseDragged = true;
                if (gMouseDragged) {
                    cancelCamAnim();       // manual look takes over from the dolly
                    gYaw += (float)(mx - gMouseLast.x) * 0.10f;
                    gPitch -= (float)(my - gMouseLast.y) * 0.10f;
                    gPitch = clampf(gPitch, -1.15f, 1.15f);
                }
                gMouseLast.x = mx;
                gMouseLast.y = my;
            }
            return 0;
        }
        case WM_MOUSEWHEEL: {
            int delta = (int)(short)HIWORD(wp);
            cancelCamAnim();
            gFov = clampf(gFov - (float)delta / 120.0f * 2.0f, 26.0f, 78.0f);
            return 0;
        }
    }
    return DefWindowProcA(h, msg, wp, lp);
}

static bool createAppWindow(int clientW, int clientH) {
    WNDCLASSA wc;
    ZeroMemory(&wc, sizeof(wc));
    wc.style = CS_OWNDC | CS_HREDRAW | CS_VREDRAW;
    wc.lpfnWndProc = wndProc;
    wc.hInstance = GetModuleHandleA(NULL);
    wc.hCursor = LoadCursorA(NULL, (LPCSTR)IDC_ARROW);
    wc.lpszClassName = "MuseumWndClass";
    RegisterClassA(&wc);

    DWORD style = WS_OVERLAPPEDWINDOW & ~WS_MAXIMIZEBOX & ~WS_THICKFRAME;
    RECT rc;
    rc.left = 0; rc.top = 0; rc.right = clientW; rc.bottom = clientH;
    AdjustWindowRect(&rc, style, FALSE);

    gHwnd = CreateWindowA("MuseumWndClass", "3D Memory Museum  -  OpenGL",
                          style, CW_USEDEFAULT, CW_USEDEFAULT,
                          rc.right - rc.left, rc.bottom - rc.top,
                          NULL, NULL, wc.hInstance, NULL);
    return gHwnd != NULL;
}

static bool initGL() {
    gHdc = GetDC(gHwnd);
    if (!gHdc) return false;

    PIXELFORMATDESCRIPTOR pfd;
    ZeroMemory(&pfd, sizeof(pfd));
    pfd.nSize = sizeof(pfd);
    pfd.nVersion = 1;
    pfd.dwFlags = PFD_DRAW_TO_WINDOW | PFD_SUPPORT_OPENGL | PFD_DOUBLEBUFFER;
    pfd.iPixelType = PFD_TYPE_RGBA;
    pfd.cColorBits = 24;
    pfd.cDepthBits = 24;
    pfd.cStencilBits = 0;
    pfd.iLayerType = PFD_MAIN_PLANE;

    int pf = ChoosePixelFormat(gHdc, &pfd);
    if (!pf) return false;
    if (!SetPixelFormat(gHdc, pf, &pfd)) return false;

    gGl = wglCreateContext(gHdc);
    if (!gGl) return false;
    if (!wglMakeCurrent(gHdc, gGl)) return false;

    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LEQUAL);
    glShadeModel(GL_SMOOTH);
    glEnable(GL_COLOR_MATERIAL);
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE);
    glLightModeli(GL_LIGHT_MODEL_TWO_SIDE, GL_TRUE);
    glLightModeli(GL_LIGHT_MODEL_LOCAL_VIEWER, GL_TRUE);
    glEnable(GL_LIGHTING);

    float spec[4] = { 0.22f, 0.22f, 0.22f, 1.0f };
    glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, spec);
    glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, 30.0f);

    glEnable(GL_FOG);
    glFogi(GL_FOG_MODE, GL_LINEAR);
    glFogf(GL_FOG_START, 16.0f);
    glFogf(GL_FOG_END, 42.0f);
    float fogCol[4] = { 0.035f, 0.036f, 0.042f, 1.0f };
    glFogfv(GL_FOG_COLOR, fogCol);

    glHint(GL_PERSPECTIVE_CORRECTION_HINT, GL_NICEST);
    return true;
}

static void shutdownGL() {
    if (gGl) {
        wglMakeCurrent(NULL, NULL);
        wglDeleteContext(gGl);
        gGl = NULL;
    }
    if (gHdc) ReleaseDC(gHwnd, gHdc);
    gHdc = NULL;
}

// ------------------------------------------------------------------- demo shots
struct ShotDef { const char* file; int view; float spin; int light; int exhibit; };

static void applyFocusImmediate(int idx) {
    gSelected = idx;
    gHover = -1;
    gFocusBlend = 1.0f;
    gInfoAlpha = 1.0f;
    gLighting = true;
    gCamAnim = false;
    buildInfoTexture(idx);
    CamState cs;
    focusCamFor(idx, cs);
    gCamPos = cs.pos;
    gYaw = cs.yaw;
    gPitch = cs.pitch;
    gFov = cs.fov;
    gTimeSec = 0.0f;
}

static void runShots() {
    CreateDirectoryA("screenshots", NULL);
    // note: the window keeps its client size = SCR_W x SCR_H for the capture pass
    gW = SCR_W;
    gH = SCR_H;

    ShotDef shots[10] = {
        { "01_hall_overview",   5,   0.0f, 1, -1 },
        { "02_side_aisle",      1,   0.0f, 1, -1 },
        { "03_clock_closeup",   2,  18.0f, 1, -1 },
        { "04_diorama",         3,   0.0f, 1, -1 },
        { "05_camera_rotate_00", 4,   0.0f, 1, -1 },
        { "06_camera_rotate_45", 4,  45.0f, 1, -1 },
        { "07_lighting_on",     0,   0.0f, 1, -1 },
        { "08_lighting_off",    0,   0.0f, 0, -1 },
        { "09_clock_selected",  0,  18.0f, 1, EX_CLOCK },
        { "10_camera_selected", 0,   0.0f, 1, EX_CAMERA }
    };

    // The very first frame after GL context creation can miss part of the
    // spot-light contribution on some drivers (the first demo shot came out
    // darker than the live view).  Render one throw-away frame first.
    setView(shots[0].view);
    gSpinAngle = shots[0].spin;
    gLighting = (shots[0].light != 0);
    renderScene();
    glFinish();

    for (int i = 0; i < 10; i++) {
        gSelected = -1;
        gHover = -1;
        gFocusBlend = 0.0f;
        gInfoAlpha = 0.0f;
        gCamAnim = false;
        setView(shots[i].view);
        gSpinAngle = shots[i].spin;
        gLighting = (shots[i].light != 0);
        if (shots[i].exhibit >= 0) applyFocusImmediate(shots[i].exhibit);

        MSG msg;
        while (PeekMessageA(&msg, NULL, 0, 0, PM_REMOVE)) {
            TranslateMessage(&msg);
            DispatchMessageA(&msg);
        }

        gW = SCR_W;
        gH = SCR_H;
        renderScene();
        glFinish();

        char path[256];
        sprintf(path, "screenshots/%s", shots[i].file);
        if (!captureFrame(path, SCR_W, SCR_H))
            MessageBoxA(NULL, "screenshot could not be written", "3D Memory Museum", MB_ICONWARNING);
    }
}

// ---------------------------------------------------------------------- entry
static void interactiveLoop() {
    DWORD last = GetTickCount();
    while (gRunning) {
        MSG msg;
        while (PeekMessageA(&msg, NULL, 0, 0, PM_REMOVE)) {
            if (msg.message == WM_QUIT) { gRunning = false; break; }
            TranslateMessage(&msg);
            DispatchMessageA(&msg);
        }
        if (!gRunning) break;

        DWORD now = GetTickCount();
        float dt = (float)(now - last) / 1000.0f;
        if (dt > 0.1f) dt = 0.1f;
        last = now;

        updateCamera(dt);
        updateHover();
        renderScene();

        if (gWantShot) {
            gWantShot = false;
            char path[256];
            sprintf(path, "screenshots/photo_%02d", ++gShotIndex);
            CreateDirectoryA("screenshots", NULL);
            if (!captureFrame(path, gW, gH)) {
                static bool warned = false;
                if (!warned) {
                    warned = true;
                    MessageBoxA(gHwnd,
                        "The screenshot could not be saved.\n\n"
                        "The program folder may be read-only, or the antivirus "
                        "may be blocking writes. Try unzipping to the Desktop "
                        "and running again.",
                        "3D Memory Museum", MB_ICONWARNING);
                }
            }
        }
        SwapBuffers(gHdc);
    }
}

int WINAPI WinMain(HINSTANCE hInst, HINSTANCE hPrev, LPSTR lpCmdLine, int nCmdShow) {
    (void)hInst; (void)hPrev;

    // Models and screenshots live next to the exe, so make the program folder
    // the working directory even when started from a shortcut or another CWD.
    {
        wchar_t self[MAX_PATH];
        DWORD n = GetModuleFileNameW(NULL, self, MAX_PATH);
        if (n > 0 && n < MAX_PATH) {
            wchar_t* slash = wcsrchr(self, L'\\');
            if (slash) {
                *slash = 0;
                SetCurrentDirectoryW(self);
            }
        }
    }

    // be DPI aware so the framebuffer really is SCR_W x SCR_H pixels
    HMODULE user32 = GetModuleHandleA("user32.dll");
    if (user32) {
        typedef BOOL (WINAPI *PFN_DPI)(void);
        PFN_DPI f = (PFN_DPI)GetProcAddress(user32, "SetProcessDPIAware");
        if (f) f();
    }

    bool shots = (lpCmdLine && (strstr(lpCmdLine, "--shots") != NULL));

    // demo mode keeps the exact capture size, the interactive mode fits the screen
    int winW = SCR_W, winH = SCR_H;
    if (!shots) {
        RECT wa;
        wa.left = 0; wa.top = 0; wa.right = SCR_W; wa.bottom = SCR_H;
        SystemParametersInfoA(SPI_GETWORKAREA, 0, &wa, 0);
        int maxW = (int)(wa.right - wa.left) - 40;
        int maxH = (int)(wa.bottom - wa.top) - 70;
        if (maxW > 480 && winW > maxW) {
            winH = winH * maxW / winW;
            winW = maxW;
        }
        if (maxH > 360 && winH > maxH) {
            winW = winW * maxH / winH;
            winH = maxH;
        }
    }

    if (!createAppWindow(winW, winH)) {
        MessageBoxA(NULL, "window creation failed", "3D Memory Museum", MB_ICONERROR);
        return 1;
    }
    ShowWindow(gHwnd, (nCmdShow == 0) ? SW_SHOW : nCmdShow);
    UpdateWindow(gHwnd);

    if (!initGL()) {
        MessageBoxA(NULL,
            "OpenGL context creation failed.\n\n"
            "This program needs a normal Windows desktop with OpenGL 1.1 or newer.\n"
            "Update the graphics driver and avoid Remote Desktop / virtual "
            "machines, then try again.",
            "3D Memory Museum", MB_ICONERROR);
        shutdownGL();
        return 1;
    }

    makeTextures();
    ensureModels();           // modeler -> OBJ export -> import
    buildHintTexture();
    setView(0);
    gSavedCam = currentCamState();

    if (shots) {
        runShots();
        shutdownGL();
        DestroyWindow(gHwnd);
        return 0;
    }

    initShotIndex();
    setMouseLook(true);
    interactiveLoop();
    setCursorHidden(false);
    shutdownGL();
    if (gHwnd) DestroyWindow(gHwnd);
    return 0;
}
