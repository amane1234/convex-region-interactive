/* 인터랙티브: 볼록 영역 넓이
 * 좌표: 중앙 칸 c = (0,0), x 동쪽(+), y 남쪽(+). R = 테두리 포함 영역 (41x41 안).
 *
 * [도구 1] 처음 토큰으로 d^k: c 의 행/열 끝을 이분 탐색.
 * [도구 2] 칸 q 의 토큰 수: Q(P+경로) - Q(P+경로의 마지막 글자 뺀 것).
 *          경로 = q 에서 c 까지 곧은 구간들. 꺾이는 칸마다 "같은 방향 다음 칸"이 R 안이면
 *          (그 칸에서 막혀 쌓이는 묶음이 없으므로) 마지막 걸음에 들어가는 토큰 = P 직후 q 의 토큰.
 * [도구 3] 줄 묶음: w^40 → 행마다 서쪽 끝에 모임, e^m 으로 옮겨 q 에 오는 m 을 찾으면 서쪽 끝 = q.x - m.
 *          동쪽 끝은 e^40 w^m.
 * 1단계: c 의 열과 만나는 행들 (곧은 경로, 예측으로 시험 1회 = 질의 1번).
 * 2단계: 위·아래로 한 행씩 넓히기. 행 y 가 전부 테두리면 끝. 아니면 행 y 의 원래 영역 칸 (x0,y) 를
 *        찾고, 다음 행 묶음이 (x0, y±1) 에 오는 m 을 (x0,y) 를 거쳐 c 로 가는 경로로 셈.
 * 자세한 설명: docs/explanation.md
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define K 40
#define OFF 45
#define G (2 * OFF + 1)
#define QLIM 1495

/* ---------- 질의 + 캐시 ---------- */
#define HSZ (1 << 16)
static char *hkey[HSZ];
static int hval[HSZ];
static int nq, out_of_budget;

static unsigned long hsh(const char *s) {
    unsigned long h = 1469598103934665603UL;
    while (*s) { h ^= (unsigned char)*s++; h *= 1099511628211UL; }
    return h;
}
static int ask(const char *w) {
    if (!*w) return 0;
    unsigned long h = hsh(w) & (HSZ - 1);
    while (hkey[h]) {
        if (!strcmp(hkey[h], w)) return hval[h];
        h = (h + 1) & (HSZ - 1);
    }
    if (nq >= QLIM || strlen(w) > 250) { out_of_budget = 1; return 0; }
    printf("? %s\n", w);
    fflush(stdout);
    int r;
    if (scanf("%d", &r) != 1 || r < 0) exit(0);
    nq++;
    size_t n = strlen(w) + 1;
    hkey[h] = (char *)malloc(n);               /* strdup 은 표준 C 가 아니라서 직접 복사 */
    memcpy(hkey[h], w, n);
    hval[h] = r;
    return r;
}

static char buf[1024];
static int len;
static void reset(void) { len = 0; buf[0] = 0; }
static void add(char ch, int cnt) { while (cnt-- > 0) buf[len++] = ch; buf[len] = 0; }
static void adds(const char *s) { while (*s) buf[len++] = *s++; buf[len] = 0; }

/* ---------- 지식: 칸 상태 0=모름 1=안 2=밖 ---------- */
static unsigned char st[G][G];                /* st[y+OFF][x+OFF] */
static int rowdone[G];
static int Lr[G], Rr[G], Tc[G], Bc[G];
#define ST(x, y) st[(y) + OFF][(x) + OFF]
static int inside(int x, int y) { return x >= -OFF && x <= OFF && y >= -OFF && y <= OFF; }
static int isin(int x, int y) { return inside(x, y) && ST(x, y) == 1; }

static void set_row(int y, int L, int R) {
    rowdone[y + OFF] = 1; Lr[y + OFF] = L; Rr[y + OFF] = R;
    for (int x = -OFF; x <= OFF; x++) ST(x, y) = (x >= L && x <= R) ? 1 : 2;
}

/* ---------- 도구 1 ---------- */
static int line_extent(char d) {
    reset(); add(d, K);
    int full = ask(buf);
    int lo = 1, hi = K;
    while (lo < hi) {
        int mid = (lo + hi) / 2;
        reset(); add(d, mid);
        if (ask(buf) == full) hi = mid; else lo = mid + 1;
    }
    return lo;
}

