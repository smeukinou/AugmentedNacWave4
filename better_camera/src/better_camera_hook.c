/*
 * better_camera_hook.c — Interposeur OpenGL ES 2.0 (LD_PRELOAD) pour parkaid
 * Continental NAC Wave4 (44.07.33.32_NAC-r0)
 *
 * Objectif :
 *  - Conserver la taille d'affichage d'origine (819x624 sur ecran WHD 1920x720)
 *    sans modifier DRIVE_0158SkinLogic.qml ni les bandeaux lateraux Z5.
 *  - Augmenter la resolution des textures FBO intermediaires de libvpcore
 *    (512x390 -> 819x624) pour supprimer la perte verticale et le double flou.
 *  - Remplacer les shaders s4_lut et fade_factor par des filtres de nettete
 *    adaptatifs (Sharpen / EASU + Luma CAS / RCAS) avec texelSize exact.
 */

#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Types et constantes GLES2 minimaux (evite la dependance aux headers dev) */
typedef unsigned int   GLenum;
typedef unsigned int   GLuint;
typedef int            GLint;
typedef int            GLsizei;
typedef float          GLfloat;
typedef char           GLchar;
typedef void           GLvoid;

#define GL_TEXTURE_2D         0x0DE1
#define GL_TEXTURE0           0x84C0
#define GL_FRAMEBUFFER        0x8D40
#define GL_COLOR_ATTACHMENT0  0x8CE0

/* Dimensions de reference des zones VisioPark 1 (avant facteur scale) */
#define VP1_MAIN_BASE_W       512.0f
#define VP1_MAIN_BASE_H       390.0f
#define VP1_MAIN_MIN_W        400

/* ---- Configuration (/etc/better_camera.conf) ---------------------------- */

typedef enum {
    SHADER_STOCK   = 0,
    SHADER_SHARP   = 1,
    SHADER_EASU    = 2,
    SHADER_BICUBIC = 3
} ShaderMode;

static struct {
    int        hires;
    int        hires_zoom;  /* 1 = agrandit aussi les FBO principaux d'aspect non standard (vue zoomee) */
    float      scale;
    ShaderMode shader;
    int        rcas;        /* 0..100 */
    int        contrast;    /* -50..100 */
    int        vibrance;    /* -50..100 */
    int        black;       /* 0..30 */
    int        denoise;     /* 0..100, debruitage spatial adaptatif (luma) */
    int        range;       /* 0=off, 1=etend la plage limitee 16..235 -> 0..255 */
    int        split;       /* 0..1 */
    int        deinterlace; /* -1=stock, 0=off, 1=medium, 2=low, 3=high */
    int        keep_360;    /* 1 = empeche l'effacement de la vue 360 a l'arret (VP1) */
    int        trace;
} g_cfg = {
    .hires       = 1,
    .hires_zoom  = 0,
    .scale       = 1.6f,
    .shader      = SHADER_BICUBIC,
    .rcas        = 70,
    .contrast    = 50,
    .vibrance    = 55,
    .black       = 12,
    .denoise     = 0,
    .range       = 0,
    .split       = 0,
    .deinterlace = -1,
    .keep_360    = 1,
    .trace       = 1
};

static FILE *g_log = NULL;
static volatile int g_lock = 0;

static inline void lock_acquire(void) {
    while (__sync_lock_test_and_set(&g_lock, 1)) {}
}

static inline void lock_release(void) {
    __sync_lock_release(&g_lock);
}

static inline int round_pos(float x) {
    return (int)(x + 0.5f);
}

static void log_msg(const char *fmt, ...) {
    if (!g_cfg.trace) return;
    if (!g_log) {
        g_log = fopen("/tmp/better_camera.log", "w");
        if (!g_log) return;
    }
    va_list ap;
    va_start(ap, fmt);
    vfprintf(g_log, fmt, ap);
    va_end(ap);
    fputc('\n', g_log);
    fflush(g_log);
}

static int parse_int(const char *s) {
    int sign = 1, v = 0;
    if (*s == '-') { sign = -1; s++; }
    while (*s >= '0' && *s <= '9') { v = v * 10 + (*s - '0'); s++; }
    return sign * v;
}

static float parse_float(const char *s) {
    float v = 0.0f, frac = 0.1f;
    while (*s >= '0' && *s <= '9') { v = v * 10.0f + (float)(*s - '0'); s++; }
    if (*s == '.') {
        s++;
        while (*s >= '0' && *s <= '9') { v += (float)(*s - '0') * frac; frac *= 0.1f; s++; }
    }
    return v;
}

static char *trim(char *s) {
    while (*s == ' ' || *s == '\t') s++;
    char *e = s + strlen(s);
    while (e > s && (e[-1] == ' ' || e[-1] == '\t')) e--;
    *e = '\0';
    return s;
}

static void load_config(void) {
    FILE *f = fopen("/etc/better_camera.conf", "r");
    if (!f) return;
    char line[256];
    while (fgets(line, sizeof(line), f)) {
        char *nl = strchr(line, '\n');
        if (nl) *nl = '\0';
        char *cr = strchr(line, '\r');
        if (cr) *cr = '\0';
        char *line_start = trim(line);
        if (line_start[0] == '#' || line_start[0] == '\0') continue;
        /* Copie dans line pour conserver les strncmp/strcmp sur une chaine trimee */
        if (line_start != line) memmove(line, line_start, strlen(line_start) + 1);

        if (strncmp(line, "hires=", 6) == 0) {
            g_cfg.hires = parse_int(line + 6) ? 1 : 0;
        } else if (strncmp(line, "hires_zoom=", 11) == 0) {
            g_cfg.hires_zoom = parse_int(line + 11) ? 1 : 0;
        } else if (strncmp(line, "scale=", 6) == 0) {
            float s = parse_float(line + 6);
            if (s >= 1.0f && s <= 3.0f) g_cfg.scale = s;
        } else if (strncmp(line, "shader=", 7) == 0) {
            const char *v = line + 7;
            if (strcmp(v, "stock") == 0) g_cfg.shader = SHADER_STOCK;
            else if (strcmp(v, "easu") == 0) g_cfg.shader = SHADER_EASU;
            else if (strcmp(v, "bicubic") == 0 || strcmp(v, "fast") == 0) g_cfg.shader = SHADER_BICUBIC;
            else g_cfg.shader = SHADER_SHARP;
        } else if (strncmp(line, "rcas=", 5) == 0) {
            int r = parse_int(line + 5);
            if (r < 0) r = 0;
            if (r > 100) r = 100;
            g_cfg.rcas = r;
        } else if (strncmp(line, "contrast=", 9) == 0) {
            int v = parse_int(line + 9);
            if (v < -50) v = -50;
            if (v > 100) v = 100;
            g_cfg.contrast = v;
        } else if (strncmp(line, "vibrance=", 9) == 0) {
            int v = parse_int(line + 9);
            if (v < -50) v = -50;
            if (v > 100) v = 100;
            g_cfg.vibrance = v;
        } else if (strncmp(line, "black=", 6) == 0) {
            int v = parse_int(line + 6);
            if (v < 0) v = 0;
            if (v > 30) v = 30;
            g_cfg.black = v;
        } else if (strncmp(line, "denoise=", 8) == 0) {
            int v = parse_int(line + 8);
            if (v < 0) v = 0;
            if (v > 100) v = 100;
            g_cfg.denoise = v;
        } else if (strncmp(line, "range=", 6) == 0) {
            const char *v = line + 6;
            if (strcmp(v, "limited") == 0 || strcmp(v, "1") == 0) g_cfg.range = 1;
            else g_cfg.range = 0;
        } else if (strncmp(line, "split=", 6) == 0) {
            g_cfg.split = parse_int(line + 6) ? 1 : 0;
        } else if (strncmp(line, "deinterlace=", 12) == 0) {
            const char *v = line + 12;
            if (strcmp(v, "stock") == 0) g_cfg.deinterlace = -1;
            else if (strcmp(v, "off") == 0 || strcmp(v, "0") == 0) g_cfg.deinterlace = 0;
            else if (strcmp(v, "medium") == 0 || strcmp(v, "1") == 0) g_cfg.deinterlace = 1;
            else if (strcmp(v, "low") == 0 || strcmp(v, "2") == 0) g_cfg.deinterlace = 2;
            else if (strcmp(v, "high") == 0 || strcmp(v, "3") == 0) g_cfg.deinterlace = 3;
        } else if (strncmp(line, "keep_360=", 9) == 0) {
            g_cfg.keep_360 = parse_int(line + 9) ? 1 : 0;
        } else if (strncmp(line, "trace=", 6) == 0) {
            g_cfg.trace = parse_int(line + 6) ? 1 : 0;
        }
    }
    fclose(f);
}

