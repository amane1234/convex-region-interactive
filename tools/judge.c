/*
 * 로컬 인터랙티브 채점기
 *
 * 사용법:  judge [-v] <영역파일> <풀이 실행 명령...>
 *   예)    ./judge examples/sample.txt ./region_area
 *          ./judge -v examples/sample.txt python3 solution/region_area.py
 *
 * 영역파일 형식 (원래 볼록 영역만 그림, 테두리는 채점기가 붙임):
 *   '#' = 영역 칸, 'C' = 중앙 칸(영역에 포함), 그 밖의 문자 = 빈 칸
 *   '%' 로 시작하는 줄은 주석
 *
 * 하는 일:
 *   1) 영역이 문제의 "볼록" 조건(행·열이 끊기지 않고 연결)을 만족하는지,
 *      테두리까지 41x41 안에 들어가는지 검사
 *   2) 풀이와 질의를 주고받음 (질의 1500번, 길이 1..250 검사)
 *   3) 결과 한 줄 출력: OK/WRONG/INVALID ans=.. true=.. nq=.. maxlen=..
 *   -v 를 주면 질의와 응답을 표준 오류로 보여 줌
 */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <signal.h>
#include <sys/wait.h>

#define MAXG 64          /* 영역파일 최대 크기 */
#define S (MAXG + 4)     /* 테두리 여유 포함 */

static unsigned char reg[S][S], inR[S][S];

static int convex_ok(int h, int w) {
    /* 행·열이 끊기지 않는지 */
    for (int y = 0; y < S; y++) {
        int first = -1, last = -1, cnt = 0;
        for (int x = 0; x < S; x++) if (reg[y][x]) { if (first < 0) first = x; last = x; cnt++; }
        if (cnt && last - first + 1 != cnt) return 0;
    }
    for (int x = 0; x < S; x++) {
        int first = -1, last = -1, cnt = 0;
        for (int y = 0; y < S; y++) if (reg[y][x]) { if (first < 0) first = y; last = y; cnt++; }
        if (cnt && last - first + 1 != cnt) return 0;
    }
    /* 연결 */
    static int qx[S * S], qy[S * S];
    static unsigned char seen[S][S];
    memset(seen, 0, sizeof seen);
    int total = 0, sx = -1, sy = -1;
    for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) if (reg[y][x]) { total++; sx = x; sy = y; }
    if (!total) return 0;
    int hd = 0, tl = 0, got = 0;
    qx[tl] = sx; qy[tl] = sy; tl++; seen[sy][sx] = 1;
    while (hd < tl) {
        int x = qx[hd], y = qy[hd]; hd++; got++;
        const int dx[4] = {1, -1, 0, 0}, dy[4] = {0, 0, 1, -1};
        for (int d = 0; d < 4; d++) {
            int a = x + dx[d], b = y + dy[d];
            if (a >= 0 && b >= 0 && a < S && b < S && reg[b][a] && !seen[b][a]) { seen[b][a] = 1; qx[tl] = a; qy[tl] = b; tl++; }
        }
    }
    (void)h; (void)w;
    return got == total;
}