/* ---------- 1단계: 곧은 경로 (예측으로 시험 1회 = 질의 1번) ---------- */
typedef struct { char p1, p2, sd; int m[K + 1], s[K + 1], pile[K + 1]; } Fam;
static int A(Fam *f, int m, int d) { reset(); add(f->p1, K); add(f->p2, m); add(f->sd, d); return ask(buf); }
static int pred(Fam *f, int m, int d) {
    int v = A(f, m, 0);
    for (int j = 1; j <= d; j++)
        if (f->m[j] >= 0 && (m == f->m[j] || (f->pile[j] && m > f->m[j]))) v += f->s[j];
    return v;
}
static int E1(Fam *f, int m, int d) { return A(f, m, d) - pred(f, m, d - 1); }
static int measure1(Fam *f, int d, int g) {
    if (g < 0) g = 0;
    if (g > K) g = K;
    int found = -1, val = 0;
    for (int r = 0; r <= K && found < 0 && !out_of_budget; r++) {
        int c1 = g + r, c2 = g - r, e;
        if (c1 <= K && (e = E1(f, c1, d)) > 0) { found = c1; val = e; }
        else if (r && c2 >= 0 && (e = E1(f, c2, d)) > 0) { found = c2; val = e; }
    }
    f->pile[d] = 0;
    if (found > 0 && !out_of_budget) {
        int e = E1(f, found - 1, d);
        if (e > 0) {
            f->pile[d] = 1; found--; val = e;
            while (found > 0 && !out_of_budget && (e = E1(f, found - 1, d)) > 0) { found--; val = e; }
        }
    }
    /* 가장 작은 m 에서 찾았어도 쌓임(줄 끝 = 출발 칸)일 수 있음 → 한 칸 더 큰 m 으로 확인 */
    if (found >= 0 && !f->pile[d] && found < K && !out_of_budget) {
        f->m[d] = -1;
        if (E1(f, found + 1, d) > 0) f->pile[d] = 1;
    }
    f->m[d] = found; f->s[d] = val;
    return found < 0 ? 0 : found;
}

/* ---------- 2단계: 깨끗한 경로 (c 에서 거꾸로 한 번의 BFS) ----------
 * 상태 (칸 t, 들어온 방향 d): 거기서 c 까지 남은 최소 길이 rem[t][d].
 * t 에서 방향을 바꾸려면 "들어온 방향 다음 칸"이 R 안이어야 함 (쌓임 방지). 되돌아가기 금지. */
static const int DX[4] = {0, 0, -1, 1}, DY[4] = {-1, 1, 0, 0};
static const char DC[4] = {'n', 's', 'w', 'e'};
static int rem[G][G][4];
static signed char nxt[G][G][4];
static int qx_[G * G * 4], qy_[G * G * 4], qd_[G * G * 4];

static int can_go(int x, int y, int din, int nd) {   /* (x,y) 에 din 으로 들어와서 nd 로 나가도 되나 */
    if (nd == (din ^ 1)) return 0;
    if (nd != din && !isin(x + DX[din], y + DY[din])) return 0;
    return 1;
}
static void compute_paths(void) {
    for (int i = 0; i < G; i++) for (int j = 0; j < G; j++) for (int d = 0; d < 4; d++) rem[i][j][d] = -1;
    int h = 0, t = 0;
    for (int d = 0; d < 4; d++) { rem[OFF][OFF][d] = 0; nxt[OFF][OFF][d] = -1; qx_[t] = 0; qy_[t] = 0; qd_[t] = d; t++; }
    while (h < t) {
        int ux = qx_[h], uy = qy_[h], nd = qd_[h]; h++;     /* (u, nd): u 에 nd 방향으로 들어온 상태 */
        int tx = ux - DX[nd], ty = uy - DY[nd];             /* 이전 칸 t, 거기서 nd 로 나옴 */
        if (!isin(tx, ty) || (tx == 0 && ty == 0)) continue;
        for (int din = 0; din < 4; din++) {
            if (rem[ty + OFF][tx + OFF][din] >= 0) continue;
            if (!can_go(tx, ty, din, nd)) continue;
            rem[ty + OFF][tx + OFF][din] = rem[uy + OFF][ux + OFF][nd] + 1;
            nxt[ty + OFF][tx + OFF][din] = (signed char)nd;
            qx_[t] = tx; qy_[t] = ty; qd_[t] = din; t++;
        }
    }
}
/* 출발 칸 q 에서의 경로 길이 (없으면 -1), path 가 있으면 기록 */
static int path_from(int qx, int qy, char *path) {
    int best = -1, bd = -1;
    for (int nd = 0; nd < 4; nd++) {
        int ux = qx + DX[nd], uy = qy + DY[nd];
        if (!isin(ux, uy)) continue;
        int r = (ux == 0 && uy == 0) ? 0 : rem[uy + OFF][ux + OFF][nd];
        if (r < 0) continue;
        if (best < 0 || r + 1 < best) { best = r + 1; bd = nd; }
    }
    if (best < 0 || !path) return best;
    int x = qx, y = qy, d = bd, n = 0;
    while (1) {
        path[n++] = DC[d];
        x += DX[d]; y += DY[d];
        if (x == 0 && y == 0) break;
        d = nxt[y + OFF][x + OFF][d];
    }
    path[n] = 0;
    return best;
}

/* 묶음 p1^K p2^m 뒤 q 에 있는 토큰 수 (경로 path) */
static int E2(char p1, char p2, int m, const char *path) {
    int n = (int)strlen(path);
    reset(); add(p1, K); add(p2, m); adds(path);
    int a = ask(buf);
    buf[len - 1] = 0;
    int b = ask(buf);
    (void)n;
    return a - b;
}
/* 쌓임이 없다고 확실할 때: 찾은 m 과 그때의 토큰 수 */
static int last_val;
static int measure2n(char p1, char p2, const char *path, int g) {
    if (g < 0) g = 0;
    if (g > K) g = K;
    for (int r = 0; r <= K && !out_of_budget; r++) {
        int c1 = g + r, c2 = g - r, e;
        if (c1 <= K && (e = E2(p1, p2, c1, path)) > 0) { last_val = e; return c1; }
        if (r && c2 >= 0 && (e = E2(p1, p2, c2, path)) > 0) { last_val = e; return c2; }
    }
    return -1;
}