/* ---- Pointeurs vers les fonctions OpenGL ES 2.0 reelles ----------------- */

typedef void (*pfn_glActiveTexture)(GLenum);
typedef void (*pfn_glBindTexture)(GLenum, GLuint);
typedef void (*pfn_glDeleteTextures)(GLsizei, const GLuint *);
typedef void (*pfn_glTexImage2D)(GLenum, GLint, GLint, GLsizei, GLsizei, GLint, GLenum, GLenum, const void *);
typedef void (*pfn_glTexDirectVIVMap)(GLenum, GLsizei, GLsizei, GLenum, GLvoid **, const GLuint *);
typedef void (*pfn_glBindFramebuffer)(GLenum, GLuint);
typedef void (*pfn_glFramebufferTexture2D)(GLenum, GLenum, GLenum, GLuint, GLint);
typedef void (*pfn_glDeleteFramebuffers)(GLsizei, const GLuint *);
typedef void (*pfn_glViewport)(GLint, GLint, GLsizei, GLsizei);
typedef void (*pfn_glScissor)(GLint, GLint, GLsizei, GLsizei);
typedef GLuint (*pfn_glCreateShader)(GLenum);
typedef void (*pfn_glShaderSource)(GLuint, GLsizei, const GLchar *const *, const GLint *);
typedef void (*pfn_glCompileShader)(GLuint);
typedef void (*pfn_glShaderBinary)(GLsizei, const GLuint *, GLenum, const void *, GLsizei);
typedef void (*pfn_glProgramBinaryOES)(GLuint, GLenum, const void *, GLsizei);
typedef void (*pfn_glDeleteShader)(GLuint);
typedef void (*pfn_glAttachShader)(GLuint, GLuint);
typedef void (*pfn_glLinkProgram)(GLuint);
typedef void (*pfn_glUseProgram)(GLuint);
typedef void (*pfn_glDeleteProgram)(GLuint);
typedef GLint (*pfn_glGetUniformLocation)(GLuint, const GLchar *);
typedef void (*pfn_glUniform2f)(GLint, GLfloat, GLfloat);
typedef void (*pfn_glUniform4f)(GLint, GLfloat, GLfloat, GLfloat, GLfloat);
typedef void (*pfn_glUniform1f)(GLint, GLfloat);
typedef void (*pfn_glGetUniformiv)(GLuint, GLint, GLint *);
typedef void (*pfn_glDrawArrays)(GLenum, GLint, GLsizei);
typedef void (*pfn_glDrawElements)(GLenum, GLsizei, GLenum, const void *);
typedef void (*pfn_glGetShaderiv)(GLuint, GLenum, GLint *);
typedef void (*pfn_glGetShaderInfoLog)(GLuint, GLsizei, GLsizei *, GLchar *);
typedef void (*pfn_glGetProgramiv)(GLuint, GLenum, GLint *);
typedef void (*pfn_glGetProgramInfoLog)(GLuint, GLsizei, GLsizei *, GLchar *);

#define GL_COMPILE_STATUS 0x8B81
#define GL_LINK_STATUS    0x8B82
#define GL_INFO_LOG_LENGTH 0x8B84

static pfn_glActiveTexture       real_glActiveTexture = NULL;
static pfn_glBindTexture         real_glBindTexture = NULL;
static pfn_glDeleteTextures      real_glDeleteTextures = NULL;
static pfn_glTexImage2D          real_glTexImage2D = NULL;
static pfn_glTexDirectVIVMap     real_glTexDirectVIVMap = NULL;
static pfn_glBindFramebuffer     real_glBindFramebuffer = NULL;
static pfn_glFramebufferTexture2D real_glFramebufferTexture2D = NULL;
static pfn_glDeleteFramebuffers  real_glDeleteFramebuffers = NULL;
static pfn_glViewport            real_glViewport = NULL;
static pfn_glScissor             real_glScissor = NULL;
static pfn_glCreateShader        real_glCreateShader = NULL;
static pfn_glShaderSource        real_glShaderSource = NULL;
static pfn_glCompileShader       real_glCompileShader = NULL;
static pfn_glShaderBinary        real_glShaderBinary = NULL;
static pfn_glProgramBinaryOES    real_glProgramBinaryOES = NULL;
static pfn_glDeleteShader        real_glDeleteShader = NULL;
static pfn_glAttachShader        real_glAttachShader = NULL;
static pfn_glLinkProgram         real_glLinkProgram = NULL;
static pfn_glUseProgram          real_glUseProgram = NULL;
static pfn_glDeleteProgram       real_glDeleteProgram = NULL;
static pfn_glGetUniformLocation  real_glGetUniformLocation = NULL;
static pfn_glUniform2f           real_glUniform2f = NULL;
static pfn_glUniform4f           real_glUniform4f = NULL;
static pfn_glUniform1f           real_glUniform1f = NULL;
static pfn_glGetUniformiv        real_glGetUniformiv = NULL;
static pfn_glDrawArrays          real_glDrawArrays = NULL;
static pfn_glDrawElements        real_glDrawElements = NULL;
static pfn_glGetShaderiv         real_glGetShaderiv = NULL;
static pfn_glGetShaderInfoLog    real_glGetShaderInfoLog = NULL;
static pfn_glGetProgramiv        real_glGetProgramiv = NULL;
static pfn_glGetProgramInfoLog   real_glGetProgramInfoLog = NULL;

static void *g_libgles = NULL;

static void *resolve_gl(const char *name) {
    void *p = dlsym(RTLD_NEXT, name);
    if (!p && g_libgles) p = dlsym(g_libgles, name);
    if (!p) {
        g_libgles = dlopen("libGLESv2.so.2", RTLD_LAZY | RTLD_GLOBAL);
        if (!g_libgles) g_libgles = dlopen("libGLESv2.so", RTLD_LAZY | RTLD_GLOBAL);
        if (g_libgles) p = dlsym(g_libgles, name);
    }
    return p;
}

static void init_gl_syms(void) {
    if (real_glTexImage2D) return;
    real_glActiveTexture       = (pfn_glActiveTexture)resolve_gl("glActiveTexture");
    real_glBindTexture         = (pfn_glBindTexture)resolve_gl("glBindTexture");
    real_glDeleteTextures      = (pfn_glDeleteTextures)resolve_gl("glDeleteTextures");
    real_glTexImage2D          = (pfn_glTexImage2D)resolve_gl("glTexImage2D");
    real_glTexDirectVIVMap     = (pfn_glTexDirectVIVMap)resolve_gl("glTexDirectVIVMap");
    real_glBindFramebuffer     = (pfn_glBindFramebuffer)resolve_gl("glBindFramebuffer");
    real_glFramebufferTexture2D = (pfn_glFramebufferTexture2D)resolve_gl("glFramebufferTexture2D");
    real_glDeleteFramebuffers  = (pfn_glDeleteFramebuffers)resolve_gl("glDeleteFramebuffers");
    real_glViewport            = (pfn_glViewport)resolve_gl("glViewport");
    real_glScissor             = (pfn_glScissor)resolve_gl("glScissor");
    real_glCreateShader        = (pfn_glCreateShader)resolve_gl("glCreateShader");
    real_glShaderSource        = (pfn_glShaderSource)resolve_gl("glShaderSource");
    real_glCompileShader       = (pfn_glCompileShader)resolve_gl("glCompileShader");
    real_glShaderBinary        = (pfn_glShaderBinary)resolve_gl("glShaderBinary");
    real_glProgramBinaryOES    = (pfn_glProgramBinaryOES)resolve_gl("glProgramBinaryOES");
    real_glDeleteShader        = (pfn_glDeleteShader)resolve_gl("glDeleteShader");
    real_glAttachShader        = (pfn_glAttachShader)resolve_gl("glAttachShader");
    real_glLinkProgram         = (pfn_glLinkProgram)resolve_gl("glLinkProgram");
    real_glUseProgram          = (pfn_glUseProgram)resolve_gl("glUseProgram");
    real_glDeleteProgram       = (pfn_glDeleteProgram)resolve_gl("glDeleteProgram");
    real_glGetUniformLocation  = (pfn_glGetUniformLocation)resolve_gl("glGetUniformLocation");
    real_glUniform2f           = (pfn_glUniform2f)resolve_gl("glUniform2f");
    real_glUniform4f           = (pfn_glUniform4f)resolve_gl("glUniform4f");
    real_glUniform1f           = (pfn_glUniform1f)resolve_gl("glUniform1f");
    real_glGetUniformiv        = (pfn_glGetUniformiv)resolve_gl("glGetUniformiv");
    real_glDrawArrays          = (pfn_glDrawArrays)resolve_gl("glDrawArrays");
    real_glDrawElements        = (pfn_glDrawElements)resolve_gl("glDrawElements");
    real_glGetShaderiv         = (pfn_glGetShaderiv)resolve_gl("glGetShaderiv");
    real_glGetShaderInfoLog    = (pfn_glGetShaderInfoLog)resolve_gl("glGetShaderInfoLog");
    real_glGetProgramiv        = (pfn_glGetProgramiv)resolve_gl("glGetProgramiv");
    real_glGetProgramInfoLog   = (pfn_glGetProgramInfoLog)resolve_gl("glGetProgramInfoLog");
}