int main(int argc, char **argv) {
    int verbose = 0, ai = 1;
    if (argc > 1 && !strcmp(argv[1], "-v")) { verbose = 1; ai = 2; }
    if (argc - ai < 2) {
        fprintf(stderr, "usage: %s [-v] <region-file> <solution command...>\n", argv[0]);
        return 2;
    }
    FILE *f = fopen(argv[ai], "r");
    if (!f) { perror(argv[ai]); return 2; }
    char line[1024];
    int h = 0, w = 0, cx = -1, cy = -1, ncent = 0;
    while (fgets(line, sizeof line, f)) {
        if (line[0] == '%') continue;
        int L = (int)strcspn(line, "\r\n");
        if (L == 0 && h == 0) continue;
        if (h >= MAXG || L > MAXG) { fprintf(stderr, "region file too large\n"); return 2; }
        for (int x = 0; x < L; x++) {
            if (line[x] == '#' || line[x] == 'C') reg[h + 2][x + 2] = 1;
            if (line[x] == 'C') { cx = x + 2; cy = h + 2; ncent++; }
        }
        if (L > w) w = L;
        h++;
    }
    fclose(f);
    if (ncent != 1) { fprintf(stderr, "need exactly one 'C'\n"); return 2; }
    if (!convex_ok(h, w)) { fprintf(stderr, "region is not convex (rows/columns must be contiguous and connected)\n"); return 2; }

    /* 테두리: 영역 칸과 꼭짓점을 공유하는 칸 */
    static int tx[S * S], ty[S * S];
    int nt = 0, area = 0, minx = S, maxx = -1, miny = S, maxy = -1;
    for (int y = 1; y < S - 1; y++) for (int x = 1; x < S - 1; x++) {
        int any = 0;
        for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) any |= reg[y + dy][x + dx];
        if (!any) continue;
        inR[y][x] = 1; area++;
        if (x < minx) minx = x;
        if (x > maxx) maxx = x;
        if (y < miny) miny = y;
        if (y > maxy) maxy = y;
        if (!reg[y][x]) { tx[nt] = x; ty[nt] = y; nt++; }
    }
    if (maxx - minx + 1 > 41 || maxy - miny + 1 > 41) { fprintf(stderr, "region with border does not fit in 41x41\n"); return 2; }

    signal(SIGPIPE, SIG_IGN);
    int p2c[2], c2p[2];
    if (pipe(p2c) || pipe(c2p)) { perror("pipe"); return 2; }
    pid_t pid = fork();
    if (pid == 0) {
        dup2(p2c[0], 0); dup2(c2p[1], 1);
        close(p2c[1]); close(c2p[0]);
        execvp(argv[ai + 1], argv + ai + 1);
        perror("exec"); _exit(127);
    }
    close(p2c[0]); close(c2p[1]);
    FILE *in = fdopen(c2p[0], "r"), *out = fdopen(p2c[1], "w");

    static char q[1 << 16];
    static int px[S * S], py[S * S];
    int nq = 0, maxlen = 0, done = 0;
    while (fgets(q, sizeof q, in)) {
        int L = (int)strcspn(q, "\r\n"); q[L] = 0;
        if (q[0] == '?' && q[1] == ' ') {
            char *wd = q + 2; int n = (int)strlen(wd);
            nq++;
            if (n > maxlen) maxlen = n;
            int bad = (n < 1 || n > 250 || nq > 1500);
            for (int k = 0; k < n && !bad; k++) if (!strchr("nswe", wd[k])) bad = 1;
            if (bad) {
                printf("INVALID query #%d (len=%d)\n", nq, n);
                fprintf(out, "-1\n"); fflush(out); done = 1; break;
            }
            for (int i = 0; i < nt; i++) { px[i] = tx[i]; py[i] = ty[i]; }
            long cnt = 0;
            for (int k = 0; k < n; k++) {
                int dx = 0, dy = 0;
                switch (wd[k]) { case 'n': dy = -1; break; case 's': dy = 1; break; case 'w': dx = -1; break; default: dx = 1; }
                for (int i = 0; i < nt; i++) {
                    int a = px[i] + dx, b = py[i] + dy;
                    if (inR[b][a]) { px[i] = a; py[i] = b; if (a == cx && b == cy) cnt++; }
                }
            }
            if (verbose) fprintf(stderr, "? %s\n%ld\n", wd, cnt);
            fprintf(out, "%ld\n", cnt); fflush(out);
        } else if (q[0] == '!') {
            int ans = atoi(q + 1);
            if (verbose) fprintf(stderr, "! %d\n", ans);
            printf("%s ans=%d true=%d nq=%d maxlen=%d\n", ans == area ? "OK" : "WRONG", ans, area, nq, maxlen);
            done = 1; break;
        } else {
            printf("INVALID output line: %s\n", q);
            done = 1; break;
        }
    }
    if (!done) printf("INVALID no answer (nq=%d)\n", nq);
    fclose(out);
    int status = 0;
    waitpid(pid, &status, 0);
    return 0;
}