static int srow[G];

/* 알려진 행 y 에서 원래 영역 칸(토큰 없는 칸) 하나 찾기.
 * e^m 뒤 (R_y, y) 에 쌓이는 토큰 = [R_y-m, R_y] 의 테두리 칸 수 → "전부 테두리"는 m 에 대해 단조 → 이분 탐색 */
static int find_region0(int y, char *path) {
    int L = Lr[y + OFF], R = Rr[y + OFF];
    compute_paths();
    if (path_from(R, y, path) < 0) return -1000;
    int lo = 1, hi = R - L;                        /* 동쪽 끝 칸은 테두리 → m=0 은 참 */
    /* 처음으로 테두리가 아닌 칸이 들어오는 m */
    while (lo < hi && !out_of_budget) {
        int mid = (lo + hi) / 2;
        reset(); add('e', mid); adds(path);
        int a = ask(buf);
        buf[len - 1] = 0;
        int b = ask(buf);
        if (a - b == mid + 1) lo = mid + 1; else hi = mid;
    }
    return R - lo;
}

int main(void) {
    for (int i = 0; i < G; i++) { Lr[i] = 1; Rr[i] = 0; Tc[i] = 1; Bc[i] = 0; }
    int L0 = -line_extent('e'), R0 = line_extent('w');
    int T0 = -line_extent('s'), B0 = line_extent('n');

    /* ---------- 1단계: c 의 열과 만나는 행들 (곧은 경로, 시험 1회 = 질의 1번) ---------- */
    static int rl[G], rr[G], ss[G];
    rl[OFF] = L0; rr[OFF] = R0;
    struct { char p1, p2, sd; int kind, sgn, lim, g0; } job[4] = {
        {'w', 'e', 'n', 0,  1, B0, -L0}, {'e', 'w', 'n', 1,  1, B0, R0},
        {'w', 'e', 's', 0, -1, -T0, -L0}, {'e', 'w', 's', 1, -1, -T0, R0},
    };
    static Fam fam[4];
    for (int t = 0; t < 4 && !out_of_budget; t++) {
        Fam *f = &fam[t];
        f->p1 = job[t].p1; f->p2 = job[t].p2; f->sd = job[t].sd;
        for (int j = 0; j <= K; j++) f->m[j] = -1;
        int g = job[t].g0;
        for (int d = 1; d <= job[t].lim && !out_of_budget; d++) {
            int m = measure1(f, d, g);
            int idx = OFF + job[t].sgn * d;
            if (job[t].kind == 0) { rl[idx] = -m; ss[idx] = f->s[d]; } else rr[idx] = m;
            g = m;
        }
    }
    for (int y = T0; y <= B0; y++) { set_row(y, rl[y + OFF], rr[y + OFF]); srow[y + OFF] = ss[y + OFF]; }

    /* ---------- 2단계: 위·아래로 한 행씩 넓히기 ----------
     * 행 y 가 전부 테두리면 그 바깥에는 행이 없음 (원래 영역의 행은 끊기지 않으므로).
     * 아니면 행 y 의 원래 영역 칸 (x0,y) 를 찾음 → (x0, y±1) 은 영역 안.
     * 다음 행의 묶음이 (x0, y±1) 에 오는 m 을 찾고, 거기서 (x0,y) 를 거쳐 c 로 가는 경로로 셈. */
    static char path[512], p2[512];
    for (int sg = 1; sg >= -1 && !out_of_budget; sg -= 2) {
        int y = sg > 0 ? B0 : T0;
        while (!out_of_budget && y + sg >= -K && y + sg <= K) {
            int L = Lr[y + OFF], R = Rr[y + OFF];
            if (srow[y + OFF] >= R - L + 1) break;                  /* 전부 테두리 → 끝 */
            int x0 = find_region0(y, path);
            if (x0 == -1000 || out_of_budget) break;
            compute_paths();
            if (path_from(x0, y, path) < 0) break;
            p2[0] = sg > 0 ? 'n' : 's';                             /* (x0, y+sg) → (x0, y) */
            strcpy(p2 + 1, path);
            int Y = y + sg;
            int ml = measure2n('w', 'e', p2, x0 - L);
            int sY = last_val;
            int mr = measure2n('e', 'w', p2, R - x0);
            if (ml < 0 || mr < 0) break;
            set_row(Y, x0 - ml, x0 + mr);
            srow[Y + OFF] = sY;
            y = Y;
        }
    }

    int area = 0;
    for (int y = -K; y <= K; y++) if (rowdone[y + OFF]) area += Rr[y + OFF] - Lr[y + OFF] + 1;
    printf("! %d\n", area);
    fflush(stdout);
    return 0;
}