__attribute__((constructor))
static void on_load(void) {
    unsetenv("LD_PRELOAD");
    load_config();
    log_msg("better_camera loaded (VP1+VP2): hires=%d hires_zoom=%d scale=%.2f shader=%d rcas=%d contrast=%d vibrance=%d black=%d denoise=%d range=%d split=%d deint=%d keep_360=%d",
            g_cfg.hires, g_cfg.hires_zoom, g_cfg.scale, (int)g_cfg.shader, g_cfg.rcas, g_cfg.contrast, g_cfg.vibrance, g_cfg.black, g_cfg.denoise, g_cfg.range, g_cfg.split, g_cfg.deinterlace, g_cfg.keep_360);
}

static int caller_is_visiopark(void *ret_addr) {
    Dl_info info;
    if (!dladdr(ret_addr, &info) || !info.dli_fname) return 0;
    return (strstr(info.dli_fname, "libVP1") != NULL ||
            strstr(info.dli_fname, "libVP2") != NULL ||
            strstr(info.dli_fname, "libvpcore") != NULL ||
            strstr(info.dli_fname, "libxsg") != NULL);
}

/* ---- Suivi des textures, FBOs et programmes ----------------------------- */

#define MAX_TEX  256
#define MAX_FBO  64
#define MAX_SHD  64
#define MAX_PRG  64

typedef struct {
    GLuint id;
    int    orig_w, orig_h;
    int    cur_w, cur_h;
    int    scaled;
} TexInfo;

typedef struct {
    GLuint id;
    GLuint tex_id;
} FboInfo;

typedef enum {
    SHD_NONE = 0,
    SHD_LUT  = 1,
    SHD_FADE = 2,
    SHD_VP2  = 3
} ShdKind;

typedef struct {
    GLuint  id;
    ShdKind kind;
} ShdInfo;

typedef struct {
    GLuint  id;
    ShdKind kind;
    GLint   loc_texel;
    GLint   loc_rcas;
    GLint   loc_mode;
    GLint   loc_grade;
    GLint   loc_extra;
    GLint   loc_split;
    GLint   loc_sampler;
} PrgInfo;

static TexInfo g_tex[MAX_TEX];
static FboInfo g_fbo[MAX_FBO];
static ShdInfo g_shd[MAX_SHD];
static PrgInfo g_prg[MAX_PRG];

static GLuint g_active_unit = 0;
static GLuint g_bound_tex[16] = {0};
static GLuint g_bound_fbo = 0;
static GLuint g_cur_prog = 0;

static TexInfo *find_tex(GLuint id, int create) {
    if (id == 0) return NULL;
    int empty = -1;
    for (int i = 0; i < MAX_TEX; i++) {
        if (g_tex[i].id == id) return &g_tex[i];
        if (g_tex[i].id == 0 && empty < 0) empty = i;
    }
    if (create && empty >= 0) {
        memset(&g_tex[empty], 0, sizeof(TexInfo));
        g_tex[empty].id = id;
        return &g_tex[empty];
    }
    return NULL;
}

static FboInfo *find_fbo(GLuint id, int create) {
    if (id == 0) return NULL;
    int empty = -1;
    for (int i = 0; i < MAX_FBO; i++) {
        if (g_fbo[i].id == id) return &g_fbo[i];
        if (g_fbo[i].id == 0 && empty < 0) empty = i;
    }
    if (create && empty >= 0) {
        memset(&g_fbo[empty], 0, sizeof(FboInfo));
        g_fbo[empty].id = id;
        return &g_fbo[empty];
    }
    return NULL;
}

static ShdInfo *find_shd(GLuint id, int create) {
    if (id == 0) return NULL;
    int empty = -1;
    for (int i = 0; i < MAX_SHD; i++) {
        if (g_shd[i].id == id) return &g_shd[i];
        if (g_shd[i].id == 0 && empty < 0) empty = i;
    }
    if (create && empty >= 0) {
        memset(&g_shd[empty], 0, sizeof(ShdInfo));
        g_shd[empty].id = id;
        return &g_shd[empty];
    }
    return NULL;
}

static PrgInfo *find_prg(GLuint id, int create) {
    if (id == 0) return NULL;
    int empty = -1;
    for (int i = 0; i < MAX_PRG; i++) {
        if (g_prg[i].id == id) return &g_prg[i];
        if (g_prg[i].id == 0 && empty < 0) empty = i;
    }
    if (create && empty >= 0) {
        memset(&g_prg[empty], 0, sizeof(PrgInfo));
        g_prg[empty].id = id;
        g_prg[empty].loc_texel = -1;
        g_prg[empty].loc_rcas = -1;
        g_prg[empty].loc_mode = -1;
        g_prg[empty].loc_grade = -1;
        g_prg[empty].loc_extra = -1;
        g_prg[empty].loc_split = -1;
        g_prg[empty].loc_sampler = -1;
        return &g_prg[empty];
    }
    return NULL;
}

/* ---- Shaders GLSL ES 2.0 ameliores -------------------------------------- */

/*
 * Fonctions GLSL communes de reconstruction / debruitage / nettete.
 * Le sampler est passe en token pour pouvoir l'utiliser avec s_texture (VP1)
 * ou u_texture (VP2) sans dupliquer tout le code.
 */
#define BC_STR_(x) #x
#define BC_STR(x) BC_STR_(x)

#define BC_SAMPLING_FUNCS(S) \
    "float luma(vec3 c) { return dot(c, vec3(0.299, 0.587, 0.114)); }\n" \
    "vec3 sample_bicubic(vec2 uv, vec2 d) {\n" \
    "    vec2 sz = 1.0 / d;\n" \
    "    vec2 p = uv * sz - 0.5;\n" \
    "    vec2 i = floor(p);\n" \
    "    vec2 f = p - i;\n" \
    "    vec2 f2 = f * f;\n" \
    "    vec2 f3 = f2 * f;\n" \
    "    vec2 w0 = f * (-0.5 + f - 0.5 * f2);\n" \
    "    vec2 w1 = 1.0 - 2.5 * f2 + 1.5 * f3;\n" \
    "    vec2 w2 = 0.5 * f + 2.0 * f2 - 1.5 * f3;\n" \
    "    vec2 w3 = -0.5 * f2 + 0.5 * f3;\n" \
    "    vec2 w12 = w1 + w2;\n" \
    "    vec2 off12 = w2 / max(w12, vec2(0.0001));\n" \
    "    vec2 tc0  = (i - 0.5) * d;\n" \
    "    vec2 tc12 = (i + 0.5 + off12) * d;\n" \
    "    vec2 tc3  = (i + 2.5) * d;\n" \
    "    float wt = w12.x * w0.y;\n" \
    "    float wl = w0.x  * w12.y;\n" \
    "    float wc = w12.x * w12.y;\n" \
    "    float wr = w3.x  * w12.y;\n" \
    "    float wb = w12.x * w3.y;\n" \
    "    vec3 res = texture2D(" BC_STR(S) ", vec2(tc12.x, tc0.y)).rgb * wt\n" \
    "             + texture2D(" BC_STR(S) ", vec2(tc0.x,  tc12.y)).rgb * wl\n" \
    "             + texture2D(" BC_STR(S) ", vec2(tc12.x, tc12.y)).rgb * wc\n" \
    "             + texture2D(" BC_STR(S) ", vec2(tc3.x,  tc12.y)).rgb * wr\n" \
    "             + texture2D(" BC_STR(S) ", vec2(tc12.x, tc3.y)).rgb * wb;\n" \
    "    return clamp(res / max(wt + wl + wc + wr + wb, 0.0001), 0.0, 1.0);\n" \
    "}\n" \
    "vec3 sample_easu(vec2 uv, vec2 d) {\n" \
    "    vec2 sz = 1.0 / d;\n" \
    "    vec2 p = uv * sz - 0.5;\n" \
    "    vec2 fp = fract(p);\n" \
    "    vec2 base = (floor(p) + 0.5) * d;\n" \
    "    vec3 b = texture2D(" BC_STR(S) ", base + vec2( 0.0, -d.y)).rgb;\n" \
    "    vec3 c = texture2D(" BC_STR(S) ", base + vec2( d.x, -d.y)).rgb;\n" \
    "    vec3 e = texture2D(" BC_STR(S) ", base + vec2(-d.x,  0.0)).rgb;\n" \
    "    vec3 f = texture2D(" BC_STR(S) ", base).rgb;\n" \
    "    vec3 g = texture2D(" BC_STR(S) ", base + vec2( d.x,  0.0)).rgb;\n" \
    "    vec3 h = texture2D(" BC_STR(S) ", base + vec2(2.0*d.x, 0.0)).rgb;\n" \
    "    vec3 i = texture2D(" BC_STR(S) ", base + vec2(-d.x,  d.y)).rgb;\n" \
    "    vec3 j = texture2D(" BC_STR(S) ", base + vec2( 0.0,  d.y)).rgb;\n" \
    "    vec3 k = texture2D(" BC_STR(S) ", base + vec2( d.x,  d.y)).rgb;\n" \
    "    vec3 l = texture2D(" BC_STR(S) ", base + vec2(2.0*d.x, d.y)).rgb;\n" \
    "    vec3 n = texture2D(" BC_STR(S) ", base + vec2( 0.0, 2.0*d.y)).rgb;\n" \
    "    vec3 o = texture2D(" BC_STR(S) ", base + vec2( d.x, 2.0*d.y)).rgb;\n" \
    "    float gx = abs(luma(g) - luma(e)) + abs(luma(h) - luma(f)) + abs(luma(k) - luma(i)) + abs(luma(l) - luma(j));\n" \
    "    float gy = abs(luma(j) - luma(b)) + abs(luma(k) - luma(c)) + abs(luma(n) - luma(f)) + abs(luma(o) - luma(g));\n" \
    "    vec3 bil = mix(mix(f, g, fp.x), mix(j, k, fp.x), fp.y);\n" \
    "    vec3 horz = (e + f + g + h) * 0.25;\n" \
    "    vec3 vert = (b + f + j + n) * 0.25;\n" \
    "    vec3 dir_ref = (gx > gy) ? vert : horz;\n" \
    "    vec3 mn4 = min(min(f, g), min(j, k));\n" \
    "    vec3 mx4 = max(max(f, g), max(j, k));\n" \
    "    float edge = clamp(abs(gx - gy) * 1.5, 0.0, 0.65);\n" \
    "    return clamp(bil + (bil - dir_ref) * edge, mn4, mx4);\n" \
    "}\n" \
    "vec3 bc_denoise(vec3 e, vec3 b, vec3 l, vec3 r, vec3 h, float amount) {\n" \
    "    float le = luma(e);\n" \
    "    float wb = 1.0 / (1.0 + abs(luma(b) - le) * 40.0);\n" \
    "    float wl = 1.0 / (1.0 + abs(luma(l) - le) * 40.0);\n" \
    "    float wr = 1.0 / (1.0 + abs(luma(r) - le) * 40.0);\n" \
    "    float wh = 1.0 / (1.0 + abs(luma(h) - le) * 40.0);\n" \
    "    vec3 avg = (b * wb + l * wl + r * wr + h * wh) / max(wb + wl + wr + wh, 0.0001);\n" \
    "    return mix(e, avg, clamp(amount, 0.0, 1.0));\n" \
    "}\n" \
    "vec3 bc_sharpen(vec3 e, vec3 b, vec3 l, vec3 r, vec3 h, float amount) {\n" \
    "    float le = luma(e);\n" \
    "    float lb = luma(b), ll = luma(l), lr = luma(r), lh = luma(h);\n" \
    "    float blur = (lb + ll + lr + lh) * 0.25;\n" \
    "    float mn = min(le, min(min(lb, lh), min(ll, lr)));\n" \
    "    float mx = max(le, max(max(lb, lh), max(ll, lr)));\n" \
    "    float ln = clamp(le + (le - blur) * amount, mn, mx);\n" \
    "    return clamp(e + vec3(ln - le), 0.0, 1.0);\n" \
    "}\n" \
    "vec3 bc_rcas(vec3 e, vec3 b, vec3 l, vec3 r, vec3 h, float amount) {\n" \
    "    float le = luma(e), lb = luma(b), ll = luma(l), lr = luma(r), lh = luma(h);\n" \
    "    float mn = min(le, min(min(lb, lh), min(ll, lr)));\n" \
    "    float mx = max(le, max(max(lb, lh), max(ll, lr)));\n" \
    "    float amp = clamp(min(mn, 1.0 - mx) / max(mx, 0.001), 0.0, 1.0);\n" \
    "    float w = -sqrt(amp) * (0.20 * amount);\n" \
    "    float diff = (lb + ll + lr + lh - 4.0 * le) * w / (1.0 + 4.0 * w);\n" \
    "    return clamp(e + vec3(diff * 2.0), 0.0, 1.0);\n" \
    "}\n"

#define BC_GRADE_GLSL \
    "vec3 bc_grade(vec3 e, vec4 g, vec4 x) {\n" \
    "    if (x.y > 0.5) {\n" \
    "        e = clamp((e - vec3(0.062745098)) * 1.164383562, 0.0, 1.0);\n" \
    "    }\n" \
    "    if (g.z > 0.0001) {\n" \
    "        float bp = g.z;\n" \
    "        e = clamp((e - vec3(bp)) / (1.0 - bp), 0.0, 1.0);\n" \
    "    }\n" \
    "    if (abs(g.x) > 0.001) {\n" \
    "        vec3 sc = e * e * (3.0 - 2.0 * e);\n" \
    "        e = clamp(mix(e, sc, g.x), 0.0, 1.0);\n" \
    "    }\n" \
    "    if (abs(g.y) > 0.001) {\n" \
    "        float mx = max(e.r, max(e.g, e.b));\n" \
    "        float mn = min(e.r, min(e.g, e.b));\n" \
    "        float sat = mx - mn;\n" \
    "        float lv = luma(e);\n" \
    "        e = clamp(mix(vec3(lv), e, 1.0 + g.y * (1.0 - sat)), 0.0, 1.0);\n" \
    "    }\n" \
    "    return e;\n" \
    "}\n"

/* VP1 passe 1 : remap fisheye + mode de reconstruction (stock/sharp/easu/bicubic) + debruitage */
static const char *GLSL_LUT_ENHANCED_NTSC =
    "precision mediump float;\n"
    "varying vec2 v_texCoord;\n"
    "uniform sampler2D s_texture;\n"
    "uniform sampler2D s4_lut;\n"
    "uniform vec2 u_bc_texel;\n"
    "uniform float u_bc_mode;\n"
    "uniform vec4 u_bc_extra;\n"
    "uniform float u_bc_split_x;\n"
    BC_SAMPLING_FUNCS(s_texture)
    "void main() {\n"
    "    vec4 texLut = texture2D(s4_lut, v_texCoord);\n"
    "    if (texLut.r > 0.996 && texLut.g > 0.996 && texLut.b > 0.996 && texLut.a > 0.996) {\n"
    "        gl_FragColor = vec4(0.0, 0.0, 0.0, 1.0);\n"
    "        return;\n"
    "    }\n"
    "    vec2 texMap;\n"
    "    texMap.x = (texLut.r * 0.012470657 + texLut.g * 3.192488263);\n"
    "    texMap.y = (texLut.b * 0.016636221 + texLut.a * 4.258872651);\n"
    "    vec2 d = (u_bc_texel.x > 0.0) ? u_bc_texel : vec2(1.0/640.0, 1.0/480.0);\n"
    "    bool split_left = (u_bc_split_x > 0.0 && gl_FragCoord.x < u_bc_split_x);\n"
    "    vec3 e;\n"
    "    if (split_left) {\n"
    "        e = texture2D(s_texture, texMap).rgb;\n"
    "    } else {\n"
    "        if (u_bc_mode > 2.5) e = sample_bicubic(texMap, d);\n"
    "        else if (u_bc_mode > 1.5) e = sample_easu(texMap, d);\n"
    "        else e = texture2D(s_texture, texMap).rgb;\n"
    "        bool is_sharp = (u_bc_mode > 0.5 && u_bc_mode < 1.5);\n"
    "        if (u_bc_extra.x > 0.001 || is_sharp) {\n"
    "            vec3 b = texture2D(s_texture, texMap + vec2(0.0, -d.y)).rgb;\n"
    "            vec3 l = texture2D(s_texture, texMap + vec2(-d.x, 0.0)).rgb;\n"
    "            vec3 r = texture2D(s_texture, texMap + vec2( d.x, 0.0)).rgb;\n"
    "            vec3 h = texture2D(s_texture, texMap + vec2(0.0,  d.y)).rgb;\n"
    "            if (u_bc_extra.x > 0.001) e = bc_denoise(e, b, l, r, h, u_bc_extra.x);\n"
    "            if (is_sharp) e = bc_sharpen(e, b, l, r, h, 0.65);\n"
    "        }\n"
    "    }\n"
    "    gl_FragColor = vec4(e, 1.0);\n"
    "}\n";

/* PAL s4_lut coefficients */
static const char *GLSL_LUT_ENHANCED_PAL =
    "precision mediump float;\n"
    "varying vec2 v_texCoord;\n"
    "uniform sampler2D s_texture;\n"
    "uniform sampler2D s4_lut;\n"
    "uniform vec2 u_bc_texel;\n"
    "uniform float u_bc_mode;\n"
    "uniform vec4 u_bc_extra;\n"
    "uniform float u_bc_split_x;\n"
    BC_SAMPLING_FUNCS(s_texture)
    "void main() {\n"
    "    vec4 texLut = texture2D(s4_lut, v_texCoord);\n"
    "    if (texLut.r > 0.996 && texLut.g > 0.996 && texLut.b > 0.996 && texLut.a > 0.996) {\n"
    "        gl_FragColor = vec4(0.0, 0.0, 0.0, 1.0);\n"
    "        return;\n"
    "    }\n"
    "    vec2 texMap;\n"
    "    texMap.x = (texLut.r * 0.011335349 + texLut.g * 2.901849218);\n"
    "    texMap.y = (texLut.b * 0.013858696 + texLut.a * 3.547826087);\n"
    "    vec2 d = (u_bc_texel.x > 0.0) ? u_bc_texel : vec2(1.0/704.0, 1.0/576.0);\n"
    "    bool split_left = (u_bc_split_x > 0.0 && gl_FragCoord.x < u_bc_split_x);\n"
    "    vec3 e;\n"
    "    if (split_left) {\n"
    "        e = texture2D(s_texture, texMap).rgb;\n"
    "    } else {\n"
    "        if (u_bc_mode > 2.5) e = sample_bicubic(texMap, d);\n"
    "        else if (u_bc_mode > 1.5) e = sample_easu(texMap, d);\n"
    "        else e = texture2D(s_texture, texMap).rgb;\n"
    "        bool is_sharp = (u_bc_mode > 0.5 && u_bc_mode < 1.5);\n"
    "        if (u_bc_extra.x > 0.001 || is_sharp) {\n"
    "            vec3 b = texture2D(s_texture, texMap + vec2(0.0, -d.y)).rgb;\n"
    "            vec3 l = texture2D(s_texture, texMap + vec2(-d.x, 0.0)).rgb;\n"
    "            vec3 r = texture2D(s_texture, texMap + vec2( d.x, 0.0)).rgb;\n"
    "            vec3 h = texture2D(s_texture, texMap + vec2(0.0,  d.y)).rgb;\n"
    "            if (u_bc_extra.x > 0.001) e = bc_denoise(e, b, l, r, h, u_bc_extra.x);\n"
    "            if (is_sharp) e = bc_sharpen(e, b, l, r, h, 0.65);\n"
    "        }\n"
    "    }\n"
    "    gl_FragColor = vec4(e, 1.0);\n"
    "}\n";

static const char *GLSL_FADE_CAS =
    "precision mediump float;\n"
    "varying vec2 v_texCoord;\n"
    "uniform float fade_factor;\n"
    "uniform sampler2D s_texture;\n"
    "uniform vec2 u_bc_texel;\n"
    "uniform float u_bc_rcas;\n"
    "uniform vec4 u_bc_grade;\n"
    "uniform vec4 u_bc_extra;\n"
    BC_SAMPLING_FUNCS(s_texture)
    BC_GRADE_GLSL
    "void main() {\n"
    "    vec4 vColor = texture2D(s_texture, v_texCoord);\n"
    "    if (u_bc_grade.w > 0.5) {\n"
    "        if (abs(gl_FragCoord.x - 450.0) < 1.5) { gl_FragColor = vec4(1.0, 0.85, 0.2, vColor.a * fade_factor); return; }\n"
    "        if (gl_FragCoord.x < 450.0) { gl_FragColor = vec4(vColor.rgb, vColor.a * fade_factor); return; }\n"
    "    }\n"
    "    vec3 e = vColor.rgb;\n"
    "    if (u_bc_rcas > 0.001 && u_bc_texel.x > 0.0) {\n"
    "        vec3 b = texture2D(s_texture, v_texCoord + vec2(0.0, -u_bc_texel.y)).rgb;\n"
    "        vec3 l = texture2D(s_texture, v_texCoord + vec2(-u_bc_texel.x, 0.0)).rgb;\n"
    "        vec3 r = texture2D(s_texture, v_texCoord + vec2( u_bc_texel.x, 0.0)).rgb;\n"
    "        vec3 h = texture2D(s_texture, v_texCoord + vec2(0.0,  u_bc_texel.y)).rgb;\n"
    "        e = bc_rcas(e, b, l, r, h, u_bc_rcas);\n"
    "    }\n"
    "    e = bc_grade(e, u_bc_grade, u_bc_extra);\n"
    "    gl_FragColor = vec4(e, vColor.a * fade_factor);\n"
    "}\n";

/* Shaders VisioPark 2 (libVP2.so / libxsg.so -> glShaderBinary / glProgramBinaryOES) */
static const char *GLSL_VP2_VERT =
    "attribute vec4 a_vertex;\n"
    "attribute vec2 a_texCoord;\n"
    "uniform mat4 u_modelViewProjectionMatrix;\n"
    "varying vec2 v_texCoord;\n"
    "void main() {\n"
    "    v_texCoord = a_texCoord;\n"
    "    gl_Position = u_modelViewProjectionMatrix * a_vertex;\n"
    "}\n";

/* VP2 Fragment : u_bc_mode (0=stock, 1=sharp, 2=easu, 3=bicubic) + rcas + grade + debruitage */
static const char *GLSL_VP2_FRAG =
    "precision mediump float;\n"
    "varying vec2 v_texCoord;\n"
    "uniform sampler2D u_texture;\n"
    "uniform vec2 u_textureSize;\n"
    "uniform float u_bc_rcas;\n"
    "uniform float u_bc_mode;\n"
    "uniform vec4 u_bc_grade;\n"
    "uniform vec4 u_bc_extra;\n"
    BC_SAMPLING_FUNCS(u_texture)
    BC_GRADE_GLSL
    "void main() {\n"
    "    vec4 vColor = texture2D(u_texture, v_texCoord);\n"
    "    if (u_bc_grade.w > 0.5) {\n"
    "        if (abs(gl_FragCoord.x - 450.0) < 1.5) { gl_FragColor = vec4(1.0, 0.85, 0.2, vColor.a); return; }\n"
    "        if (gl_FragCoord.x < 450.0) { gl_FragColor = vColor; return; }\n"
    "    }\n"
    "    vec2 d = (u_textureSize.x > 1.0 && u_textureSize.y > 1.0)\n"
    "             ? (1.0 / u_textureSize) : vec2(1.0 / 720.0, 1.0 / 480.0);\n"
    "    vec3 e = vColor.rgb;\n"
    "    if (u_bc_mode > 2.5) {\n"
    "        e = sample_bicubic(v_texCoord, d);\n"
    "    } else if (u_bc_mode > 1.5) {\n"
    "        e = sample_easu(v_texCoord, d);\n"
    "    }\n"
    "    bool is_sharp = (u_bc_mode > 0.5 && u_bc_mode < 1.5);\n"
    "    if (u_bc_extra.x > 0.001 || is_sharp || u_bc_rcas > 0.001) {\n"
    "        vec3 b = texture2D(u_texture, v_texCoord + vec2(0.0, -d.y)).rgb;\n"
    "        vec3 l = texture2D(u_texture, v_texCoord + vec2(-d.x, 0.0)).rgb;\n"
    "        vec3 r = texture2D(u_texture, v_texCoord + vec2( d.x, 0.0)).rgb;\n"
    "        vec3 h = texture2D(u_texture, v_texCoord + vec2(0.0,  d.y)).rgb;\n"
    "        if (u_bc_extra.x > 0.001) e = bc_denoise(e, b, l, r, h, u_bc_extra.x);\n"
    "        if (is_sharp) e = bc_sharpen(e, b, l, r, h, 0.65);\n"
    "        if (u_bc_rcas > 0.001) e = bc_rcas(e, b, l, r, h, u_bc_rcas);\n"
    "    }\n"
    "    e = bc_grade(e, u_bc_grade, u_bc_extra);\n"
    "    gl_FragColor = vec4(e, vColor.a);\n"
    "}\n";

static int bytes_find(const unsigned char *hay, int hlen, const char *needle) {
    int nlen = (int)strlen(needle);
    if (nlen <= 0 || hlen < nlen) return 0;
    for (int i = 0; i <= hlen - nlen; i++) {
        if (hay[i] == (unsigned char)needle[0] && memcmp(hay + i, needle, (size_t)nlen) == 0)
            return 1;
    }
    return 0;
}

/* ---- Hooks OpenGL ES 2.0 ------------------------------------------------ */

void glActiveTexture(GLenum texture) {
    init_gl_syms();
    lock_acquire();
    if (texture >= GL_TEXTURE0 && texture < GL_TEXTURE0 + 16) {
        g_active_unit = texture - GL_TEXTURE0;
    }
    lock_release();
    real_glActiveTexture(texture);
}

void glBindTexture(GLenum target, GLuint texture) {
    init_gl_syms();
    if (target == GL_TEXTURE_2D) {
        lock_acquire();
        g_bound_tex[g_active_unit] = texture;
        lock_release();
    }
    real_glBindTexture(target, texture);
}

void glDeleteTextures(GLsizei n, const GLuint *textures) {
    init_gl_syms();
    if (textures && n > 0) {
        lock_acquire();
        for (GLsizei i = 0; i < n; i++) {
            TexInfo *t = find_tex(textures[i], 0);
            if (t) memset(t, 0, sizeof(*t));
        }
        lock_release();
    }
    real_glDeleteTextures(n, textures);
}

void glTexDirectVIVMap(GLenum target, GLsizei width, GLsizei height, GLenum format,
                       GLvoid **logical, const GLuint *physical) {
    static int viv_logged = 0;
    init_gl_syms();
    if (target == GL_TEXTURE_2D) {
        lock_acquire();
        TexInfo *t = find_tex(g_bound_tex[g_active_unit], 1);
        if (t) {
            t->orig_w = width;
            t->orig_h = height;
            t->cur_w  = width;
            t->cur_h  = height;
            t->scaled = 0;
        }
        if (viv_logged < 3) {
            viv_logged++;
            log_msg("viv_map: tex %u %dx%d fmt=%#x", g_bound_tex[g_active_unit], width, height, format);
        }
        lock_release();
    }
    if (real_glTexDirectVIVMap)
        real_glTexDirectVIVMap(target, width, height, format, logical, physical);
}

void glTexImage2D(GLenum target, GLint level, GLint internalformat,
                  GLsizei width, GLsizei height, GLint border,
                  GLenum format, GLenum type, const void *pixels) {
    init_gl_syms();
    GLsizei out_w = width;
    GLsizei out_h = height;

    if (target == GL_TEXTURE_2D && level == 0) {
        int is_vp = caller_is_visiopark(__builtin_return_address(0));
        lock_acquire();
        TexInfo *t = find_tex(g_bound_tex[g_active_unit], 1);
        if (t) {
            t->orig_w = width;
            t->orig_h = height;
            t->scaled = 0;
            /*
             * En stock, libvpcore cree les FBO des vues avec pixels == NULL
             * a l'echelle 1x (ex: 512x390 standard, 512x288 vue zoomee,
             * 208x390 / 200x390 / 195x390 panneaux).
             * Avec hires=1, on passe a l'echelle de la dalle WHD (x1.6).
             * La vue zoomee 512x288 est etiree verticalement par le firmware
             * pour remplir la zone principale 819x624 : il faut donc normaliser
             * les FBO principaux sur la base 512x390 avant scale, sinon
             * 512x288 -> 819x461 et la vue n'occupe que ~74% de la hauteur.
             */
            if (g_cfg.hires && is_vp && pixels == NULL &&
                width >= 128 && width <= 640 && height >= 128 && height <= 480) {
                if (width >= VP1_MAIN_MIN_W) {
                    int non_standard_aspect =
                        (height > (int)VP1_MAIN_BASE_H + 8) ||
                        (height < (int)VP1_MAIN_BASE_H - 8);
                    if (non_standard_aspect && !g_cfg.hires_zoom) {
                        /* Vue zoomee 512x288 par ex. : on garde le FBO natif
                         * (comme hires=0 pour cette vue) pour eviter la surcharge
                         * GPU et les artefacts de mise a l'echelle. */
                        out_w = width;
                        out_h = height;
                        t->scaled = 0;
                        log_msg("hires: tex %u %dx%d kept native (non-standard main aspect, hires_zoom=0)",
                                t->id, width, height);
                    } else {
                        out_w = (GLsizei)round_pos(VP1_MAIN_BASE_W * g_cfg.scale);
                        out_h = (GLsizei)round_pos(VP1_MAIN_BASE_H * g_cfg.scale);
                        t->scaled = 1;
                        log_msg("hires: tex %u %dx%d -> %dx%d", t->id, width, height, out_w, out_h);
                    }
                } else {
                    out_w = (GLsizei)round_pos((float)width * g_cfg.scale);
                    out_h = (GLsizei)round_pos((float)height * g_cfg.scale);
                    t->scaled = 1;
                    log_msg("hires: tex %u %dx%d -> %dx%d", t->id, width, height, out_w, out_h);
                }
            }
            t->cur_w = out_w;
            t->cur_h = out_h;
        }
        lock_release();
    }

    real_glTexImage2D(target, level, internalformat, out_w, out_h, border, format, type, pixels);
}

void glBindFramebuffer(GLenum target, GLuint framebuffer) {
    init_gl_syms();
    if (target == GL_FRAMEBUFFER) {
        lock_acquire();
        g_bound_fbo = framebuffer;
        lock_release();
    }
    real_glBindFramebuffer(target, framebuffer);
}

void glFramebufferTexture2D(GLenum target, GLenum attachment, GLenum textarget,
                            GLuint texture, GLint level) {
    init_gl_syms();
    if (target == GL_FRAMEBUFFER && attachment == GL_COLOR_ATTACHMENT0 && g_bound_fbo != 0) {
        lock_acquire();
        FboInfo *f = find_fbo(g_bound_fbo, 1);
        if (f) f->tex_id = texture;
        lock_release();
    }
    real_glFramebufferTexture2D(target, attachment, textarget, texture, level);
}

void glDeleteFramebuffers(GLsizei n, const GLuint *framebuffers) {
    init_gl_syms();
    if (framebuffers && n > 0) {
        lock_acquire();
        for (GLsizei i = 0; i < n; i++) {
            FboInfo *f = find_fbo(framebuffers[i], 0);
            if (f) memset(f, 0, sizeof(*f));
        }
        lock_release();
    }
    real_glDeleteFramebuffers(n, framebuffers);
}

void glViewport(GLint x, GLint y, GLsizei width, GLsizei height) {
    init_gl_syms();
    if (g_bound_fbo != 0 && g_cfg.hires) {
        lock_acquire();
        FboInfo *f = find_fbo(g_bound_fbo, 0);
        TexInfo *t = f ? find_tex(f->tex_id, 0) : NULL;
        if (t && t->scaled && t->orig_w > 0 && t->orig_h > 0) {
            float sx = (float)t->cur_w / (float)t->orig_w;
            float sy = (float)t->cur_h / (float)t->orig_h;
            x      = (GLint)round_pos((float)x * sx);
            y      = (GLint)round_pos((float)y * sy);
            width  = (GLsizei)round_pos((float)width * sx);
            height = (GLsizei)round_pos((float)height * sy);
        }
        lock_release();
    }
    real_glViewport(x, y, width, height);
}

void glScissor(GLint x, GLint y, GLsizei width, GLsizei height) {
    init_gl_syms();
    if (g_bound_fbo != 0 && g_cfg.hires) {
        lock_acquire();
        FboInfo *f = find_fbo(g_bound_fbo, 0);
        TexInfo *t = f ? find_tex(f->tex_id, 0) : NULL;
        if (t && t->scaled && t->orig_w > 0 && t->orig_h > 0) {
            float sx = (float)t->cur_w / (float)t->orig_w;
            float sy = (float)t->cur_h / (float)t->orig_h;
            x      = (GLint)round_pos((float)x * sx);
            y      = (GLint)round_pos((float)y * sy);
            width  = (GLsizei)round_pos((float)width * sx);
            height = (GLsizei)round_pos((float)height * sy);
        }
        lock_release();
    }
    real_glScissor(x, y, width, height);
}

static int needs_grade_shader(void) {
    return (g_cfg.rcas > 0 || g_cfg.contrast != 0 || g_cfg.vibrance != 0 ||
            g_cfg.black > 0 || g_cfg.denoise > 0 || g_cfg.range || g_cfg.split);
}

void glShaderSource(GLuint shader, GLsizei count, const GLchar *const *string, const GLint *length) {
    init_gl_syms();
    if (g_cfg.shader == SHADER_STOCK && !needs_grade_shader()) {
        real_glShaderSource(shader, count, string, length);
        return;
    }

    /* Concatener la source pour inspection */
    size_t total = 0;
    for (GLsizei i = 0; i < count; i++) {
        if (!string[i]) continue;
        total += (length && length[i] >= 0) ? (size_t)length[i] : strlen(string[i]);
    }
    char *buf = (char *)malloc(total + 1);
    if (!buf) {
        real_glShaderSource(shader, count, string, length);
        return;
    }
    size_t pos = 0;
    for (GLsizei i = 0; i < count; i++) {
        if (!string[i]) continue;
        size_t len = (length && length[i] >= 0) ? (size_t)length[i] : strlen(string[i]);
        memcpy(buf + pos, string[i], len);
        pos += len;
    }
    buf[pos] = '\0';

    const char *replacement = NULL;
    ShdKind kind = SHD_NONE;

    if ((g_cfg.shader != SHADER_STOCK || g_cfg.denoise > 0) &&
        strstr(buf, "s4_lut") && strstr(buf, "texMap")) {
        kind = SHD_LUT;
        if (strstr(buf, "2.901849")) {
            replacement = GLSL_LUT_ENHANCED_PAL;
            log_msg("shader %u: s4_lut PAL -> enhanced (mode=%d denoise=%d)", shader, (int)g_cfg.shader, g_cfg.denoise);
        } else {
            replacement = GLSL_LUT_ENHANCED_NTSC;
            log_msg("shader %u: s4_lut NTSC -> enhanced (mode=%d denoise=%d)", shader, (int)g_cfg.shader, g_cfg.denoise);
        }
    } else if (needs_grade_shader() && strstr(buf, "fade_factor") && strstr(buf, "s_texture")) {
        kind = SHD_FADE;
        replacement = GLSL_FADE_CAS;
        log_msg("shader %u: fade_factor -> Luma CAS+Grade (rcas=%d c=%d v=%d b=%d range=%d)",
                shader, g_cfg.rcas, g_cfg.contrast, g_cfg.vibrance, g_cfg.black, g_cfg.range);
    }

    if (kind != SHD_NONE) {
        lock_acquire();
        ShdInfo *s = find_shd(shader, 1);
        if (s) s->kind = kind;
        lock_release();
    }

    if (replacement) {
        real_glShaderSource(shader, 1, &replacement, NULL);
    } else {
        real_glShaderSource(shader, count, string, length);
    }
    free(buf);
}

void glShaderBinary(GLsizei count, const GLuint *shaders, GLenum binaryformat,
                    const void *binary, GLsizei length) {
    init_gl_syms();
    log_msg("glShaderBinary: count=%d shd=%u fmt=%#x len=%d",
            count, (shaders && count > 0) ? shaders[0] : 0, binaryformat, length);
    if ((g_cfg.shader != SHADER_STOCK || needs_grade_shader()) && count == 1 && shaders && binary && length > 16 &&
        real_glShaderSource && real_glCompileShader) {
        const unsigned char *b = (const unsigned char *)binary;
        if (bytes_find(b, (int)length, "u_modelViewProjectionMatrix") ||
            bytes_find(b, (int)length, "a_vertex")) {
            log_msg("vp2 binary vert shader %u -> GLSL_VP2_VERT", shaders[0]);
            real_glShaderSource(shaders[0], 1, &GLSL_VP2_VERT, NULL);
            real_glCompileShader(shaders[0]);
            return;
        }
        if (bytes_find(b, (int)length, "v_texCoord") &&
            bytes_find(b, (int)length, "u_texture")) {
            log_msg("vp2 binary frag shader %u -> GLSL_VP2_FRAG (shader=%d rcas=%d)",
                    shaders[0], (int)g_cfg.shader, g_cfg.rcas);
            lock_acquire();
            ShdInfo *s = find_shd(shaders[0], 1);
            if (s) s->kind = SHD_VP2;
            lock_release();
            real_glShaderSource(shaders[0], 1, &GLSL_VP2_FRAG, NULL);
            real_glCompileShader(shaders[0]);
            return;
        }
    }
    if (real_glShaderBinary)
        real_glShaderBinary(count, shaders, binaryformat, binary, length);
}

void glProgramBinaryOES(GLuint program, GLenum binaryFormat, const void *binary, GLsizei length) {
    init_gl_syms();
    log_msg("glProgramBinaryOES: prog=%u fmt=%#x len=%d", program, binaryFormat, length);
    if ((g_cfg.shader != SHADER_STOCK || needs_grade_shader()) && binary && length > 16 &&
        real_glCreateShader && real_glShaderSource && real_glCompileShader &&
        real_glAttachShader && real_glLinkProgram) {
        const unsigned char *b = (const unsigned char *)binary;
        if (bytes_find(b, (int)length, "u_texture") && bytes_find(b, (int)length, "v_texCoord")) {
            GLuint vs = real_glCreateShader(0x8B31 /* GL_VERTEX_SHADER */);
            GLuint fs = real_glCreateShader(0x8B30 /* GL_FRAGMENT_SHADER */);
            real_glShaderSource(vs, 1, &GLSL_VP2_VERT, NULL);
            real_glCompileShader(vs);
            real_glShaderSource(fs, 1, &GLSL_VP2_FRAG, NULL);
            real_glCompileShader(fs);
            real_glAttachShader(program, vs);
            real_glAttachShader(program, fs);
            real_glLinkProgram(program);
            real_glDeleteShader(vs);
            real_glDeleteShader(fs);
            lock_acquire();
            PrgInfo *p = find_prg(program, 1);
            if (p) {
                p->kind = SHD_VP2;
                p->loc_texel = -1;
                p->loc_rcas = real_glGetUniformLocation(program, "u_bc_rcas");
                p->loc_mode = real_glGetUniformLocation(program, "u_bc_mode");
                p->loc_grade = real_glGetUniformLocation(program, "u_bc_grade");
                p->loc_extra = real_glGetUniformLocation(program, "u_bc_extra");
                p->loc_split = real_glGetUniformLocation(program, "u_bc_split_x");
                p->loc_sampler = real_glGetUniformLocation(program, "u_texture");
                log_msg("vp2 program %u replaced (shader=%d rcas=%d c=%d v=%d b=%d denoise=%d range=%d split=%d)",
                        program, (int)g_cfg.shader, g_cfg.rcas, g_cfg.contrast, g_cfg.vibrance,
                        g_cfg.black, g_cfg.denoise, g_cfg.range, g_cfg.split);
            }
            lock_release();
            return;
        }
    }
    if (real_glProgramBinaryOES)
        real_glProgramBinaryOES(program, binaryFormat, binary, length);
}

void glDeleteShader(GLuint shader) {
    init_gl_syms();
    lock_acquire();
    ShdInfo *s = find_shd(shader, 0);
    if (s) memset(s, 0, sizeof(*s));
    lock_release();
    real_glDeleteShader(shader);
}

void glAttachShader(GLuint program, GLuint shader) {
    init_gl_syms();
    lock_acquire();
    ShdInfo *s = find_shd(shader, 0);
    if (s && s->kind != SHD_NONE) {
        PrgInfo *p = find_prg(program, 1);
        if (p) p->kind = s->kind;
    }
    lock_release();
    real_glAttachShader(program, shader);
}

void glCompileShader(GLuint shader) {
    init_gl_syms();
    real_glCompileShader(shader);
    if (real_glGetShaderiv) {
        GLint ok = 0;
        real_glGetShaderiv(shader, GL_COMPILE_STATUS, &ok);
        if (!ok) {
            char info[512];
            info[0] = '\0';
            if (real_glGetShaderInfoLog) {
                GLsizei n = 0;
                real_glGetShaderInfoLog(shader, (GLsizei)(sizeof(info) - 1), &n, info);
                info[sizeof(info) - 1] = '\0';
            }
            log_msg("glCompileShader FAILED shader=%u: %s", shader, info);
        }
    }
}

void glLinkProgram(GLuint program) {
    init_gl_syms();
    real_glLinkProgram(program);
    if (real_glGetProgramiv) {
        GLint ok = 0;
        real_glGetProgramiv(program, GL_LINK_STATUS, &ok);
        if (!ok) {
            char info[512];
            info[0] = '\0';
            if (real_glGetProgramInfoLog) {
                GLsizei n = 0;
                real_glGetProgramInfoLog(program, (GLsizei)(sizeof(info) - 1), &n, info);
                info[sizeof(info) - 1] = '\0';
            }
            log_msg("glLinkProgram FAILED program=%u: %s", program, info);
        }
    }
    lock_acquire();
    PrgInfo *p = find_prg(program, 0);
    if (p && p->kind != SHD_NONE) {
        p->loc_texel = real_glGetUniformLocation(program, "u_bc_texel");
        p->loc_split = real_glGetUniformLocation(program, "u_bc_split_x");
        p->loc_rcas  = real_glGetUniformLocation(program, "u_bc_rcas");
        p->loc_mode  = real_glGetUniformLocation(program, "u_bc_mode");
        p->loc_grade = real_glGetUniformLocation(program, "u_bc_grade");
        p->loc_extra = real_glGetUniformLocation(program, "u_bc_extra");
        p->loc_sampler = real_glGetUniformLocation(program, "s_texture");
        if (p->loc_sampler < 0)
            p->loc_sampler = real_glGetUniformLocation(program, "u_texture");
        log_msg("program %u linked (kind=%d loc_texel=%d loc_rcas=%d loc_mode=%d loc_grade=%d loc_extra=%d loc_split=%d)",
                program, (int)p->kind, p->loc_texel, p->loc_rcas, p->loc_mode, p->loc_grade, p->loc_extra, p->loc_split);
    }
    lock_release();
}

/* Met a jour les uniforms dependant de la texture/FBO courants, au draw. */
static void apply_dynamic_uniforms_locked(void) {
    PrgInfo *p = find_prg(g_cur_prog, 0);
    if (!p || p->kind == SHD_NONE) return;

    if (p->loc_texel >= 0 && real_glUniform2f) {
        int unit = 0;
        if (p->loc_sampler >= 0 && real_glGetUniformiv) {
            GLint u = 0;
            real_glGetUniformiv(g_cur_prog, p->loc_sampler, &u);
            if (u >= 0 && u < 16) unit = (int)u;
        }
        TexInfo *t = find_tex(g_bound_tex[unit], 0);
        if (t && t->cur_w > 0 && t->cur_h > 0) {
            real_glUniform2f(p->loc_texel, 1.0f / (GLfloat)t->cur_w, 1.0f / (GLfloat)t->cur_h);
        }
    }
    if (p->loc_split >= 0 && real_glUniform1f) {
        GLfloat sx = 0.0f;
        if (g_cfg.split) {
            int w = 0;
            if (g_bound_fbo == 0) {
                w = 9999; /* cible ecran : le split x=450 s'applique */
            } else {
                FboInfo *f = find_fbo(g_bound_fbo, 0);
                TexInfo *t = f ? find_tex(f->tex_id, 0) : NULL;
                if (t) w = t->cur_w > 0 ? t->cur_w : t->orig_w;
            }
            /* La vue principale fait >= 512 px de large ; le panneau 360 ~200-333 px. */
            if (w >= 500) sx = 450.0f;
        }
        real_glUniform1f(p->loc_split, sx);
    }
}

void glUseProgram(GLuint program) {
    init_gl_syms();
    real_glUseProgram(program);
    lock_acquire();
    g_cur_prog = program;
    PrgInfo *p = find_prg(program, 0);
    if (p && p->kind != SHD_NONE) {
        if (p->loc_rcas >= 0 && real_glUniform1f) {
            real_glUniform1f(p->loc_rcas, (GLfloat)g_cfg.rcas / 100.0f);
        }
        if (p->loc_mode >= 0 && real_glUniform1f) {
            real_glUniform1f(p->loc_mode, (GLfloat)g_cfg.shader);
        }
        if (p->loc_grade >= 0 && real_glUniform4f) {
            real_glUniform4f(p->loc_grade,
                             (GLfloat)g_cfg.contrast / 100.0f,
                             (GLfloat)g_cfg.vibrance / 100.0f,
                             (GLfloat)g_cfg.black * 0.004f,
                             (GLfloat)g_cfg.split);
        }
        if (p->loc_extra >= 0 && real_glUniform4f) {
            real_glUniform4f(p->loc_extra,
                             (GLfloat)g_cfg.denoise / 100.0f,
                             (GLfloat)g_cfg.range,
                             0.0f,
                             0.0f);
        }
        apply_dynamic_uniforms_locked();
    }
    lock_release();
}

void glDrawArrays(GLenum mode, GLint first, GLsizei count) {
    init_gl_syms();
    lock_acquire();
    apply_dynamic_uniforms_locked();
    lock_release();
    if (real_glDrawArrays) real_glDrawArrays(mode, first, count);
}

void glDrawElements(GLenum mode, GLsizei count, GLenum type, const void *indices) {
    init_gl_syms();
    lock_acquire();
    apply_dynamic_uniforms_locked();
    lock_release();
    if (real_glDrawElements) real_glDrawElements(mode, count, type, indices);
}

void glDeleteProgram(GLuint program) {
    init_gl_syms();
    lock_acquire();
    PrgInfo *p = find_prg(program, 0);
    if (p) memset(p, 0, sizeof(*p));
    lock_release();
    real_glDeleteProgram(program);
}

/* ---- Hooks Machine a Etats VisioPark (libvpsm) : maintien vue 360 ------ */

typedef int (*pfn_eng_VPSM_Step)(const unsigned char *in, unsigned int *out);

static pfn_eng_VPSM_Step real_eng_VPSM_Step = NULL;

static void *resolve_vpsm(const char *name) {
    void *p = dlsym(RTLD_NEXT, name);
    if (p) return p;
    const char *libs[] = { "libvpsm.so", "libvpsm_g2N.so", "libvpsm_g1N.so", "libvpsm_g2P.so", "libvpsm_g1P.so" };
    for (int i = 0; i < 5; i++) {
        void *h = dlopen(libs[i], RTLD_LAZY | RTLD_NOLOAD);
        if (h) {
            p = dlsym(h, name);
            if (p) return p;
        }
    }
    return NULL;
}

int eng_VPSM_Step(const unsigned char *in, unsigned int *out) {
    if (!real_eng_VPSM_Step)
        real_eng_VPSM_Step = (pfn_eng_VPSM_Step)resolve_vpsm("eng_VPSM_Step");

    int rc = real_eng_VPSM_Step ? real_eng_VPSM_Step(in, out) : 1;
    if (rc == 0 && in && out && g_cfg.keep_360) {
        unsigned int speed = *(const unsigned short *)(in + 0);
        unsigned int view  = out[0];
        unsigned int rst   = out[3]; /* [r4 + 0x0c] verifie par libVP1.so */
        /* Si la camera est active (view != 0) et le vehicule immobile, bloque le reset par timeout */
        if (rst == 1 && speed == 0 && view != 0) {
            out[3] = 0;
            log_msg("vpsm_step: reset 360 bloque a l'arret (view=%u)", view);
        }
    }
    return rc;
}

/* ---- Hook Desentrelacement IPU i.MX6 (libVP1.so & libVP2.so) ----------- */

typedef int (*pfn_initIPU)(void *self);
static pfn_initIPU real_initIPU = NULL;

int _ZN2vf10components15CCaptureVFLBase7initIPUEv(void *self) {
    if (!real_initIPU) {
        real_initIPU = (pfn_initIPU)dlsym(RTLD_NEXT, "_ZN2vf10components15CCaptureVFLBase7initIPUEv");
        if (!real_initIPU) {
            const char *libs[] = { "libVP2.so", "libVP1.so" };
            for (int i = 0; i < 2 && !real_initIPU; i++) {
                void *h = dlopen(libs[i], RTLD_LAZY | RTLD_NOLOAD);
                if (h) real_initIPU = (pfn_initIPU)dlsym(h, "_ZN2vf10components15CCaptureVFLBase7initIPUEv");
            }
        }
    }
    if (self) {
        int *mode_ptr = (int *)((unsigned char *)self + 0x188);
        int orig = *mode_ptr;
        if (g_cfg.deinterlace >= 0 && g_cfg.deinterlace <= 3) {
            *mode_ptr = g_cfg.deinterlace;
            log_msg("ipu_init: deinterlace %d -> %d (0=off 1=medium 2=low 3=high)", orig, g_cfg.deinterlace);
        } else {
            log_msg("ipu_init: deinterlace stock=%d (0=off 1=medium 2=low 3=high)", orig);
        }
    }
    return real_initIPU ? real_initIPU(self) : 0;
}
